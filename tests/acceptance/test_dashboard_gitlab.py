"""GitLab CI에서 결과 읽기(REQ-335~340). 가짜 GitLab만 쓴다. 응답 모양은 GitLab 16.11의 실제 응답에서 옮겼다."""
import base64
import http.server
import json
import threading
import urllib.parse
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import pytest

from dashboard_fixtures import _LocalHTTPServer, ci_artifact, load_cfg, make_site, rebuild_site, status_of
from td import collect, collect_gitlab, results
from td.dashboard_config import ConfigError
from test_dashboard_collect import snapshot
from test_dashboard_results import JACOCO, JUNIT_FAILED, card, junit, load, page, result, result_files, row

URL = "https://gitlab.example.com"
TOKEN = "gitlab_test_token_value"
SHA = "f790faa8aa6110768b954e963a3d619771c92f43"
REQUEST = collect_gitlab.request
NOW = datetime(2026, 12, 28, 9, tzinfo=timezone.utc)


def bundle(files: dict) -> bytes:
    return base64.b64decode(ci_artifact(1, "x", 1, files)["zip"])


def job(number: int, name: str = "unit-test", status: str = "success", files: dict | None = None, **extra) -> dict:
    """작업 하나. files가 없으면 실제 응답처럼 `artifacts_file` 키가 없다."""
    item = {"id": number, "name": name, "status": status, "allow_failure": False,
            "finished_at": "2026-12-28T07:26:53.459Z", **extra}
    if files is not None:
        item["zip"] = bundle(files)
        item["artifacts_file"] = {"filename": "artifacts.zip", "size": len(item["zip"])}
    return item


def pipeline(number: int, status: str, *jobs: dict, report: list | None = None) -> dict:
    return {"id": number, "sha": SHA, "ref": "main", "status": status, "updated_at": "2026-12-28T07:26:53.594Z",
            "jobs": list(jobs), "report": report or []}


def suite(name: str, success: int = 0, failed: int = 0, skipped: int = 0, error: int = 0) -> dict:
    return {"name": name, "success_count": success, "failed_count": failed, "skipped_count": skipped, "error_count": error}


class FakeGitLab:
    """저장소 경로 -> {"visibility", "pipelines"}. token이 있으면 그 토큰이 맞을 때만 비공개 저장소와 `visibility`를 준다."""

    def __init__(self):
        self.projects: dict[str, dict] = {}
        self.calls: list[tuple[str, str | None]] = []        # (경로와 질의, 토큰)
        self.failures: dict[str, list[tuple[int, dict]]] = {}      # 경로 끝 -> 차례로 낼 (상태, 헤더)
        self.redirect_artifacts_to = ""

    def add(self, repo: str, *pipelines: dict, visibility: str = "public") -> None:
        self.projects[repo] = {"visibility": visibility, "pipelines": list(pipelines)}

    def paths(self, end: str) -> list[str]:
        return [path for path, _token in self.calls if path.split("?")[0].endswith(end)]

    def reply(self, target: str, token: str | None) -> tuple[int, dict, object]:
        self.calls.append((target, token))
        path, _, query = target.partition("?")
        for end, queued in self.failures.items():
            if path.endswith(end) and queued:
                status, headers = queued.pop(0)
                return status, headers, {"message": "error"}
        parts = path.removeprefix("/api/v4/projects/").split("/")
        found = self.projects.get(urllib.parse.unquote(parts[0]))
        if found is None or (found["visibility"] != "public" and token != TOKEN):
            return 404, {}, {"message": "404 Project Not Found"}
        rest = parts[1:]
        if not rest:
            info = {"id": 62, "description": None, "default_branch": "main"}
            return 200, {}, {**info, "visibility": found["visibility"]} if token == TOKEN else info
        if rest == ["languages"]:
            return 200, {}, {"Shell": 10.0, "Java": 90.0}
        if rest == ["repository", "branches", "main"]:
            return 200, {}, {"commit": {"committed_date": "2026-12-28T16:23:52.000+09:00"}}
        if rest == ["repository", "tree"] and "tree" in found:
            asked = dict(urllib.parse.parse_qsl(query))
            size, page = int(asked["per_page"]), int(asked["page"])
            return 200, {}, [{"path": name, "type": "blob"} for name in found["tree"][(page - 1) * size:page * size]]
        if rest == ["pipelines"]:
            asked = dict(urllib.parse.parse_qsl(query))
            assert asked["scope"] == "finished" and asked["ref"] == "main"
            return 200, {}, [{key: value for key, value in item.items() if key not in ("jobs", "report")}
                             for item in sorted(found["pipelines"], key=lambda item: -item["id"])]
        if rest[0] == "pipelines":
            item = next(item for item in found["pipelines"] if str(item["id"]) == rest[1])
            if rest[2] == "test_report":
                return 200, {}, {"test_suites": item["report"]}
            return 200, {}, [{key: value for key, value in entry.items() if key != "zip"} for entry in item["jobs"]]
        if rest[0] == "jobs" and rest[2:] == ["artifacts"]:
            if self.redirect_artifacts_to:
                return 302, {"Location": self.redirect_artifacts_to + path}, b""
            body = next((entry["zip"] for item in found["pipelines"] for entry in item["jobs"]
                         if str(entry["id"]) == rest[1] and "zip" in entry), None)
            return (200, {}, body) if body else (404, {}, {"message": "404 Not Found"})
        return 404, {}, {"message": "404 Not Found"}


@contextmanager
def listening(reply):
    """`reply(경로와 질의, 토큰)`이 답하는 127.0.0.1 서버. 주소를 돌려준다."""
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 - 표준 이름
            status, headers, body = reply(self.path, self.headers.get("Private-Token"))
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(status)
            for key, value in headers.items():
                self.send_header(key, value)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, format, *args):  # noqa: A002 - 표준 서명
            pass

    server = _LocalHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=10)


@pytest.fixture
def gitlab(monkeypatch):
    """설정은 https 주소만 받으므로, 요청을 보내는 곳에서만 주소를 가짜 서버로 바꾼다."""
    fake = FakeGitLab()
    with listening(fake.reply) as address:
        def request(base_url, *args):
            assert base_url == URL
            return REQUEST(address, *args)
        monkeypatch.setattr(collect_gitlab, "request", request)
        yield fake


def lab_cfg(token_env: str | None = None, **projects) -> dict:
    """이름=저장소 경로, 또는 이름=과제 설정 dict."""
    host = {"type": "gitlab", "url": URL, **({"tokenEnv": token_env} if token_env else {})}
    return {"schema": 2, "hosts": {"lab": host}, "projects": [
        {"name": name, "host": "lab", **(value if isinstance(value, dict) else {"repo": value})}
        for name, value in projects.items()]}


def run(root: Path, cfg: dict | None, **env) -> dict:
    if cfg is not None:
        make_site(root, config=cfg)
    return collect.collect(load_cfg(root / "site"), root / "site", root / "suts", now=NOW,
                           env={"TD_SITE_PREFIX": "_test/gitlab/", "TD_COLLECT_RETRY_DELAYS": "0.01,0.01", **env})


# --- REQ-335: 설정 -----------------------------------------------------------------------------------

def test_req335_standard_job_names_and_own_rules(tmp_path, gitlab):
    gitlab.add("g/std", pipeline(9, "success", job(1, "unit-test", files={"a/TEST-x.xml": junit("a"), "j/jacoco.xml": JACOCO}),
                                 job(2, "api-test-smoke", files={"r.xml": junit("b", "c~")}),
                                 job(3, "deploy", files={"r.xml": junit("no")})))
    gitlab.add("g/sub/own", pipeline(9, "success", job(4, "verify", files={"u/a.xml": junit("a"), "e/b.xml": junit("b!")})))
    files = {"unit": {"job": "verify", "junit": "u/*.xml"}, "e2e": {"job": "verify", "junit": "e/*.xml"}}
    run(tmp_path, lab_cfg(std="g/std", own={"repo": "g/sub/own", "collect": {"files": files}}))
    assert result_files(tmp_path, "std") == ["api/9.json", "unit/9.json"]
    assert result(tmp_path, "std", "unit", 9)["coverage"]["line"] == {"covered": 4, "total": 5}
    assert result(tmp_path, "std", "api", 9)["tests"] == {"passed": 1, "failed": 0, "skipped": 1}
    assert result(tmp_path, "own", "unit", 9)["tests"]["passed"] == 1
    assert result(tmp_path, "own", "e2e", 9)["tests"]["failed"] == 1
    assert "/api/v4/projects/g%2Fsub%2Fown" in gitlab.paths("own")


@pytest.mark.parametrize("project, words", [
    ({"repo": "g/a", "collect": {"files": {"unit": {"artifact": "x", "junit": "*.xml"}}}}, ("files.unit", "job")),
    ({"repo": "alone"}, ("projects[0].repo",)), ({"repo": "g/../a"}, ("projects[0].repo",)),
])
def test_req335_wrong_settings_are_config_errors(tmp_path, project, words):
    with pytest.raises(ConfigError) as error:
        collect.check_repos(load(tmp_path, lab_cfg(a=project)))
    assert all(word in str(error.value) for word in words), str(error.value)


# --- REQ-336: 공개 저장소만 -----------------------------------------------------------------------------

@pytest.mark.parametrize("token_env", [None, "TD_GITLAB_TOKEN"])
def test_req336_only_public_projects_are_shown(tmp_path, gitlab, token_env):
    """토큰이 없으면 `visibility` 없이 답이 오고(공개), 비공개는 404다. 토큰이 있으면 값으로 가른다."""
    for name in ("public", "internal", "private"):
        gitlab.add(f"g/{name}", pipeline(9, "success", job(1, files={"r.xml": junit("a")})), visibility=name)
    out = run(tmp_path, lab_cfg(token_env, open="g/public", inside="g/internal", closed="g/private"), TD_GITLAB_TOKEN=TOKEN)
    assert sorted(out["excluded"]) == ["closed", "inside"] and out["unverified"] == []
    assert [path.name for path in (tmp_path / "site" / "projects").iterdir() if path.is_dir()] == ["open"]
    snap = snapshot(tmp_path, "open")
    assert snap["visibility"] == "public" and snap["host"] == "lab"
    assert snap["repoInfo"] == {"pushedAt": "2026-12-28T07:23:52Z", "language": "Java", "description": None, "defaultBranch": "main"}
    assert not [path for path, _ in gitlab.calls if "private/" in path or "internal/" in path]


def test_req336_unknown_visibility_is_not_public(tmp_path, gitlab):
    """토큰을 보냈는데 `visibility`가 없으면(통하지 않는 토큰 등) 공개로 보지 않는다."""
    gitlab.add("g/a", pipeline(9, "success"))
    out = run(tmp_path, lab_cfg("TD_GITLAB_TOKEN", a="g/a"), TD_GITLAB_TOKEN="another")
    assert out["unverified"] == ["a"] and not (tmp_path / "site" / "projects" / "a").exists()


# --- REQ-337, 338: 읽는 순서와 결과 없음 ------------------------------------------------------------------

def test_req337_latest_finished_run_and_its_page(tmp_path, gitlab):
    """실패한 실행도 값을 읽는다. 취소된 실행은 건너뛰고, CI 상태는 파이프라인으로 판정한다."""
    gitlab.add("g/a", pipeline(27, "canceled", job(30, status="canceled")),
               pipeline(26, "failed", job(22, status="failed", files={"t/TEST-a.xml": JUNIT_FAILED, "j/jacoco.xml": JACOCO}),
                        job(23, "lint", "failed", allow_failure=True)),
               pipeline(24, "success", job(20, files={"r.xml": junit("a", "b")})))
    run(tmp_path, lab_cfg(a="g/a"))
    document = result(tmp_path, "a", "unit", 26)
    assert document["source"] == {"type": "gitlab", "run": "26", "url": f"{URL}/g/a/-/pipelines/26", "artifacts": [22]}
    assert document["host"] == "lab" and document["commit"] == SHA and document["finishedAt"] == "2026-12-28T07:26:53Z"
    assert results.problems_in(document) == [] and result_files(tmp_path, "a") == ["unit/26.json"]
    ci = snapshot(tmp_path, "a")["ci"]
    assert (ci["runs"], ci["successes"], ci["lastFailed"], ci["failedCheckNames"]) == (2, 1, True, ["unit-test"])
    html = page(tmp_path, "a")
    assert row(html, "unit") == "Unit test 2/3 실패 1 80.0% 50.0% CI · GitLab f790faa 2026-12-28 07:26"
    assert f'href="{URL}/g/a/-/pipelines/26"' in card(html)
    assert status_of(tmp_path / "site", "a") == "crit"


def test_req337_kinds_can_come_from_different_pipelines(tmp_path, gitlab):
    """야간 E2E처럼 다른 파이프라인이 내는 종류는 거슬러 찾는다. 돌리지 않은 수동 작업은 결과가 아니다."""
    gitlab.add("g/a", pipeline(9, "success", job(3, files={"r.xml": junit("a")}), job(4, "e2e-test", "manual")),
               pipeline(8, "success", job(2, "e2e-test", files={"r.xml": junit("x", "y")})))
    run(tmp_path, lab_cfg(a="g/a"))
    assert result_files(tmp_path, "a") == ["e2e/8.json", "unit/9.json"]


@pytest.mark.parametrize("status, outcome, text", [
    ("failed", "failedWithoutResult", "결과 없이 실패"), ("success", "noResult", "결과 파일 없음")])
def test_req338_never_falls_back_to_last_success(tmp_path, gitlab, status, outcome, text):
    gitlab.add("g/a", pipeline(9, status, job(2, status=status)), pipeline(8, "success", job(1, files={"r.xml": junit("a")})))
    run(tmp_path, lab_cfg(a="g/a"))
    assert result_files(tmp_path, "a") == ["unit/9.json"] and result(tmp_path, "a", "unit", 9)["outcome"] == outcome
    shown = row(page(tmp_path, "a"), "unit")
    assert text in shown and "1/1" not in shown


def test_req338_test_report_when_files_were_not_kept(tmp_path, gitlab):
    """`reports:junit`만 쓴 작업은 내려받을 XML이 없어 테스트 리포트의 건수를 읽는다. 다른 작업의 건수는 섞지 않는다."""
    gitlab.add("g/a", pipeline(9, "failed", job(2, status="failed", files={"j/jacoco.xml": JACOCO}),
                               report=[suite("unit-test", 5, 1, 2, 1), suite("lint", 99)]))
    run(tmp_path, lab_cfg(a="g/a"))
    document = result(tmp_path, "a", "unit", 9)
    assert document["outcome"] == "measured" and document["tests"] == {"passed": 5, "failed": 2, "skipped": 2}
    assert document["coverage"]["branch"] == {"covered": 1, "total": 2}


# --- REQ-339: 토큰 -----------------------------------------------------------------------------------

def test_req339_token_goes_only_to_its_own_server(gitlab):
    seen = []

    def storage(target, token):
        seen.append(token)
        return 200, {}, b"zip"

    with listening(gitlab.reply) as server, listening(storage) as other:
        gitlab.add("g/a", pipeline(9, "success", job(1, files={"r.xml": junit("a")})))
        gitlab.redirect_artifacts_to = other
        status, _headers, body, trouble = REQUEST(
            server, TOKEN, "projects/g%2Fa/jobs/1/artifacts", {}, 5)
    assert (status, body, trouble) == (200, b"zip", "") and seen == [None] and gitlab.calls[-1][1] == TOKEN


def test_req339_token_is_not_published(tmp_path, gitlab, capsys):
    gitlab.add("g/a", pipeline(9, "success", job(1, files={"r.xml": junit("a")})))
    gitlab.failures["/artifacts"] = [(403, {})]
    out = run(tmp_path, lab_cfg("TD_GITLAB_TOKEN", a="g/a"), TD_GITLAB_TOKEN=TOKEN)
    rebuild_site(tmp_path / "site")
    assert {token for _path, token in gitlab.calls} == {TOKEN} and not [path for path, _ in gitlab.calls if TOKEN in path]
    written = "".join(path.read_text(errors="replace") for path in (tmp_path / "site").rglob("*") if path.is_file())
    printed = capsys.readouterr()
    assert TOKEN not in written + json.dumps(out) + printed.out + printed.err


def test_req339_empty_token_variable_is_a_failure(tmp_path, gitlab):
    """토큰을 쓰기로 했는데 비었으면 404를 비공개로 잘못 읽지 않도록 요청하지 않고 미확인으로 둔다."""
    gitlab.add("g/a", pipeline(9, "success"), visibility="public")
    out = run(tmp_path, lab_cfg("TD_GITLAB_TOKEN", a="g/a"))
    assert out["unverified"] == ["a"] and out["excluded"] == [] and gitlab.calls == []


# --- REQ-340: 서버 오류와 다시 읽기 ------------------------------------------------------------------------

def test_req340_retries_then_reports(tmp_path, gitlab):
    gitlab.add("g/a", pipeline(9, "success", job(1, files={"r.xml": junit("a")})))
    gitlab.failures = {"/pipelines": [(429, {"Retry-After": "0"}), (503, {})]}
    run(tmp_path, lab_cfg(a="g/a"))
    assert len(gitlab.paths("/pipelines")) == 3 and result(tmp_path, "a", "unit", 9)["outcome"] == "measured"
    gitlab.add("g/a", pipeline(10, "success", job(2, files={"r.xml": junit("a", "b")})))
    gitlab.failures = {"/jobs/2/artifacts": [(500, {})] * 9}
    out = run(tmp_path, None)
    snap = snapshot(tmp_path, "a")
    assert out["status"] == "degraded" and snap["sources"]["results"] == "failed" and snap["sources"]["ci"] == "ok"
    assert "HTTP 500" in next(item["reason"] for item in snap["problems"] if item["source"] == "results")
    assert "수집 실패" in card(page(tmp_path, "a")) and result_files(tmp_path, "a") == ["unit/9.json"]


def test_req340_same_pipeline_is_not_downloaded_again(tmp_path, gitlab):
    kept = job(1, files={"r.xml": junit("a!")})
    gitlab.add("g/a", pipeline(9, "failed", kept))
    run(tmp_path, lab_cfg(a="g/a"))
    expired = {key: value for key, value in kept.items() if key not in ("zip", "artifacts_file")}
    gitlab.add("g/a", pipeline(9, "failed", expired))       # 보관 기간이 지나 산출물이 사라졌다
    run(tmp_path, None)
    assert len(gitlab.paths("/artifacts")) == 1 and result(tmp_path, "a", "unit", 9)["tests"]["failed"] == 1
    gitlab.add("g/a", pipeline(9, "success", job(5, files={"r.xml": junit("a")})))      # 같은 파이프라인에서 다시 돌렸다
    run(tmp_path, None)
    assert result(tmp_path, "a", "unit", 9)["tests"] == {"passed": 1, "failed": 0, "skipped": 0}
