#!/usr/bin/env python3
"""데이터를 검사하고 고정 템플릿에 넣어 팩터 역추출 지도를 만든다.

  python3 render.py data.json -o map.html     검사하고 페이지를 만든다
  python3 render.py data.json --check         데이터와, 템플릿이 그대로인지 검사만 한다
  python3 render.py data.json --check --json  문제를 JSON으로 낸다
  python3 render.py --accept-template         (사람만) 바꾼 템플릿을 승인한다

끝낼 때 값: 0 통과, 1 데이터 문제(데이터만 고친다), 2 템플릿이나 파일 문제.
"""
import argparse
import json
import sys
from pathlib import Path

import factormap


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("data", nargs="?", type=Path)
    parser.add_argument("-o", "--output", type=Path)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--accept-template", action="store_true")
    args = parser.parse_args(argv)
    if not args.accept_template and (not args.data or not (args.check or args.output)):
        parser.error("데이터 파일과, -o 또는 --check가 필요하다")
    return args


def report(problems, as_json):
    if as_json:
        print(json.dumps(problems, ensure_ascii=False, indent=2))
        return
    print(f"데이터 문제 {len(problems)}건. 데이터 파일만 고치고 다시 돌린다(템플릿과 규격은 그대로 둔다).", file=sys.stderr)
    for item in problems:
        print(f"[{item['code']}] {item['path']}\n  {item['message']}\n  고치기: {item['fix']}", file=sys.stderr)


def main(argv=None):
    args = parse_args(argv)
    if args.accept_template:
        factormap.TEMPLATE_LOCK_PATH.write_text(factormap.template_hash() + "\n", encoding="utf-8")
        print("템플릿을 승인했다. check/의 모양 기준도 함께 확인하고 커밋한다.")
        return 0
    try:
        factormap.load_template()  # --check도 고친 템플릿을 통과시키지 않는다
    except factormap.TemplateChanged as exc:
        print(exc, file=sys.stderr)
        return 2
    try:
        data = json.loads(args.data.read_text(encoding="utf-8"))
    except OSError as exc:
        print(f"파일을 읽지 못했다: {exc}", file=sys.stderr)
        return 2
    except json.JSONDecodeError as exc:
        problems = [factormap.problem("JSON 문법", f"{exc.lineno}행 {exc.colno}열", exc.msg, "JSON 문법을 고친다. 주석과 끝 쉼표는 쓸 수 없다.")]
        report(problems, args.json)
        return 1
    problems = factormap.validate(data)
    if problems or args.json:
        report(problems, args.json)
    if problems:
        return 1
    if args.check:
        if not args.json:
            print("통과")
        return 0
    args.output.write_text(factormap.render(data), encoding="utf-8")
    print(f"만들었다: {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
