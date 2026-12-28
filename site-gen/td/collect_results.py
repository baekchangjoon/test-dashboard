"""CI가 올린 결과 파일을 골라 받는다(GitHub Actions). 값 계산은 `td.results`가 한다.

고르는 순서:
  1. 산출물 목록에서 기본 브랜치의 실행이 올린 결과 묶음을 찾아, 종류(unit, api, e2e)마다 어느 워크플로가 내는지 안다.
     전에 읽어 둔 결과가 있으면 그 워크플로도 더한다(결과를 더는 올리지 않게 된 경우를 놓치지 않는다).
  2. 그 워크플로의 가장 최근에 끝난 실행을 성공과 실패에 상관없이 고른다. 취소되거나 건너뛴 실행은 보지 않는다.
  3. 그 실행의 묶음을 받는다. 없으면 지난 성공으로 돌아가지 않고 "결과 없이 실패"나 "결과 파일 없음"으로 적는다.
이미 읽은 실행은 다시 받지 않는다(다시 돌려 묶음이 새로 생겼을 때만 받는다). 포크에서 온 실행은 뺀다.
"""
from __future__ import annotations

from pathlib import Path

from td import results, source_paths
from td.dashboard_config import GITHUB_URL, Project

ARTIFACTS_PER_PAGE = 100
FINISHED = frozenset({"success", "failure", "timed_out", "startup_failure"})
FAILED = FINISHED - {"success"}


class FetchError(Exception):
    """한 요청을 끝내 읽지 못했다(재시도 포함). 메시지는 게시해도 되는 사유다(토큰·이름 없음)."""


def _artifacts(ctx, path: str) -> list[dict]:
    status, payload = ctx.gh(f"{path}?per_page={ARTIFACTS_PER_PAGE}")
    items = [] if status == 404 else (payload or {}).get("artifacts")
    if not isinstance(items, list):
        raise FetchError("산출물 목록의 모양이 틀리다")
    return [item for item in items if isinstance(item, dict) and isinstance(item.get("id"), int)
            and isinstance(item.get("name"), str)]


def _from_fork(run: dict) -> bool:
    head, own = run.get("head_repository"), run.get("repository")
    return isinstance(head, dict) and isinstance(own, dict) and head.get("id") != own.get("id")


def _matching(artifacts: list[dict], rules) -> dict[str, tuple[dict, tuple]]:
    """묶음 이름 → (가장 새 묶음, 그 묶음에 맞는 규칙들). 같은 실행을 다시 돌리면 이름이 같은 묶음이 또 생긴다."""
    found: dict[str, tuple[dict, tuple]] = {}
    for artifact in artifacts:
        matched = tuple(rule for rule in rules if results.matches_any(artifact["name"], rule.bundle))
        if matched and (artifact["name"] not in found or artifact["id"] > found[artifact["name"]][0]["id"]):
            found[artifact["name"]] = (artifact, matched)
    return found


class _Runs:
    """기본 브랜치의 실행. 최근 목록에 없는 실행만 따로 읽는다."""

    def __init__(self, ctx, repo: str, branch: str, recent: list[dict]):
        self.ctx, self.repo, self.branch = ctx, repo, branch
        self.recent = [run for run in recent if isinstance(run.get("id"), int) and not _from_fork(run)]
        self.by_id = {run["id"]: run for run in self.recent}

    def get(self, run_id: int) -> dict | None:
        if run_id not in self.by_id:
            _status, run = self.ctx.gh(f"repos/{self.repo}/actions/runs/{run_id}")
            self.by_id[run_id] = run if isinstance(run, dict) and not _from_fork(run) else None
        return self.by_id[run_id]

    def newest(self, workflow: int, fallback: dict | None) -> dict | None:
        """그 워크플로의 가장 최근에 끝난 실행. 최근 목록에 없으면 fallback(끝났을 때만)."""
        candidates = [run for run in self.recent if run.get("workflow_id") == workflow]
        if fallback is not None and fallback["id"] not in {run["id"] for run in candidates}:
            candidates.append(fallback)
        finished = [run for run in candidates if run.get("conclusion") in FINISHED]
        return max(finished, key=lambda run: (str(run.get("created_at") or ""), run["id"]), default=None)


def _producers(project: Project, runs: _Runs, artifacts: list[dict], project_dir: Path) -> dict[str, list[dict]]:
    """종류 → 그 종류를 내는 워크플로마다의 최근 실행."""
    producing: dict[str, dict[int, dict | None]] = {}
    for kind in results.KINDS:
        workflows: dict[int, dict | None] = {}
        rules = project.collect.rules(kind)
        for artifact in artifacts:
            source = artifact.get("workflow_run")
            if not isinstance(source, dict) or source.get("head_branch") != runs.branch or \
                    source.get("head_repository_id") != source.get("repository_id") or \
                    not any(results.matches_any(artifact["name"], rule.bundle) for rule in rules if rule.junit):
                continue
            if workflows and source.get("id") not in runs.by_id:
                continue        # 워크플로를 이미 알면 옛 실행을 하나하나 읽지 않는다(호출 수를 묶는다)
            run = runs.get(source.get("id"))
            if run is None or not isinstance(run.get("workflow_id"), int):
                continue
            known = workflows.get(run["workflow_id"])
            if known is None or run["id"] > known["id"]:
                workflows[run["workflow_id"]] = run
        stored = [item for item in results.load_all(project_dir, kind)[0] if results.belongs_to(item, project)]
        if stored and str(stored[-1]["source"].get("workflow", "")).isdigit():
            workflows.setdefault(int(stored[-1]["source"]["workflow"]), None)
        producing[kind] = workflows
    return {kind: [run for workflow, seen in workflows.items() if (run := runs.newest(workflow, seen)) is not None]
            for kind, workflows in producing.items()}


def _read_kind(ctx, project: Project, branch: str, kind: str, run: dict, artifacts: list[dict],
               project_dir: Path) -> results.Collected | None:
    """실행 하나의 결과. 이미 같은 묶음으로 만들어 둔 것이 있으면 None(쓸 것이 없다)."""
    found = _matching(artifacts, project.collect.rules(kind))
    usable = {name: item for name, item in found.items() if not item[0].get("expired")}
    stored = next((item for item in results.load_all(project_dir, kind)[0]
                   if item["source"]["run"] == str(run["id"]) and results.belongs_to(item, project)), None)
    ids = sorted(artifact["id"] for artifact, _ in usable.values())
    if stored is not None and (stored["source"].get("artifacts") == ids or (found and not usable)):
        return None
    bundles = []
    for name, (artifact, rules) in sorted(usable.items()):
        if (artifact.get("size_in_bytes") or 0) > results.MAX_BUNDLE_BYTES:
            raise results.ResultError(f"{name}: 묶음이 너무 크다")
        status, body = ctx.gh_bytes(f"repos/{project.repo}/actions/artifacts/{artifact['id']}/zip")
        if status == 404 or not body:
            raise FetchError(f"{name}: 묶음을 받지 못했다(HTTP {status})")
        bundles.append(results.read_bundle(body, rules, name))
    collected = results.build(
        project=project.name, host=project.host, repo=project.repo, kind=kind, commit=str(run.get("head_sha") or ""), branch=branch,
        source={"type": "github", "run": str(run["id"]), "url": f"{GITHUB_URL}/{project.repo}/actions/runs/{run['id']}",
                "workflow": str(run.get("workflow_id")), "artifacts": ids},
        finished_at=str(run.get("updated_at") or ""), run_failed=run.get("conclusion") in FAILED, bundles=bundles)
    broken = results.problems_in(collected.document)
    if broken:
        raise results.ResultError(f"결과의 모양이 틀리다: {broken[0]}")
    return collected


def source_tree(ctx, repo: str, commit: str) -> source_paths.Tree | None:
    """그 커밋의 파일 목록. 못 읽거나 잘렸으면 None(파일 링크만 빠진다)."""
    try:
        _status, payload = ctx.gh(f"repos/{repo}/git/trees/{commit}?recursive=1")
    except FetchError:
        return None
    items = payload.get("tree") if isinstance(payload, dict) and not payload.get("truncated") else None
    if not isinstance(items, list):
        return None
    return source_paths.Tree(item["path"] for item in items
                             if isinstance(item, dict) and item.get("type") == "blob" and isinstance(item.get("path"), str))


def collect_github(ctx, project: Project, branch: str, recent_runs: list[dict],
                   project_dir: Path) -> tuple[list[results.Collected], str, list[dict]]:
    """(새로 쓸 결과들, 출처 상태 ok|none|failed, 문제 목록). none은 결과 파일을 올리는 실행이 없다는 뜻이다.

    한 종류가 실패해도 나머지 종류는 읽는다. ctx는 `gh(path)`와 `gh_bytes(path)`를 주는 수집 맥락이다.
    """
    runs = _Runs(ctx, project.repo, branch, recent_runs)
    try:
        producers = _producers(project, runs, _artifacts(ctx, f"repos/{project.repo}/actions/artifacts"), project_dir)
    except FetchError as exc:
        return [], "failed", [{"source": "results", "reason": f"결과 파일 목록을 읽지 못했다: {exc}"}]
    documents, problems, by_run = [], [], {}
    for kind, candidates in producers.items():
        if not candidates:
            continue
        run = max(candidates, key=lambda item: (str(item.get("created_at") or ""), item["id"]))
        try:
            if run["id"] not in by_run:
                by_run[run["id"]] = _artifacts(ctx, f"repos/{project.repo}/actions/runs/{run['id']}/artifacts")
            document = _read_kind(ctx, project, branch, kind, run, by_run[run["id"]], project_dir)
        except (FetchError, results.ResultError) as exc:
            problems.append({"source": "results", "reason": f"{results.KIND_LABELS[kind]} 결과를 읽지 못했다: {exc}"})
            continue
        if document is not None:
            documents.append(document)
    if problems:
        return documents, "failed", problems
    return documents, ("ok" if any(producers.values()) else "none"), problems
