"""합성 예시(samples/synthetic-library.json)를 만든다. 실제 서비스가 아니다.

order-api와 일부러 다른 모양: 엔드포인트 3개, 팩터 2~5개, 실행 결과·변형 없음, 소스 링크 없음,
이름으로만 추정한 값 있음.
"""
import json
import random
from pathlib import Path

RANDOM_SEED = 20261224
OUTPUT = Path(__file__).with_name("synthetic-library.json")

# 값: (id, 이름, 종류, 계속되는가, 근거 종류, 빠진 값이면 (우선순위, 이유, 예상))
ENDPOINTS = [
    ("reserve", "POST /reservations", "ReservationTest.java", 30, [
        ("login", "로그인", "인증", 0, {}, [
            ("member", "회원", "valid", True, "분기 조건", None),
            ("anonymous", "비로그인", "invalid", False, "분기 조건", None),
            ("suspended", "이용 정지 회원", "invalid", False, "분기 조건", ("high", "정지 회원을 막는 조건이 있는데 그 값을 쓴 테스트가 없다.", "403"))]),
        ("copies", "남은 권수", "DB 상태", 1, {}, [
            ("many", "여러 권", "valid", True, "DDL 타입", None),
            ("one", "1권 (마지막)", "boundary", True, "분기 조건", ("high", "마지막 한 권은 재고 비교의 경계다.", "예약되고 남은 권수가 0이 된다")),
            ("zero", "0권", "invalid", False, "분기 조건", None)]),
        ("days", "예약 일수", "본문", 2, {}, [
            ("week", "7일", "valid", True, "분기 조건", None),
            ("max", "14일 (최대)", "boundary", True, "분기 조건", None),
            ("over", "15일 (초과)", "boundary", False, "분기 조건", None),
            ("negative", "음수", "invalid", False, "입력 공통 목록", ("med", "날짜 계산 전에 음수를 막는 줄을 찾지 못했다.", "400"))]),
        ("memo", "메모", "본문", 3, {}, [
            ("none", "없음", "valid", True, "DTO 타입", None),
            ("text", "보통 글", "valid", True, "DTO 타입", None),
            ("emoji", "이모지", "boundary", True, "DDL 문자셋", ("low", "문자셋이 utf8mb4라 저장될 가능성이 크다.", "그대로 저장"))]),
        ("notify", "알림 서버 응답", "외부 연동", 4, {}, [
            ("ok", "성공", "valid", True, "외부 연동 응답 목록", None),
            ("timeout", "시간 초과", "invalid", True, "외부 연동 응답 목록", ("med", "알림이 늦을 때 예약을 되돌리는지 알 수 없다.", "예약은 남고 알림만 실패"))])]),
    ("search", "GET /books", "BookSearchTest.java", 14, [
        ("keyword", "검색어", "파라미터", 0, {}, [
            ("title", "책 제목", "valid", True, "SQL 조건", None),
            ("empty", "빈 문자열", "invalid", True, "입력 공통 목록", None),
            ("percent", "% 문자", "invalid", True, "SQL 조건 (LIKE)", ("high", "LIKE 조건에 이스케이프가 없어 전체가 조회될 수 있다.", "모든 책이 나온다"))]),
        ("sort", "정렬 기준", "파라미터", 1, {"keyword": ["title"]}, [
            ("recent", "최신순", "valid", True, "분기 조건", None),
            ("popular", "인기순", "valid", True, "분기 조건", None)])]),
    ("cancel", "DELETE /reservations/{id}", "ReservationCancelTest.java", 12, [
        ("owner", "예약 주인", "인증", 0, {}, [
            ("self", "본인", "valid", True, "분기 조건", None),
            ("other", "다른 회원", "invalid", False, "분기 조건", None)]),
        ("state", "예약 상태", "DB 상태", 1, {}, [
            ("waiting", "대기", "valid", True, "DDL 주석", None),
            ("lent", "대출 중", "invalid", False, "분기 조건", None),
            ("cancelled", "이미 취소", "invalid", False, "분기 조건", None)]),
        ("reason", "취소 사유", "본문", 2, None, [
            ("blank", "없음", "valid", True, "코드에서 읽기만 함", None),
            ("typed", "입력함", "valid", True, "코드에서 읽기만 함", None)])]),
]


def make_factor(spec, file_name):
    factor_id, label, group, stage, requires, values = spec
    factor = {"id": factor_id, "label": label, "group": group, "stage": stage}
    if requires is None:
        factor["unknownDomain"] = True
    elif requires:
        factor["requires"] = requires
    factor["domain"] = []
    for index, (value_id, name, kind, continues, origin, missing) in enumerate(values):
        value = {"id": value_id, "label": name, "kind": kind, "continues": continues,
                 "source": f"src/main/example/{file_name.replace('Test', '')}:{10 + stage * 10 + index}", "origin": origin}
        if missing:
            value["missing"] = dict(zip(("priority", "why", "expect"), missing))
        factor["domain"].append(value)
    return factor


def make_tests(endpoint_id, count, factors, rng):
    usable = {f["id"]: [v for v in f["domain"] if "missing" not in v] for f in factors}
    # 모든 값이 한 번은 쓰이게 하나씩 바꾼 뒤, 나머지는 요청이 계속되는 값으로 여러 팩터를 함께 바꾼다.
    plans = [{fid: v["id"]} for fid, values in usable.items() for v in values[1:]]
    while len(plans) < count:
        plans.append({fid: rng.choice([v for v in values if v["continues"]])["id"] for fid, values in usable.items()})
    tests = []
    for number, plan in enumerate(plans, 1):
        chosen = {fid: plan.get(fid, values[0]["id"]) for fid, values in usable.items()}
        ended = any(not v["continues"] for fid, values in usable.items() for v in values if v["id"] == chosen[fid])
        line = number * 20
        tests.append({
            "name": f"{endpoint_id}_case{number:02d}", "line": line, "outcome": "4xx" if ended else "200",
            "values": {fid: {"value": value, "line": line + offset, "how": rng.choice(["static", "static", "derived", "name"]),
                             "code": f'.with("{fid}", "{value}")'}
                       for offset, (fid, value) in enumerate(chosen.items(), 1)}})
    return tests


def main():
    rng = random.Random(RANDOM_SEED)
    endpoints = []
    for endpoint_id, title, file_name, count, factor_specs in ENDPOINTS:
        factors = [make_factor(spec, file_name) for spec in factor_specs]
        endpoints.append({"id": endpoint_id, "title": title, "file": "src/test/example/" + file_name,
                          "factors": factors, "tests": make_tests(endpoint_id, count, factors, rng)})
    data = {
        "schemaVersion": "1.0", "synthetic": True, "system": "도서 예약 (합성)", "generator": "예시 생성기",
        "repo": "example/library", "commit": "0000000", "commitDate": "2026-12-24", "generatedOn": "2026-12-24", "sourceUrl": None,
        "notes": {
            "read": ["실제로 읽은 저장소는 없다. 템플릿이 다른 모양의 데이터에서도 같은 화면을 내는지 보려고 지어냈다."],
            "extraction": ["추출하지 않았다. 고정 시드로 만든 값이다."],
            "domain": ["도서 예약 서비스에 있을 법한 값을 지어냈다."],
            "limits": ["이 화면의 숫자와 빠진 값에는 실제 의미가 없다."]},
        "endpoints": endpoints, "run": None}
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
