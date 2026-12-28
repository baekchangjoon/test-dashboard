"""GitLab CI에서 저장소 정보, 파이프라인, 결과 파일을 읽는다(REST API v4, 읽기만). 값 계산은 `td.results`가 한다.

읽는 순서(GitLab 16.11에서 확인):
  1. 기본 브랜치에서 끝난 파이프라인 목록(`scope=finished`)을 최신순으로 읽는다. `pipelines/latest`는 아직 도는 것을 줄 수
     있고, 브랜치 이름으로 산출물을 받는 주소는 지난 성공을 주므로 둘 다 쓰지 않는다.
  2. 성공이나 실패로 끝난 가장 최근 파이프라인부터 보며, 종류(unit, api, e2e)마다 그 작업이 있는 첫 파이프라인을 고른다.
  3. 작업 번호로 산출물 묶음을 받는다. 결과 파일이 없으면 테스트 리포트에서 건수만 읽는다. 그것도 없으면 지난 성공으로
     돌아가지 않고 "결과 없이 실패"나 "결과 파일 없음"으로 적는다.
"""
from __future__ import annotations

import http.client
import socket
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping

from td import results, source_paths
from td.collect_results import FetchError
from td.dashboard_config import Host, Project

PIPELINES_PER_PAGE = 30
JOBS_PER_PAGE = 100
TREE_PER_PAGE = 100
TREE_PAGES = 20                     # 파일이 이보다 많은 저장소는 파일 링크를 만들지 않는다(호출 수를 묶는다)
PIPELINES_TO_SEARCH = 5             # 야간 E2E처럼 종류마다 다른 파이프라인이 내는 과제를 위해 거슬러 보는 수
CONCLUSIONS = {"success": "success", "failed": "failure"}      # 취소되거나 건너뛴 파이프라인은 세지 않는다
RAN = frozenset({"success", "failed", "canceled", "skipped"})  # manual·created는 돌리기로 한 적이 없는 작업이다


# --- HTTP ------------------------------------------------------------------------------------------

class _KeepTokenHome(urllib.request.HTTPRedirectHandler):
    """산출물이 다른 저장소로 넘어갈 때 토큰을 보내지 않는다. https가 아닌 곳으로는 따라가지 않는다."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target, origin = urllib.parse.urlsplit(newurl), urllib.parse.urlsplit(req.full_url)
        if target.scheme != origin.scheme:
            return None
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected is not None and target.netloc != origin.netloc:
            redirected.remove_header("Private-token")
        return redirected


_OPENER = urllib.request.build_opener(_KeepTokenHome)


def request(base_url: str, token: str, path: str, params: Mapping[str, object], timeout: float
            ) -> tuple[int, dict[str, str], bytes, str]:
    """(상태 코드, 헤더(소문자 키), 본문, 문제). 문제는 "" | timeout | connection | too-large이고 있으면 앞의 값은 비어 있다."""
    query = f"?{urllib.parse.urlencode(params)}" if params else ""
    message = urllib.request.Request(f"{base_url}/api/v4/{path}{query}", headers={"User-Agent": "test-dashboard-collect"})
    if token:
        message.add_header("Private-token", token)
    try:
        with _OPENER.open(message, timeout=timeout) as response:
            body = response.read(results.MAX_BUNDLE_BYTES + 1)
            if len(body) > results.MAX_BUNDLE_BYTES:
                return 0, {}, b"", "too-large"
            return response.status, {key.lower(): value for key, value in response.headers.items()}, body, ""
    except urllib.error.HTTPError as error:
        with error:
            return error.code, {key.lower(): value for key, value in (error.headers or {}).items()}, b"", ""
    except (TimeoutError, socket.timeout):
        return 0, {}, b"", "timeout"
    except urllib.error.URLError as error:
        return 0, {}, b"", "timeout" if isinstance(error.reason, TimeoutError) else "connection"
    except (http.client.HTTPException, OSError):
        return 0, {}, b"", "connection"


def _project_path(repo: str) -> str:
    return f"projects/{urllib.parse.quote(repo, safe='')}"


def utc(text) -> str:
    """GitLab 시각을 `2026-12-28T07:24:10Z` 모양으로. 읽을 수 없으면 빈 문자열."""
    try:
        moment = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return ""
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if moment.tzinfo else ""


def _items(payload, what: str) -> list[dict]:
    if not isinstance(payload, list):
        raise FetchError(f"{what} 목록의 모양이 틀리다")
    return [item for item in payload if isinstance(item, dict) and isinstance(item.get("id"), int)]


# --- 저장소와 파이프라인 ------------------------------------------------------------------------------

def repo_info(ctx, host: Host, repo: str) -> tuple[int, dict | None]:
    """GitHub 저장소 정보와 같은 키로 돌려준다. 공개가 아니면 더 읽지 않는다.

    토큰 없이 읽으면 GitLab은 `visibility`를 빼고 준다. 로그인하지 않은 사람에게 보이는 저장소는 공개뿐이므로 `public`이다
    (`internal`과 `private`는 404). 토큰이 있는데 값이 없으면 공개인지 알 수 없으므로 실패로 둔다.
    """
    status, info = ctx.gitlab(host, _project_path(repo))
    if status == 404:
        return 404, None
    if not isinstance(info, dict) or not isinstance(info.get("id"), int):
        raise FetchError("저장소 정보의 모양이 틀리다")
    visibility = info.get("visibility") or (None if host.token_env else "public")
    if visibility is None:
        raise FetchError("저장소가 공개인지 알 수 없다")
    found = {"visibility": visibility, "default_branch": info.get("default_branch"),
             "description": info.get("description"), "language": None, "pushed_at": ""}
    if found["visibility"] != "public":
        return 200, found
    _status, languages = ctx.gitlab(host, f"{_project_path(repo)}/languages")
    if isinstance(languages, dict) and languages:
        found["language"] = str(max(languages, key=lambda name: languages[name]))
    if found["default_branch"]:
        branch = urllib.parse.quote(str(found["default_branch"]), safe="")
        _status, tip = ctx.gitlab(host, f"{_project_path(repo)}/repository/branches/{branch}")
        commit = tip.get("commit") if isinstance(tip, dict) else None
        found["pushed_at"] = utc((commit or {}).get("committed_date"))     # push 시각은 API에 없다
    return 200, found


def finished_pipelines(ctx, host: Host, repo: str, branch: str) -> list[dict]:
    """기본 브랜치에서 끝난 파이프라인(최신순)."""
    status, payload = ctx.gitlab(host, f"{_project_path(repo)}/pipelines", ref=branch, scope="finished",
                                 order_by="id", sort="desc", per_page=PIPELINES_PER_PAGE)
    pipelines = [] if status == 404 else _items(payload, "파이프라인")
    return [item for item in pipelines if isinstance(item.get("status"), str)]


def jobs(ctx, host: Host, repo: str, pipeline: int) -> list[dict]:
    """파이프라인의 작업. 다시 돌린 작업은 마지막 것만 나온다(API 기본값)."""
    status, payload = ctx.gitlab(host, f"{_project_path(repo)}/pipelines/{pipeline}/jobs", per_page=JOBS_PER_PAGE)
    return [job for job in ([] if status == 404 else _items(payload, "작업")) if isinstance(job.get("name"), str)]


def source_tree(ctx, host: Host, repo: str, commit: str) -> source_paths.Tree | None:
    """그 커밋의 파일 목록. 못 읽거나 끝까지 읽지 못했으면 None(파일 링크만 빠진다)."""
    paths: list[str] = []
    try:
        for page in range(1, TREE_PAGES + 1):
            status, items = ctx.gitlab(host, f"{_project_path(repo)}/repository/tree", ref=commit, recursive="true",
                                       per_page=TREE_PER_PAGE, page=page)
            if status == 404 or not isinstance(items, list):
                return None
            paths += [item["path"] for item in items
                      if isinstance(item, dict) and item.get("type") == "blob" and isinstance(item.get("path"), str)]
            if len(items) < TREE_PER_PAGE:
                return source_paths.Tree(paths)
    except FetchError:
        pass
    return None


# --- 결과 -----------------------------------------------------------------------------------------

REPORTED = {"success": results.PASSED, "failed": results.FAILED, "error": results.FAILED, "skipped": results.SKIPPED}


def _reported(ctx, host: Host, repo: str, pipeline: int, names: set[str]) -> tuple[dict | None, list[results.Case]]:
    """테스트 리포트에서 그 작업들의 (건수, 테스트 목록). 0건이면 (None, [])."""
    status, report = ctx.gitlab(host, f"{_project_path(repo)}/pipelines/{pipeline}/test_report")
    if status == 404 or not isinstance(report, dict):
        return None, []
    counts = {results.PASSED: 0, results.FAILED: 0, results.SKIPPED: 0}
    cases = []
    for suite in report.get("test_suites") or []:
        if not isinstance(suite, dict) or suite.get("name") not in names:
            continue
        for key, kind in REPORTED.items():
            value = suite.get(f"{key}_count")
            counts[kind] += value if isinstance(value, int) and value > 0 else 0
        for case in suite.get("test_cases") or []:
            if isinstance(case, dict) and case.get("status") in REPORTED:
                kind, seconds, output = REPORTED[case["status"]], case.get("execution_time"), case.get("system_output")
                cases.append(results.Case(
                    str(case.get("classname") or ""), str(case.get("name") or ""), kind,
                    seconds if isinstance(seconds, (int, float)) and seconds >= 0 else None,
                    output if kind == results.FAILED and isinstance(output, str) else ""))
    return (counts, cases) if any(counts.values()) else (None, [])


def _read_kind(ctx, host: Host, project: Project, branch: str, kind: str, pipeline: dict, matched: list[dict],
               project_dir: Path) -> results.Collected | None:
    """파이프라인 하나의 결과. 같은 작업으로 만들어 둔 것이 있으면 None(산출물이 만료돼도 읽어 둔 값이 남는다)."""
    ids = sorted(job["id"] for job in matched)
    for stored in results.load_all(project_dir, kind)[0]:
        if results.belongs_to(stored, project) and stored["source"]["run"] == str(pipeline["id"]) \
                and stored["source"].get("artifacts") == ids:
            return None
    bundles = []
    for job in sorted(matched, key=lambda item: item["id"]):
        archive = job.get("artifacts_file")
        if not isinstance(archive, dict) or not archive.get("filename"):
            continue
        if (archive.get("size") or 0) > results.MAX_BUNDLE_BYTES:
            raise results.ResultError(f"{job['name']}: 묶음이 너무 크다")
        status, body = ctx.gitlab(host, f"{_project_path(project.repo)}/jobs/{job['id']}/artifacts", binary=True)
        if status == 404 or not body:
            raise FetchError(f"{job['name']}: 묶음을 받지 못했다(HTTP {status})")
        rules = tuple(rule for rule in project.collect.rules(kind) if results.matches_any(job["name"], rule.bundle))
        bundles.append(results.read_bundle(body, rules, job["name"]))
    reported = (None, [])
    if results.count_tests([test_files for test_files, _ in bundles]) is None:
        reported = _reported(ctx, host, project.repo, pipeline["id"], {job["name"] for job in matched})
    finished = max((utc(job.get("finished_at")) for job in matched), default="") or utc(pipeline.get("updated_at"))
    collected = results.build(
        project=project.name, host=project.host, repo=project.repo, kind=kind, commit=str(pipeline.get("sha") or ""),
        branch=branch, finished_at=finished, run_failed=any(job.get("status") != "success" for job in matched),
        source={"type": "gitlab", "run": str(pipeline["id"]),
                "url": f"{host.url}/{project.repo}/-/pipelines/{pipeline['id']}", "artifacts": ids},
        bundles=bundles, reported=reported)
    broken = results.problems_in(collected.document)
    if broken:
        raise results.ResultError(f"결과의 모양이 틀리다: {broken[0]}")
    return collected


def collect(ctx, host: Host, project: Project, branch: str, pipelines: list[dict],
            project_dir: Path) -> tuple[list[results.Collected], str, list[dict]]:
    """(새로 쓸 결과들, 출처 상태 ok|none|failed, 문제 목록). 한 종류가 실패해도 나머지 종류는 읽는다."""
    found: dict[str, tuple[dict, list[dict]]] = {}
    try:
        for pipeline in [item for item in pipelines if item["status"] in CONCLUSIONS][:PIPELINES_TO_SEARCH]:
            if len(found) == len(results.KINDS):
                break
            listed = [job for job in jobs(ctx, host, project.repo, pipeline["id"]) if job.get("status") in RAN]
            for kind in results.KINDS:
                matched = [job for job in listed
                           if any(results.matches_any(job["name"], rule.bundle) for rule in project.collect.rules(kind))]
                if matched and kind not in found:
                    found[kind] = (pipeline, matched)
    except FetchError as exc:
        return [], "failed", [{"source": "results", "reason": f"작업 목록을 읽지 못했다: {exc}"}]
    documents, problems = [], []
    for kind, (pipeline, matched) in found.items():
        try:
            document = _read_kind(ctx, host, project, branch, kind, pipeline, matched, project_dir)
        except (FetchError, results.ResultError) as exc:
            problems.append({"source": "results", "reason": f"{results.KIND_LABELS[kind]} 결과를 읽지 못했다: {exc}"})
            continue
        if document is not None:
            documents.append(document)
    if problems:
        return documents, "failed", problems
    return documents, ("ok" if found else "none"), problems
