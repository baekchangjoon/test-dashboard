"""공통 결과 형식: 원본 결과 파일(JUnit, TRX, JaCoCo, Cobertura)을 결과 JSON 한 건으로 바꾼다.

수집 방식(GitHub Actions, GitLab CI, 뒤에 붙일 직접 실행)은 원본 파일을 가져오는 일만 하고, 값 계산은 모두 여기서 한다.
그래서 어디서 온 값이든 같은 기준으로 비교할 수 있다. 네트워크와 디스크를 쓰지 않는다.

규칙(테스트 건수):
  - 한 묶음 안에서 이름이 같은 테스트는 따로 센다(매개변수 테스트, 여러 모듈).
  - 여러 묶음(JDK, Python 버전 등)에서 돈 같은 테스트는 한 번만 센다. 하나라도 실패하면 실패, 하나라도 돌았으면 돈 것이다.
  - 0건은 통과가 아니라 "결과 파일 없음"이다.
규칙(커버리지):
  - 비율 대신 분자와 분모를 남긴다. 줄마다 합친 뒤 세므로 같은 보고서가 여러 묶음에 있어도 두 번 세지 않는다.
원본 파일은 믿지 않는다: 묶음과 파일의 크기·개수를 제한하고, 엔티티를 선언한 XML은 읽지 않는다.
"""
from __future__ import annotations

import collections
import fnmatch
import io
import json
import xml.etree.ElementTree as ElementTree
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.parsers import expat

from jsonschema import Draft202012Validator

SCHEMA_PATH = Path(__file__).parent / "schemas" / "result.schema.json"
KIND_LABELS = {"unit": "Unit test", "api": "API test", "e2e": "E2E test"}
KINDS = tuple(KIND_LABELS)
SOURCE_LABELS = {"github": "CI · GitHub", "gitlab": "CI · GitLab", "direct": "직접 실행"}

MEASURED = "measured"                            # 테스트 건수가 있다
FAILED_WITHOUT_RESULT = "failedWithoutResult"    # 실행이 실패했고 결과 파일도 없다(테스트 실패로 세지 않는다)
NO_RESULT = "noResult"                           # 실행은 성공했지만 결과 파일이 없거나 0건이다
OUTCOMES = (MEASURED, FAILED_WITHOUT_RESULT, NO_RESULT)

MAX_BUNDLE_BYTES = 50 * 1024 * 1024
MAX_FILE_BYTES = 50 * 1024 * 1024
MAX_TOTAL_BYTES = 200 * 1024 * 1024
MAX_ENTRIES = 20_000
TRX = "{http://microsoft.com/schemas/VisualStudio/TeamTest/2010}"

PASSED, FAILED, SKIPPED = "passed", "failed", "skipped"
_MERGE_ORDER = {SKIPPED: 0, PASSED: 1, FAILED: 2}      # 여러 묶음의 같은 테스트를 합칠 때 큰 쪽이 이긴다


class ResultError(Exception):
    """원본 파일을 결과로 바꿀 수 없다. 메시지는 게시해도 되는 사유다(파일 내용은 넣지 않는다)."""


# --- 파일 규칙 -----------------------------------------------------------------------------------

@dataclass(frozen=True)
class FileRule:
    """산출물 묶음 하나에서 어떤 파일을 읽을지. 값은 모두 글롭이다.

    bundle은 GitHub에서는 산출물 이름, GitLab에서는 산출물을 올린 작업 이름이다.
    파일 글롭은 `/`가 없으면 파일 이름에, 있으면 묶음 안 전체 경로에 맞춘다. `**/`는 맨 위 디렉터리도 포함한다.
    """
    bundle: tuple[str, ...]
    junit: tuple[str, ...] = ()
    coverage: tuple[str, ...] = ()
    exclude: tuple[str, ...] = ()


def standard_rules(kind: str, host_type: str = "github") -> tuple[FileRule, ...]:
    """설정이 없는 과제의 규칙.

    GitHub: `junit-<종류>[-구분]`과 `coverage-<종류>[-구분]`이라는 이름의 산출물.
    GitLab: 이름이 `<종류>-test`로 시작하는 작업(`unit-test`, `unit-test: [17]` 등)이 올린 XML 파일 전부.
    """
    if host_type == "gitlab":
        return (FileRule(bundle=(f"{kind}-test*",), junit=("*.xml",), coverage=("*.xml",)),)
    return (FileRule(bundle=(f"junit-{kind}", f"junit-{kind}-*"), junit=("*.xml", "*.trx")),
            FileRule(bundle=(f"coverage-{kind}", f"coverage-{kind}-*"), coverage=("*.xml",)))


def matches_any(text: str, patterns: tuple[str, ...]) -> bool:
    return any(fnmatch.fnmatchcase(text, pattern) for pattern in patterns)


def _path_matches(path: str, patterns: tuple[str, ...]) -> bool:
    name = path.rsplit("/", 1)[-1]
    for pattern in patterns:
        if "/" not in pattern:
            if fnmatch.fnmatchcase(name, pattern):
                return True
        elif fnmatch.fnmatchcase(path, pattern) or (
                pattern.startswith("**/") and fnmatch.fnmatchcase(path, pattern[3:])):
            return True
    return False


# --- 안전하게 읽기 ----------------------------------------------------------------------------------

def _parse_xml(data: bytes, label: str) -> ElementTree.Element:
    """XML을 읽는다. 엔티티를 선언한 문서는 거부한다(외부 참조와 확장 공격). DOCTYPE만 있는 JaCoCo 파일은 읽는다."""
    def refuse(*_args):
        raise ResultError(f"{label}: 엔티티를 선언한 XML은 읽지 않는다")

    scanner = expat.ParserCreate()
    scanner.EntityDeclHandler = refuse
    try:
        scanner.Parse(data, True)
        return ElementTree.fromstring(data)
    except (expat.ExpatError, ElementTree.ParseError, ValueError, LookupError):
        raise ResultError(f"{label}: XML을 읽을 수 없다") from None


def read_bundle(body: bytes, rules: tuple[FileRule, ...], label: str) -> tuple[list[bytes], list[bytes]]:
    """zip 묶음에서 (테스트 결과 파일들, 커버리지 파일들)을 경로 순서로 꺼낸다."""
    if len(body) > MAX_BUNDLE_BYTES:
        raise ResultError(f"{label}: 묶음이 너무 크다")
    tests: list[bytes] = []
    coverage: list[bytes] = []
    total = 0
    try:
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_ENTRIES:
                raise ResultError(f"{label}: 파일이 너무 많다")
            for info in sorted(entries, key=lambda item: item.filename):
                if info.is_dir():
                    continue
                allowed = [rule for rule in rules if not _path_matches(info.filename, rule.exclude)]
                is_test = any(_path_matches(info.filename, rule.junit) for rule in allowed)
                is_coverage = any(_path_matches(info.filename, rule.coverage) for rule in allowed)
                if not is_test and not is_coverage:
                    continue
                total += info.file_size
                if info.file_size > MAX_FILE_BYTES or total > MAX_TOTAL_BYTES:
                    raise ResultError(f"{label}: 결과 파일이 너무 크다")
                data = archive.read(info)
                if is_test:
                    tests.append(data)
                if is_coverage:
                    coverage.append(data)
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError, EOFError, OSError):
        raise ResultError(f"{label}: 묶음을 풀 수 없다") from None
    return tests, coverage


# --- 테스트 건수 ----------------------------------------------------------------------------------

def _junit_cases(root: ElementTree.Element):
    for case in root.iter("testcase"):
        if case.find("failure") is not None or case.find("error") is not None:
            status = FAILED
        else:
            status = SKIPPED if case.find("skipped") is not None else PASSED
        yield (case.get("classname") or "", case.get("name") or ""), status


def _trx_cases(root: ElementTree.Element):
    classes = {}
    for test in root.iter(f"{TRX}UnitTest"):
        method = test.find(f"{TRX}TestMethod")
        classes[test.get("id")] = (method.get("className") or "") if method is not None else ""
    for result in root.iter(f"{TRX}UnitTestResult"):
        outcome = result.get("outcome") or ""
        status = PASSED if outcome == "Passed" else (
            FAILED if outcome in ("Failed", "Error", "Timeout", "Aborted") else SKIPPED)
        yield (classes.get(result.get("testId"), ""), result.get("testName") or ""), status


def count_tests(bundles: list[list[bytes]], label: str = "테스트 결과") -> dict | None:
    """묶음마다의 테스트 결과 파일들을 합쳐 {passed, failed, skipped}로 센다. 테스트가 0건이면 None."""
    merged: dict[tuple, str] = {}
    for files in bundles:
        seen: collections.Counter = collections.Counter()
        for data in files:
            root = _parse_xml(data, label)
            if root.tag in ("testsuite", "testsuites"):
                cases = _junit_cases(root)
            elif root.tag == f"{TRX}TestRun":
                cases = _trx_cases(root)
            else:
                continue            # 글롭에 걸린 다른 XML
            for key, status in cases:
                seen[key] += 1
                numbered = (*key, seen[key])
                current = merged.get(numbered)
                if current is None or _MERGE_ORDER[status] > _MERGE_ORDER[current]:
                    merged[numbered] = status
    if not merged:
        return None
    counts = collections.Counter(merged.values())
    return {name: counts[name] for name in (PASSED, FAILED, SKIPPED)}


# --- 커버리지 -------------------------------------------------------------------------------------

def _int(value) -> int:
    try:
        return max(0, int(value or 0))
    except ValueError:
        raise ResultError("커버리지 파일: 숫자가 아닌 값이 있다") from None


def _jacoco_lines(root: ElementTree.Element):
    """(줄 식별자, 덮였는가, 덮인 분기 수, 전체 분기 수). 모듈 이름은 보고서 이름과 group 이름으로 구분한다."""
    def walk(node, module):
        for group in node.findall("group"):
            yield from walk(group, (*module, group.get("name")))
        for package in node.findall("package"):
            for source in package.findall("sourcefile"):
                for line in source.findall("line"):
                    covered, missed = _int(line.get("cb")), _int(line.get("mb"))
                    yield ((*module, package.get("name"), source.get("name"), line.get("nr")),
                           _int(line.get("ci")) > 0, covered, covered + missed)
    yield from walk(root, (root.get("name"),))


def _cobertura_lines(root: ElementTree.Element):
    for node in root.iter("class"):
        for line in node.findall("lines/line"):
            covered = total = 0
            condition = line.get("condition-coverage") or ""        # 예: "50% (1/2)"
            if "(" in condition and "/" in condition:
                left, _, right = condition.rsplit("(", 1)[1].rstrip(") ").partition("/")
                covered, total = _int(left), _int(right)
            yield (node.get("filename"), line.get("number")), _int(line.get("hits")) > 0, covered, total


def count_coverage(files: list[bytes], label: str = "커버리지") -> dict | None:
    """커버리지 파일들을 줄 단위로 합쳐 {line: {covered, total}, branch: {…} | None}. 읽을 줄이 없으면 None."""
    lines: dict[tuple, tuple[bool, int, int]] = {}
    for data in files:
        root = _parse_xml(data, label)
        if root.tag == "report":
            rows = _jacoco_lines(root)
        elif root.tag == "coverage":
            rows = _cobertura_lines(root)
        else:
            continue
        for key, hit, covered, total in rows:
            old_hit, old_covered, old_total = lines.get(key, (False, 0, 0))
            lines[key] = (hit or old_hit, max(covered, old_covered), max(total, old_total))
    if not lines:
        return None
    branch_total = sum(total for _, _, total in lines.values())
    return {
        "line": {"covered": sum(1 for hit, _, _ in lines.values() if hit), "total": len(lines)},
        "branch": {"covered": sum(covered for _, covered, _ in lines.values()), "total": branch_total}
        if branch_total else None,
    }


# --- 결과 JSON ------------------------------------------------------------------------------------

def build(*, project: str, host: str, repo: str, kind: str, source: dict, commit: str, branch: str, finished_at: str,
          run_failed: bool, bundles: list[tuple[list[bytes], list[bytes]]], counted: dict | None = None) -> dict:
    """결과 JSON 한 건. bundles는 묶음마다의 (테스트 결과 파일들, 커버리지 파일들)이다.

    통과율과 커버리지는 늘 같은 실행에서 온다. 테스트 건수가 없으면 커버리지만 있어도 측정으로 보지 않는다.
    counted는 파일이 없을 때만 쓰는, 서버가 센 건수다(GitLab 테스트 리포트).
    """
    tests = count_tests([test_files for test_files, _ in bundles]) or counted
    coverage = count_coverage([data for _, files in bundles for data in files]) if tests else None
    outcome = MEASURED if tests else (FAILED_WITHOUT_RESULT if run_failed else NO_RESULT)
    return {"schema": 1, "project": project, "host": host, "repo": repo, "kind": kind, "source": source, "commit": commit,
            "branch": branch, "finishedAt": finished_at, "outcome": outcome, "tests": tests, "coverage": coverage}


_validator: Draft202012Validator | None = None


def problems_in(document) -> list[str]:
    """스키마를 어긴 곳(없으면 빈 목록)."""
    global _validator
    if _validator is None:
        _validator = Draft202012Validator(json.loads(SCHEMA_PATH.read_text(encoding="utf-8")))
    return [f"{'.'.join(str(part) for part in error.absolute_path) or '<root>'}: {error.message}"
            for error in _validator.iter_errors(document)]


def belongs_to(document: dict, project) -> bool:
    """결과가 지금 설정의 서버와 저장소에서 온 것인가(저장소를 바꾼 과제에 예전 결과를 쓰지 않는다)."""
    return document["host"] == project.host and document["repo"] == project.repo


def load_all(project_dir: Path, kind: str) -> tuple[list[dict], list[str]]:
    """`projects/<name>/results/<kind>/*.json`을 끝난 시각 순서로. 깨졌거나 스키마를 어긴 파일은 버리고 사유를 남긴다."""
    folder = Path(project_dir) / "results" / kind
    kept, reasons = [], []
    for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            reasons.append(f"결과 {kind}/{path.name}을 버렸다: JSON을 읽을 수 없다({type(exc).__name__})")
            continue
        errors = problems_in(document)
        if errors or document["kind"] != kind:
            reasons.append(f"결과 {kind}/{path.name}을 버렸다: {errors[0] if errors else 'kind가 폴더와 다르다'}")
            continue
        kept.append(document)
    kept.sort(key=lambda item: (item["finishedAt"], item["source"]["run"]))
    return kept, reasons
