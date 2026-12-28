"""결과 파일에 나온 테스트 클래스와 소스 이름을 저장소의 파일 경로로 맞춘다(REQ-351).

결과 파일에는 `com.a.FooTest`나 `com/a/Foo.java`만 있고 저장소에서의 자리(`core/src/main/java/...`)는 없다. 그 커밋의 파일 목록과
견주어 **하나로 정해질 때만** 경로를 준다. 둘 이상이면 틀린 파일을 열지 않도록 비워 둔다.
"""
from __future__ import annotations

import re
from collections import defaultdict
from pathlib import PurePosixPath

SOURCE_SUFFIXES = frozenset(".java .kt .groovy .scala .py .js .jsx .mjs .cjs .ts .tsx .cs .fs .vb .go .rb .php .swift".split())


class Tree:
    """저장소 한 커밋의 소스 파일 목록."""

    def __init__(self, paths):
        self.by_name: dict[str, list[str]] = defaultdict(list)      # 파일 이름 → 경로들
        self.by_stem: dict[str, list[str]] = defaultdict(list)      # 확장자를 뺀 이름 → 경로들
        for path in sorted(set(paths)):
            pure = PurePosixPath(path)
            if pure.suffix in SOURCE_SUFFIXES:
                self.by_name[pure.name].append(path)
                self.by_stem[pure.name[:-len(pure.suffix)]].append(path)

    @staticmethod
    def _ends_with(paths: list[str], parts: list[str], *, stem: bool = False) -> list[str]:
        tail = "/" + "/".join(parts)
        return [path for path in paths
                if f"/{path[:-len(PurePosixPath(path).suffix)] if stem else path}".endswith(tail)]

    def source(self, name: str) -> str | None:
        """커버리지 리포트의 파일 이름. 앞에 붙은 모듈 이름은 저장소의 디렉터리와 다를 수 있어 하나씩 떼며 맞춘다."""
        parts = [part for part in str(name).replace("\\", "/").split("/") if part not in ("", ".")]
        for dropped in range(max(1, len(parts) - 1)):
            found = self._ends_with(self.by_name.get(parts[-1], []) if parts else [], parts[dropped:])
            if len(found) > 1:
                found = [path for path in found if dropped and set(parts[:dropped]) <= set(path.split("/"))]
                return found[0] if len(found) == 1 else None
            if found:
                return found[0]
        return None

    def test_class(self, name: str) -> str | None:
        """JUnit의 classname: `com.a.FooTest`, `com.a.FooTest$Inner`, `tests.test_foo.TestFoo`(pytest), `src/foo.test.ts`(경로)."""
        text = re.split(r"[$\s\[]", str(name).strip())[0]
        if "/" in text or PurePosixPath(text).suffix in SOURCE_SUFFIXES:
            return self.source(text)
        parts = text.split(".")
        if not all(parts):
            return None
        for kept in (parts, parts[:-1]):
            found = self._ends_with(self.by_stem.get(kept[-1], []), kept, stem=True) if kept else []
            if kept is not parts:       # 모듈 안의 클래스는 Python만 이렇게 적는다
                found = [path for path in found if path.endswith(".py")]
            if found:
                return found[0] if len(found) == 1 else None
        return None


def attach(detail: dict, tree: Tree) -> None:
    """상세의 테스트와 파일에 `path`를 단다. 맞는 파일이 하나로 정해지지 않으면 달지 않는다."""
    for items, key, find in ((detail["tests"], "suite", tree.test_class), (detail["files"], "file", tree.source)):
        known: dict[str, str | None] = {}
        for item in items:
            name = item[key]
            if name not in known:
                known[name] = find(name)
            if known[name]:
                item["path"] = known[name]
