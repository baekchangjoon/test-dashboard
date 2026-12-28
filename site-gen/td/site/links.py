"""화면의 글자가 여는 곳(요구사항 REQ-346~357, 목록은 docs/superpowers/specs/2026-12-28-dashboard-links-inventory.md).

고르는 순서: (1) 대시보드 안의 그 항목 화면, (2) 원본(커밋, 파일과 줄, CI 실행, Sonar), (3) 없으면 글자 그대로.
대시보드 안의 주소는 파일이 있을 때만 준다. SonarQube는 로그인이 필요하므로 `auth`로 표시한다.
"""
from __future__ import annotations

import json
import re
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from td import repo_links
from td.repo_links import RepoLinks

DASHBOARD_FILES = "https://github.com/baekchangjoon/test-dashboard/blob/main/"      # 화면이 이름을 적는 이 저장소의 설정 파일
SONAR_TITLE = "SonarQube에서 엽니다(로그인 필요)"


@dataclass(frozen=True)
class Link:
    href: str
    title: str = ""
    auth: bool = False


def link(href: str | None, title: str = "") -> Link | None:
    return Link(href, title) if href else None


def stage_link(href: str | None) -> Link | None:
    """단계 이름. 화면이 없는 단계는 단계 기록(JSON)을 열므로 title로 알린다."""
    return link(href, "단계 기록(JSON)" if href and href.endswith(".json") else "")


# --- 과제 -------------------------------------------------------------------------------------------

SONAR_METRICS = {"sonar.gate": None, "sonar.coverage": "coverage", "sonar.vulnerabilities": "vulnerabilities",
                 "sonar.bugs": "bugs", "sonar.codeSmells": "code_smells"}
# 지표 → 그 값의 근거를 보여 주는 리포트(run 디렉터리 기준). 앞의 것부터 있는 파일을 쓴다.
RUN_REPORTS: dict[str, tuple[str, ...]] = {
    "tests.passRate": ("coverage/coverage.html?suite=blackbox#tc-table",),
    "coverage.line": ("coverage/blackbox/attributed/html/index.html", "coverage/coverage.html#suite-blackbox"),
    "coverage.aggregateLine": ("coverage/blackbox/aggregate/html/index.html", "coverage/coverage.html#suite-blackbox"),
    "e2e.passRate": ("compare/compare.html#metric-passed",),
    "hotspot.topScore": ("hotspot/hotspots.html",),
    "hotspot.topName": ("hotspot/hotspots.html",),
    "tia.selectedRatio": ("tia/tia.html",),
    "run.durationSec": ("index.html#stages-title",),
    "sonar.gate": ("sonar/sonar.html#quality-gate",),
    "sonar.coverage": ("sonar/sonar.html#measures",),
    "sonar.vulnerabilities": ("sonar/sonar.html?type=VULNERABILITY#issues",),
    "sonar.bugs": ("sonar/sonar.html?type=BUG#issues",),
    "sonar.codeSmells": ("sonar/sonar.html?type=CODE_SMELL#issues",),
}
# 지표 → 과제 페이지의 자리(탭, 요소 id)
PAGE_ANCHORS = {
    "ci.successRate": ("overview", "ci-history"), "ci.runs": ("overview", "ci-history"), "ci.failures": ("overview", "ci-history"),
    "ci.history": ("overview", "ci-history"), "tests.passRate": ("tests", "panel-tests"),
    "coverage.line": ("coverage", "panel-coverage"), "coverage.aggregateLine": ("coverage", "panel-coverage"),
    "e2e.passRate": ("generation", "panel-generation"), "hotspot.topScore": ("hotspot", "panel-hotspot"),
    "hotspot.topName": ("hotspot", "panel-hotspot"), "tia.selectedRatio": ("overview", "impact"),
    "run.durationSec": ("runs", "panel-runs"), "sonar.issues": ("quality", "quality-sonar-vulnerabilities"),
    **{name: ("quality", f"quality-{name.replace('.', '-')}") for name in SONAR_METRICS},
}


def report(run_dir: Path, run_href: str, target: str) -> str | None:
    """run 디렉터리에 그 파일이 있을 때만 주소(물음표와 # 뒤는 그대로 붙인다)."""
    path = re.split(r"[?#]", target, maxsplit=1)[0]
    return f"{run_href}{target}" if (Path(run_dir) / path).is_file() else None


def run_metric(run_dir: Path, run_href: str, metric: str) -> Link | None:
    for target in RUN_REPORTS.get(metric, ()):
        if (href := report(run_dir, run_href, target)) is not None:
            return Link(href)
    return None


# 단계 → 그 단계가 만든 화면(run 디렉터리 기준). 화면이 없는 단계는 단계 기록(JSON)을 연다
STAGE_REPORTS = {"S01": "coverage/coverage.html?suite=blackbox#tc-table", "S03": "ontology/jqa.html", "S04": "ontology/jqa.html",
                 "S05": "ontology/owl.html", "S07": "index.html#reports-title", "S08": "coverage/coverage.html", "S09": "hotspot/hotspots.html",
                 "S10": "tia/tia.html", "S11": "sonar/sonar.html", "S12": "compare/compare.html"}


def stage_href(run_dir: Path, run_href: str, stage_id: str) -> str | None:
    """단계 이름이 여는 곳. 화면도 기록도 없으면 None."""
    target = STAGE_REPORTS.get(stage_id)
    return (target and report(run_dir, run_href, target)) or report(run_dir, run_href, f"stages/{stage_id}.json")


def sonar_metric(dashboard_url: str | None, metric: str) -> Link | None:
    """SonarQube 서버의 그 지표 화면."""
    if not dashboard_url or metric not in SONAR_METRICS:
        return None
    return sonar_measure(dashboard_url, SONAR_METRICS[metric])


def sonar_measure(dashboard_url: str | None, key: str | None = None) -> Link | None:
    """SonarQube 서버의 과제 화면, key(`code_smells` 같은 Sonar 지표 이름)를 주면 그 지표 화면."""
    if not re.match(r"https?://", str(dashboard_url or "")):
        return None
    if key is None:
        return Link(dashboard_url, SONAR_TITLE, auth=True)
    parts = urllib.parse.urlsplit(dashboard_url)
    project = urllib.parse.parse_qs(parts.query).get("id")
    if not project or not parts.path.endswith("/dashboard"):
        return Link(dashboard_url, SONAR_TITLE, auth=True)
    root = f"{parts.scheme}://{parts.netloc}{parts.path.removesuffix('/dashboard')}"
    return Link(f"{root}/component_measures?{urllib.parse.urlencode({'id': project[0], 'metric': key})}", SONAR_TITLE, auth=True)


def repo_of(project: dict) -> RepoLinks | None:
    """과제 설정의 저장소. 저장소가 있는 과제는 공개로 확인된 것만 그려진다."""
    return project["host"].links(project["repo"])


def run_repo(project: dict, run: dict) -> RepoLinks | None:
    """run이 분석한 저장소. 예전 run에는 주소가 없으므로 과제 설정의 저장소를 쓴다."""
    return repo_links.from_dict(run.get("repository")) or repo_of(project)


def page_anchor(project: dict, metric: str, prefix: str = "") -> str | None:
    """과제 페이지에서 그 지표가 있는 자리. 그 탭이 화면에 없으면 None."""
    tab, anchor = PAGE_ANCHORS.get(metric, (None, None))
    if tab not in project["tabs"] or (anchor == "ci-history" and project["pipeline"]):
        return None
    return f"{prefix}#{anchor}"


def reason(project: dict, metric: str | None, prefix: str = "") -> Link | None:
    """판정 사유가 여는 곳: 실패한 실행과 검사는 CI의 그 화면, 나머지는 과제 페이지의 그 지표."""
    if metric == "ci.lastFailed":
        recent = project["ciRecent"]
        last = recent[-1] if recent and not recent[-1]["ok"] else None
        return link(last["url"], "실패한 CI 실행") if last else link(project["ciPage"], "CI 실행 목록")
    if metric == "ci.failedChecks":
        return link(project["ciChecksUrl"] or project["ciPage"], "실패한 검사")
    return value(project, metric or "", prefix)


def value(project: dict, metric: str, prefix: str = "") -> Link | None:
    """지표가 있는 과제 페이지의 자리. CI 지표를 그 페이지에 보여 주지 않는 과제(파이프라인)는 CI 실행 목록."""
    href = page_anchor(project, metric, prefix)
    if href is None and metric.startswith("ci."):
        return link(project["ciPage"], "CI 실행 목록")
    return link(href)


def metric(project: dict, name: str) -> Link | None:
    """과제 페이지의 KPI가 여는 곳: 파이프라인 과제는 최신 run의 리포트, 그 밖은 CI 실행 목록과 SonarQube."""
    if project["pipeline"]:
        run_dir = Path(project["latestRunDir"])
        return run_metric(run_dir, f"../../suts/{project['sut']}/runs/{run_dir.name}/", name)
    if name.startswith("ci."):
        return link(project["ciPage"], "CI 실행 목록")
    return sonar_metric(project["sonarUrl"], name)


# --- hotspot: 메서드가 시작하는 줄 ----------------------------------------------------------------------

_MAP_DATA = re.compile(r'<script type="application/json" id="hotspot-map-data">(.*?)</script>', re.S)


def hotspot_lines(run_dir: Path) -> dict[tuple[str, str], tuple[int, int]]:
    """(파일, `클래스.메서드`) → (첫 줄, 끝 줄). hotspot 리포트가 싣는 표에서 읽는다. 없거나 모양이 다르면 빈 표."""
    try:
        found = _MAP_DATA.search((Path(run_dir) / "hotspot" / "hotspots.html").read_text(encoding="utf-8", errors="replace"))
        methods = json.loads(found.group(1))["methods"] if found else []
        lines: dict[tuple[str, str], tuple[int, int]] = {}
        for item in methods:
            lines.setdefault((item["file"], f"{item['cls']}.{item['name']}"), (int(item["start"]), int(item["end"])))
        return lines
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def jacoco_source(html_dir: str, source: str, line: int | None = None) -> str:
    """JaCoCo HTML 안에서 그 소스 파일의 화면. source는 `org/a/B.java`다."""
    path = PurePosixPath(source)
    package = ".".join(path.parts[:-1]) or "default"
    return f"{html_dir}/{package}/{path.name}.html{f'#L{line}' if line else ''}"


def jacoco_line(page: Path, start: int | None, end: int | None) -> int | None:
    """그 메서드에서 JaCoCo가 색을 칠한 첫 줄. JaCoCo는 실행되는 줄에만 자리(id)를 달아서 선언 줄로는 갈 수 없다."""
    if not start:
        return None
    try:
        lines = {int(number) for number in re.findall(r'id="L(\d+)"', Path(page).read_text(encoding="utf-8", errors="replace"))}
    except OSError:
        return None
    return min((line for line in lines if start <= line <= (end or start)), default=None)


# --- run 아래 화면(커버리지, 비교, Sonar, det)이 함께 쓰는 문맥 ----------------------------------------------------

@dataclass(frozen=True)
class RunLinks:
    """run 하나의 화면들이 쓰는 주소. 리포트는 run 디렉터리의 한 칸 아래(`coverage/`)에 있다고 본다."""
    run_id: str | None = None
    commit: str | None = None
    repo: RepoLinks | None = None
    sources: str = ""                                    # 저장소에서 소스 루트까지(`src/main/java`)
    reports: frozenset[str] = frozenset()                # 이 run에 있는 파일(run 디렉터리 기준)
    source_files: tuple[str, ...] = field(default=())     # 소스 루트 기준 파일 목록
    up: str = "../"

    @property
    def run_page(self) -> str:
        return f"{self.up}index.html"

    @property
    def sut_page(self) -> str:
        return f"{self.up}../../index.html"

    @property
    def commit_page(self) -> str | None:
        return self.repo.commit(self.commit) if self.repo else None

    def file(self, path, start: int | None = None, end: int | None = None) -> str | None:
        """저장소 기준 경로의 파일."""
        return self.repo.file(self.commit, path, start, end) if self.repo else None

    def source(self, key, start: int | None = None) -> str | None:
        """소스 루트 기준 경로(`org/a/B.java`)의 파일."""
        return self.file(f"{self.sources}/{key}".lstrip("/"), start) if key else None

    def class_file(self, name) -> str | None:
        """클래스 이름(패키지는 있어도 없어도 된다)의 파일. 후보가 하나일 때만 준다."""
        tail = re.split(r"[$#]", str(name))[0].replace(".", "/")
        found = [key for key in self.source_files if f"/{PurePosixPath(key).with_suffix('')}".endswith(f"/{tail}")]
        return self.source(found[0]) if tail and len(found) == 1 else None

    def report(self, target: str) -> str | None:
        """같은 run의 다른 리포트. 없으면 None."""
        return f"{self.up}{target}" if re.split(r"[?#]", target, maxsplit=1)[0] in self.reports else None

    def generation(self, gen_id, **query) -> str | None:
        """생성 묶음의 테스트 목록(커버리지 화면을 그 묶음으로 거른 것)."""
        return self.report(f"coverage/coverage.html?{urllib.parse.urlencode({'suite': f'e2e-{gen_id}', **query})}#tc-table")


NO_LINKS = RunLinks()


def for_run(run: dict, out_dir: Path) -> RunLinks:
    """조립된 run 사이트 디렉터리에서 문맥을 만든다. 저장소 주소가 없는 예전 run이면 저장소 링크만 빠진다."""
    out_dir = Path(out_dir)
    repository = run.get("repository") if isinstance(run.get("repository"), dict) else {}
    source_root = out_dir / "coverage" / "src"
    return RunLinks(
        run_id=run.get("runId"), commit=run.get("commit"), repo=repo_links.from_dict(repository),
        sources=str(repository.get("sources") or "").strip("/"),
        reports=frozenset(path.relative_to(out_dir).as_posix() for pattern in ("*/*.html", "cucumber/*/index.html", "coverage/*/*/html/index.html")
                          for path in out_dir.glob(pattern)) | {"index.html"},
        source_files=tuple(sorted(path.relative_to(source_root).as_posix() for path in source_root.rglob("*") if path.is_file()))
        if source_root.is_dir() else ())


SONAR_RULE_LANGUAGES = {"java": "java", "kotlin": "kotlin", "python": "python", "go": "go", "php": "php", "ruby": "ruby", "scala": "scala",
                        "xml": "xml", "docker": "docker", "terraform": "terraform", "kubernetes": "kubernetes",
                        "javascript": "javascript", "typescript": "typescript", "csharpsquid": "csharp", "css": "css", "Web": "html",
                        "secrets": "secrets", "text": "text"}


def sonar_rule(rule) -> str | None:
    """규칙 번호(`java:S1192`)의 공개 설명 페이지. 로그인하지 않아도 열린다."""
    language, _, number = str(rule or "").partition(":")
    if language not in SONAR_RULE_LANGUAGES or not re.fullmatch(r"S\d+", number):
        return None
    return f"https://rules.sonarsource.com/{SONAR_RULE_LANGUAGES[language]}/RSPEC-{number[1:]}/"


def sonar_location(component) -> str | None:
    """Sonar 위치(`프로젝트키:src/main/java/A.java`)에서 저장소 기준 경로."""
    _, found, path = str(component or "").partition(":")
    return path if found and path else None
