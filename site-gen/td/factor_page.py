"""팩터 조합 페이지(노선도·관문·꽃잎, 직접 조합): 작업 폴더 준비, 데이터 검사, 계산, 조립.

extract-factors 스킬(모델)이 쓰는 것은 `factors.json`(schemas/factor-page.schema.json)뿐이다. 개수, 조합, 기준값, 멈춘 곳은 여기서
계산하고 화면은 고정된 JS가 그린다. 그래서 같은 `factors.json`이면 같은 페이지다. 이 모듈은 모델을 부르지 않는다.

    python -m td.factor_page workspace --sut-file F --src DIR --commit SHA --skill DIR --out DIR [--tests GLOB]... [--read-only]
    python -m td.factor_page check  --data factors.json [--src DIR --scope scope.txt]     # 문제를 한 줄씩 내고 종료 코드 1
    python -m td.factor_page save   --data DIR --sut NAME --commit SHA --skill-commit SHA --to DIR
    python -m td.factor_page render --data factors.json --sut-file F --commit SHA --out index.html [--back URL]
"""
from __future__ import annotations

import argparse
import datetime
import itertools
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

import yaml
from jsonschema import Draft202012Validator

from td import redact, repo_links
from td.site import pages

HERE = Path(__file__).resolve().parent
SCHEMA_PATH = HERE / "schemas" / "factor-page.schema.json"
STATIC_DIR = HERE / "site" / "static" / "factor-page"
PROMPTS_DIR = HERE.parents[1] / "prompts"
SCRIPTS = ("core.js", "views.js", "mix.js")
SKILL_NAME = "extract-factors"
OPTIONAL_REPORTS = ("factors.md", "error-code-report.md")
NEEDS_RUN = ("결함 의심", "보강 추천")            # 스킬: 보내 보지 않고는 붙이지 않는 판정
FAILED_STATUS = re.compile(r"(?<!\d)[45]\d\d(?!\d)")
TEST_METHOD = re.compile(
    r"@(?:Test|ParameterizedTest|RepeatedTest|TestFactory)\b(?:(?!@(?:Test|ParameterizedTest|RepeatedTest|TestFactory)\b)[\s\S])*?"
    r"(?:\bvoid|\bfun|>|\bCollection|\bStream|\bIterable)\s+`?(\w+)`?\s*\(")
NAME_SUFFIX = re.compile(r"\s+(?:#\d+|\[.*\])$")


class FactorPageError(Exception):
    """사람이 고쳐야 하는 입력 문제. 그대로 화면에 낸다."""


# ---------- 작업 폴더 ----------

def scope_files(src: Path, sut_file: Path, patterns: list[str] | None) -> list[str]:
    """범위의 테스트 파일(저장소 기준 경로). --tests가 없으면 expected-tests.yaml의 클래스다."""
    if patterns:
        found = {p.relative_to(src).as_posix() for g in patterns for p in Path(src).glob(g) if p.is_file()}
        if not found:
            raise FactorPageError(f"--tests에 맞는 파일이 없다: {', '.join(patterns)}")
        return sorted(found)
    expected = Path(sut_file).parent / "expected-tests.yaml"
    if not expected.exists():
        raise FactorPageError(f"범위를 정하지 못했다. {expected}가 없으니 --tests '<글롭>'으로 테스트 파일을 준다.")
    blackbox = (yaml.safe_load(expected.read_text(encoding="utf-8")) or {}).get("blackbox") or {}
    test_root = _sut(sut_file).get("blackbox", {}).get("test_sources", "src/test/java")
    found, lost = [], []
    for name in blackbox.get("classes") or {}:
        paths = sorted((Path(src) / test_root).rglob(f"{name}.java"))
        (found.append(paths[0].relative_to(src).as_posix()) if len(paths) == 1 else lost.append(name))
    if lost or not found:
        raise FactorPageError(f"{expected.name}의 클래스를 소스에서 하나로 찾지 못했다: {', '.join(lost) or '클래스 없음'}")
    return sorted(found)


def _sut(sut_file) -> dict:
    data = yaml.safe_load(Path(sut_file).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise FactorPageError(f"{sut_file}: 최상위가 매핑이 아니다")
    return data


def _run_info(sut: dict) -> str:
    rows = [("JDK", sut.get("java")), ("빌드", (sut.get("build") or {}).get("cmd")), ("실행 파일", sut.get("jar")),
            ("프로필", (sut.get("runtime") or {}).get("profile")), ("DB", (sut.get("runtime") or {}).get("db")),
            ("스키마", (sut.get("runtime") or {}).get("ddl")), ("상태 확인", sut.get("health")),
            ("로그인", (sut.get("auth") or {}).get("login"))]
    lines = [f"- {name}: `{value}`" for name, value in rows if value]
    return "\n".join(lines + ["- 로그인 계정은 테스트 도우미에 있는 것을 쓴다. 포트는 비어 있는 것을 고른다."])


PROBE = ("스킬의 \"보내 보기\"까지 한다. 서비스는 이 폴더의 `src/`에서 빌드해 직접 띄운 것만 쓰고, 끝나면 내가 띄운 프로세스를 정리한다. "
         "띄우지 못하면 `probe.ran`을 `false`로 하고 이유를 적는다.")
READ_ONLY = ("**서비스를 띄우지 않는다.** 이번 실행은 코드만 읽는다. `probe.ran`은 `false`, `probe.note`는 \"읽기만 함\"이다. "
             "스킬이 정한 대로 `보강 추천`과 `결함 의심`은 붙이지 않는다.")


def make_workspace(sut_file, src, commit: str, skill: Path, out: Path, tests=None, read_only=False) -> Path:
    """모델이 일할 폴더. 저장소의 사본, 스킬, 규격, 범위, 프롬프트(prompt.md)를 둔다."""
    out, skill = Path(out), Path(skill)
    if out.exists() and any(out.iterdir()):
        raise FactorPageError(f"작업 폴더가 비어 있지 않다: {out}")
    if not (skill / "SKILL.md").is_file():
        raise FactorPageError(f"스킬이 없다: {skill}/SKILL.md")
    (out / "src").mkdir(parents=True)
    (out / "out").mkdir()
    with tempfile.TemporaryFile() as archive:
        subprocess.run(["git", "-C", str(src), "archive", "--format=tar", commit], stdout=archive, check=True)
        archive.seek(0)
        with tarfile.open(fileobj=archive) as tar:
            tar.extractall(out / "src", filter="data")
    scope = scope_files(out / "src", sut_file, tests)
    shutil.copytree(skill, out / ".claude" / "skills" / SKILL_NAME)
    shutil.copy2(SCHEMA_PATH, out / SCHEMA_PATH.name)
    (out / "scope.txt").write_text("\n".join(scope) + "\n", encoding="utf-8")
    sut = _sut(sut_file)
    prompt = (PROMPTS_DIR / "factor-extract.md").read_text(encoding="utf-8")
    for key, value in {"sut": sut["name"], "commit": commit, "run_info": _run_info(sut),
                       "probe_rule": READ_ONLY if read_only else PROBE}.items():
        prompt = prompt.replace("{{" + key + "}}", value)
    (out / "prompt.md").write_text(prompt, encoding="utf-8")
    return out


# ---------- 검사 ----------

def _where(parts) -> str:
    return "$" + "".join(f"[{p}]" if isinstance(p, int) else f".{p}" for p in parts)


def _schema_problems(data) -> list[str]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    out = []
    for error in Draft202012Validator(schema).iter_errors(data):
        hint = error.schema.get("description", "") if isinstance(error.schema, dict) else ""
        out.append(f"{_where(error.absolute_path)}: {error.message[:200]}" + (f" ({hint})" if hint else ""))
    return out


def _repeated(names) -> list[str]:
    seen, twice = set(), []
    for name in names:
        if name in seen and name not in twice:
            twice.append(name)
        seen.add(name)
    return twice


def _endpoint_problems(e: dict, probed: bool) -> list[str]:
    at, out = f"엔드포인트 {e['id']}", []
    values = {f["id"]: {v["id"]: v for v in f["values"]} for f in e["factors"]}
    out += [f"{at}: 팩터 id '{n}'가 두 번 나온다." for n in _repeated(f["id"] for f in e["factors"])]
    out += [f"{at}: 테스트 이름 '{n}'가 두 번 나온다. 같은 메서드의 다음 요청이면 ' #2'를 붙인다." for n in _repeated(t["name"] for t in e["tests"])]
    used = {fid: set() for fid in values}
    for t in e["tests"]:
        unknown = False
        for fid, u in t["values"].items():
            if fid not in values:
                out.append(f"{at}, 테스트 {t['name']}: 팩터 '{fid}'가 factors에 없다.")
                unknown = True
            elif u["value"] not in values[fid]:
                out.append(f"{at}, 테스트 {t['name']}: 값 '{u['value']}'가 팩터 '{fid}'의 values에 없다.")
                unknown = True
            else:
                used[fid].add(u["value"])
        picked = [] if unknown else [values[fid][u["value"]] for fid, u in t["values"].items()]
        if picked and FAILED_STATUS.search(t["outcome"]) and not any(not v["continues"] or FAILED_STATUS.search(v.get("outcome", "")) for v in picked):
            out.append(f"{at}, 테스트 {t['name']}: 응답이 {t['outcome']}인데 요청을 끝낸 값(continues=false)이 없다. 빠뜨린 팩터를 더하거나 continues를 고친다.")
    for f in e["factors"]:
        here = f"{at}, 팩터 {f['id']}"
        out += [f"{here}: 값 id '{n}'가 두 번 나온다." for n in _repeated(v["id"] for v in f["values"])]
        for other, allowed in f.get("requires", {}).items():
            if other not in values or other == f["id"]:
                out.append(f"{here}: requires의 '{other}'는 가리킬 수 없는 팩터다.")
            else:
                out += [f"{here}: requires의 값 '{n}'가 팩터 '{other}'에 없다." for n in allowed if n not in values[other]]
        for v in f["values"]:
            missing, is_used = v.get("missing"), v["id"] in used[f["id"]]
            if missing and is_used:
                out.append(f"{here}, 값 {v['id']}: 테스트가 쓴 값인데 missing이 있다.")
            elif missing and f.get("unknownDomain"):
                out.append(f"{here}, 값 {v['id']}: unknownDomain 팩터에는 missing을 둘 수 없다.")
            elif not missing and not is_used and not f.get("unknownDomain"):
                out.append(f"{here}, 값 {v['id']}: 어떤 테스트도 쓰지 않는데 missing(why, expect)이 없다.")
            if missing and missing.get("actual") and not probed:
                out.append(f"{here}, 값 {v['id']}: probe.ran이 false인데 actual이 있다.")
            if missing and missing.get("verdict") in NEEDS_RUN and not missing.get("actual"):
                out.append(f"{here}, 값 {v['id']}: '{missing['verdict']}'는 요청을 보내 본 값에만 붙인다. actual을 적거나 판정을 바꾼다.")
    return out


def test_methods(text: str) -> list[str]:
    """Java·Kotlin 테스트 파일의 테스트 메서드 이름."""
    code = re.sub(r"/\*[\s\S]*?\*/|(?m:^\s*//.*$)", lambda m: "\n" * m.group().count("\n"), text)
    return TEST_METHOD.findall(code)


def method_name(test: str) -> str:
    return NAME_SUFFIX.sub("", test)


def _locations(data):
    for s in data["skipped"]:
        yield f"skipped {s['name']}", s["at"], method_name(s["name"])
    for e in data["endpoints"]:
        yield f"엔드포인트 {e['id']}", e["at"], None
        for f in e["factors"]:
            for v in f["values"]:
                yield f"{e['id']}.{f['id']}.{v['id']}", v["at"], None
        for t in e["tests"]:
            yield f"{e['id']}, 테스트 {t['name']}", t["at"], method_name(t["name"])
            for fid, u in t["values"].items():
                yield f"{e['id']}, 테스트 {t['name']}, 값 {fid}", u["at"], None


def split_at(at: str) -> tuple[str, int, int]:
    path, _, lines = at.rpartition(":")
    start, _, end = lines.partition("-")
    return path, int(start), int(end or start)


def _source_problems(data, src: Path, scope: list[str]) -> list[str]:
    """근거 줄이 실제로 있는지, 범위의 테스트를 빠뜨리지 않았는지 소스와 견준다."""
    out, lines, root = [], {}, Path(src).resolve()

    def read(path):
        if path not in lines:
            full = (root / path).resolve()
            ok = full.is_file() and full.is_relative_to(root) and ".." not in PurePosixPath(path).parts
            lines[path] = full.read_text(encoding="utf-8", errors="replace").splitlines() if ok else None
        return lines[path]

    for what, at, name in _locations(data):
        path, start, end = split_at(at)
        text = read(path)
        if text is None:
            out.append(f"{what}: 파일이 없다: {path}")
        elif not start <= end <= len(text):
            out.append(f"{what}: 줄이 파일 밖이다: {at} (파일은 {len(text)}줄)")
        elif name and not any(re.search(rf"\b{re.escape(name)}\b", row) for row in text[max(0, start - 1):end]):
            out.append(f"{what}: {at}에 메서드 이름 '{name}'이 없다.")
    seen = {(split_at(at)[0], name) for _, at, name in _locations(data) if name}
    for path in scope:
        out += [f"범위의 테스트를 빠뜨렸다: {path}의 {name}. endpoints나 skipped에 넣는다."
                for name in test_methods("\n".join(read(path) or [])) if (path, name) not in seen]
    return out


def check(data, src=None, scope=None) -> list[str]:
    """문제 목록. 비어 있으면 통과. src를 주면 근거 줄과 빠뜨린 테스트까지 본다."""
    problems = _schema_problems(data)
    if problems:
        return problems
    problems = [f"엔드포인트 id '{n}'가 두 번 나온다." for n in _repeated(e["id"] for e in data["endpoints"])]
    for e in data["endpoints"]:
        problems += _endpoint_problems(e, data["probe"]["ran"])
    if src:
        problems += _source_problems(data, src, scope or [])
    return problems


# ---------- 계산 ----------

def _walk(test: dict, factors: list[dict]) -> tuple[dict, str | None]:
    """테스트가 실제로 지나간 값과 요청이 끝난 팩터. 끝난 뒤의 팩터와 requires에 안 맞는 팩터는 뺀다."""
    seen = {}
    for f in factors:
        used = test["values"].get(f["id"])
        if used is None or any(test["values"].get(k, {}).get("value") not in allowed for k, allowed in f.get("requires", {}).items()):
            continue
        seen[f["id"]] = used["value"]
        if not next(v for v in f["values"] if v["id"] == used["value"])["continues"]:
            return seen, f["id"]
    return seen, None


def _baseline(f: dict, walked: list[dict]) -> str:
    """기준값: 요청이 계속되는 값 가운데 테스트가 가장 많이 쓴 것(같으면 앞에 적힌 것)."""
    counts = {v["id"]: sum(w.get(f["id"]) == v["id"] for w in walked) for v in f["values"]}
    going = [v["id"] for v in f["values"] if v["continues"]]
    pool = [i for i in going if counts[i]] or [i for i in counts if counts[i]] or going or list(counts)
    return max(pool, key=counts.get)


def _pairs(factors: list[dict], walked: list[dict]) -> list[dict]:
    """팩터 두 개씩의 값 조합. 칸: 0=함께 시험한 적 없음, 1=요청을 끝내는 값이라 세지 않음, 3=함께 있을 수 없음, 목록=함께 넣은 테스트."""
    out = []
    for a, b in itertools.combinations([f for f in factors if not f.get("unknownDomain")], 2):
        hits = {}
        for i, w in enumerate(walked):
            if a["id"] in w and b["id"] in w:
                hits.setdefault((w[a["id"]], w[b["id"]]), []).append(i)
        cells = []
        for x, y in itertools.product(a["values"], b["values"]):
            apart = x["id"] not in b.get("requires", {}).get(a["id"], [x["id"]]) or y["id"] not in a.get("requires", {}).get(b["id"], [y["id"]])
            cells.append(3 if apart else 1 if not (x["continues"] and y["continues"]) else hits.get((x["id"], y["id"]), 0))
        out.append({"a": a["id"], "b": b["id"], "c": cells})
    return out


def derive(data: dict, link=lambda at: None) -> list[dict]:
    """화면이 그릴 엔드포인트 목록. link는 `경로:줄`을 웹 주소로 바꾼다."""
    out = []
    for e in data["endpoints"]:
        factors = e["factors"]
        walks = [_walk(t, factors) for t in e["tests"]]
        walked = [w for w, _ in walks]
        base = {f["id"]: _baseline(f, walked) for f in factors}
        view = []
        for f in factors:
            dom = []
            for v in f["values"]:
                m = v.get("missing")
                d = {"id": v["id"], "label": v["label"], "cont": v["continues"], "at": v["at"], "url": link(v["at"]),
                     "exp": (m or {}).get("expect") or v.get("outcome", ""),
                     "t": [i for i, w in enumerate(walked) if w.get(f["id"]) == v["id"]]}
                if m:
                    d.update(c=m.get("verdict", ""), why=m["why"], req=m.get("request", ""), guess=m.get("predicted", ""), got=m.get("actual", ""))
                dom.append(d)
            view.append({"id": f["id"], "label": f["label"], "s": f["short"], "base": base[f["id"]], "dom": dom,
                         **({"unk": 1} if f.get("unknownDomain") else {}), **({"req": f["requires"]} if f.get("requires") else {})})
        tests = [{"n": t["name"], "doc": t.get("doc", ""), "at": t["at"], "url": link(t["at"]), "out": t["outcome"], "v": w, "stop": stop,
                  "m": [fid for fid, value in w.items() if value != base[fid]],
                  "u": {fid: [t["values"][fid]["at"], link(t["values"][fid]["at"]), t["values"][fid]["how"]] for fid in w}}
                 for t, (w, stop) in zip(e["tests"], walks)]
        out.append({"id": e["id"], "name": e["name"], "title": e["title"], "at": e["at"], "url": link(e["at"]), "factors": view, "tests": tests,
                    "methods": len({(split_at(t["at"])[0], method_name(t["name"])) for t in e["tests"]}),
                    "pairs": _pairs(factors, walked), "off": e.get("offPage", [])})
    return out


# ---------- 조립 ----------

def _linker(links: repo_links.RepoLinks | None, commit: str):
    def link(at):
        path, start, end = split_at(at)
        return links.file(commit, path, start, end) if links else None
    return link


def render(data: dict, *, system: str, commit: str, links: repo_links.RepoLinks | None, back: str | None = None) -> str:
    """파일 하나로 열리는 페이지. 바깥 자원을 부르지 않는다."""
    data = redact.redact_obj(data)
    head = {"system": system, "commit": commit[:7], "repo": links.url if links else None,
            "commitUrl": links.commit(commit) if links else None, "back": back, "probe": data["probe"]}
    html = pages.jinja_env().get_template("factor_page.html.j2").render(
        system=system, css=(STATIC_DIR / "factor-page.css").read_text(encoding="utf-8"),
        js="\n".join((STATIC_DIR / name).read_text(encoding="utf-8") for name in SCRIPTS),
        data_json=pages.json_for_script({"head": head, "endpoints": derive(data, _linker(links, commit))}))
    leaks = redact.find_leaks(html)
    if leaks:
        raise FactorPageError(f"페이지에 남으면 안 되는 값이 있다: {', '.join(leaks)}")
    return html


def _load(path) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except OSError as exc:
        raise FactorPageError(f"{path}: 읽을 수 없다({exc.strerror})") from exc
    except ValueError as exc:
        raise FactorPageError(f"{path}: JSON이 아니다: {exc}") from exc


def save(source: Path, to: Path, meta: dict) -> None:
    """검사를 통과한 결과를 저장소에 남긴다. 다음 실행은 모델을 부르지 않고 이것을 쓴다."""
    to.mkdir(parents=True, exist_ok=True)
    data = redact.redact_obj(_load(source / "factors.json"))
    (to / "factors.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for name in OPTIONAL_REPORTS:
        (to / name).unlink(missing_ok=True)
        if (source / name).exists():
            (to / name).write_text(redact.redact_text((source / name).read_text(encoding="utf-8")), encoding="utf-8")
    (to / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _arguments() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="td.factor_page")
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("workspace")
    for name in ("--sut-file", "--src", "--commit", "--skill", "--out"):
        p.add_argument(name, required=True)
    p.add_argument("--tests", action="append")
    p.add_argument("--read-only", action="store_true")
    p = commands.add_parser("check")
    p.add_argument("--data", required=True)
    p.add_argument("--src")
    p.add_argument("--scope")
    p = commands.add_parser("save")
    for name in ("--data", "--sut", "--commit", "--skill-commit", "--to"):
        p.add_argument(name, required=True)
    p = commands.add_parser("render")
    for name in ("--data", "--sut-file", "--commit", "--out"):
        p.add_argument(name, required=True)
    p.add_argument("--back")
    return parser


def _run(args) -> int:
    if args.command == "workspace":
        print(make_workspace(args.sut_file, args.src, args.commit, args.skill, args.out, args.tests, args.read_only))
        return 0
    if args.command == "save":
        save(Path(args.data), Path(args.to), {"sut": args.sut, "commit": args.commit, "skill": SKILL_NAME, "skillCommit": args.skill_commit,
                                              "savedOn": datetime.date.today().isoformat()})
        return 0
    data = _load(args.data)
    scope = Path(args.scope).read_text(encoding="utf-8").split("\n") if getattr(args, "scope", None) else []
    problems = check(data, getattr(args, "src", None), [line for line in scope if line])
    if problems:
        print("\n".join(f"- {p}" for p in problems))
        return 1
    if args.command == "render":
        sut = _sut(args.sut_file)
        links = repo_links.from_clone_url(sut.get("repo"))
        links = links if links and repo_links.is_public(links) else None
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render(data, system=sut["name"], commit=args.commit, links=links, back=args.back), encoding="utf-8")
        print(out)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _arguments().parse_args(argv)
    try:
        return _run(args)
    except (FactorPageError, subprocess.CalledProcessError, OSError) as exc:
        print(f"factor_page: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
