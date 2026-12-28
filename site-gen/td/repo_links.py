"""저장소의 웹 주소(커밋, 파일과 줄, 비교, CI 실행 목록)를 만든다. GitHub와 GitLab은 주소 모양이 다르다.

파이프라인은 `run-all.sh`에서 `python -m td.repo_links <sut.yaml>`로 SUT 저장소의 웹 주소를 얻어 `run.json`의 `repository`에
남긴다. 게시된 사이트는 공개라서, 로그인하지 않고 읽을 수 있는 저장소의 주소만 남긴다(그 밖은 `null`).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.parse
from dataclasses import dataclass
from pathlib import Path

import yaml

COMMIT = re.compile(r"[0-9a-f]{7,64}")
PUBLIC_CHECK_SECONDS = 20
_SSH_SHORT = re.compile(r"^(?:[^@/:]+@)?([^/:]+):(?!//)(.+)$")          # git@host:group/repo.git
_REPO_PATH = re.compile(r"[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)+")


@dataclass(frozen=True)
class RepoLinks:
    """저장소 하나의 웹 주소. type은 "github" 또는 "gitlab"이고 url은 저장소 첫 화면(끝에 `/` 없음)이다."""
    type: str
    url: str

    @property
    def _base(self) -> str:
        return f"{self.url}/-" if self.type == "gitlab" else self.url

    def commit(self, commit) -> str | None:
        """커밋 페이지. 커밋 번호가 아니면 None."""
        return f"{self._base}/commit/{commit}" if COMMIT.fullmatch(str(commit or "")) else None

    def checks(self, commit) -> str | None:
        """그 커밋에서 돈 검사 목록."""
        page = self.commit(commit)
        return page and (f"{page}/pipelines" if self.type == "gitlab" else f"{page}/checks")

    def compare(self, base, head) -> str | None:
        """두 커밋 사이의 변경."""
        if not COMMIT.fullmatch(str(base or "")) or not COMMIT.fullmatch(str(head or "")):
            return None
        return f"{self._base}/compare/{base}...{head}"

    def file(self, commit, path, start: int | None = None, end: int | None = None) -> str | None:
        """그 커밋의 파일. 줄 번호를 주면 그 줄(들)이 강조된다."""
        if not COMMIT.fullmatch(str(commit or "")) or not path or ".." in str(path).split("/"):
            return None
        anchor = ""
        if start:
            last = "" if not end or end == start else f"-{'' if self.type == 'gitlab' else 'L'}{end}"
            anchor = f"#L{start}{last}"
        return f"{self._base}/blob/{commit}/{urllib.parse.quote(str(path).lstrip('/'))}{anchor}"

    def branch(self, name) -> str | None:
        return f"{self._base}/tree/{urllib.parse.quote(str(name))}" if name else None

    def commits(self, branch) -> str | None:
        """브랜치의 커밋 목록."""
        return f"{self._base}/commits/{urllib.parse.quote(str(branch))}" if branch else None

    def runs(self, branch) -> str | None:
        """브랜치의 CI 실행 목록."""
        if not branch:
            return None
        if self.type == "gitlab":
            return f"{self._base}/pipelines?{urllib.parse.urlencode({'ref': branch})}"
        return f"{self.url}/actions?{urllib.parse.urlencode({'query': f'branch:{branch}'})}"

    def run(self, run_id) -> str:
        return f"{self._base}/pipelines/{run_id}" if self.type == "gitlab" else f"{self.url}/actions/runs/{run_id}"


def from_clone_url(clone_url: str) -> RepoLinks | None:
    """클론 주소를 웹 주소로. 주소 안의 계정 정보는 버린다. 로컬 경로이거나 어떤 서버인지 모르면 None."""
    text = str(clone_url or "").strip()
    if "://" in text:
        parts = urllib.parse.urlsplit(text)
        if parts.scheme not in ("https", "ssh") or not parts.hostname:
            return None
        host = parts.hostname + (f":{parts.port}" if parts.port and parts.scheme == "https" else "")
        path = parts.path
    else:
        match = _SSH_SHORT.match(text)
        if not match or text.startswith(("/", ".", "~")):
            return None
        host, path = match.groups()
    path = path.strip("/").removesuffix(".git")
    name = host.split(":")[0].lower()
    kind = "github" if name == "github.com" else "gitlab" if "gitlab" in name.split(".") else None
    if kind is None or not _REPO_PATH.fullmatch(path) or ".." in path.split("/"):
        return None
    return RepoLinks(kind, f"https://{host}/{path}")


def from_dict(data) -> RepoLinks | None:
    """`run.json`의 `repository`. 없거나(예전 run) 모양이 틀리면 None."""
    if not isinstance(data, dict) or data.get("type") not in ("github", "gitlab") or \
            not re.fullmatch(r"https://[^\s\"'<>@?#]+[^/\s\"'<>@?#]", str(data.get("url") or "")):
        return None
    return RepoLinks(data["type"], data["url"])


def is_public(links: RepoLinks, timeout: float = PUBLIC_CHECK_SECONDS) -> bool:
    """로그인하지 않고 읽히는가. 이 PC에 저장된 자격 증명(설정 파일, .netrc, 도우미)은 쓰지 않는다."""
    with tempfile.TemporaryDirectory() as empty_home:
        env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        env.update(HOME=empty_home, XDG_CONFIG_HOME=empty_home, GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="true",
                   GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        try:
            done = subprocess.run(["git", "-c", "credential.helper=", "ls-remote", "--quiet", f"{links.url}.git", "HEAD"],
                                  cwd=empty_home, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
        except (OSError, subprocess.TimeoutExpired):
            return False
    return done.returncode == 0


def describe(sut_file, public=is_public) -> dict | None:
    """`run.json`에 남길 `{type, url, sources}`. 공개로 확인되지 않으면 None이다. sources는 소스 루트(저장소 기준)다."""
    try:
        data = yaml.safe_load(Path(sut_file).read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return None
    links = from_clone_url(data.get("repo")) if isinstance(data, dict) else None
    if links is None or not public(links):
        return None
    return {"type": links.type, "url": links.url, "sources": str(data.get("sources") or "").strip("/")}


def main(argv: list[str] | None = None) -> int:
    """JSON 한 줄을 낸다. 링크는 덤이므로 무엇이 틀려도 파이프라인을 멈추지 않는다(`null`)."""
    args = sys.argv[1:] if argv is None else argv
    try:
        found = describe(args[0])
    except Exception as exc:  # noqa: BLE001
        print(f"repo_links: {type(exc).__name__}", file=sys.stderr)
        found = None
    print(json.dumps(found, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
