"""API 커버리지 시안의 data.js를 만든다.
사용: python3 -I build_data.py <spring-petclinic checkout> site/data.js
- 실제: spring-petclinic(b6f9393)의 /api/** 17개. 결과 갈래는 컨트롤러와 서비스 코드를 읽고 적었고, 테스트는 api/*IT.java 35개다.
  테스트 이름과 핸들러 줄은 이 스크립트가 원본에서 찾아 확인한다. 테스트를 실행해 잰 값이 아니다.
- 가상: 아래 SYN의 목록에 고정 난수로 갈래와 확인 여부를 붙인다.
"""
import json, random, re, sys, pathlib
SUT, OUT = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
J = SUT / "src/main/java/org/springframework/samples/petclinic"
IT = SUT / "src/test/java/org/springframework/samples/petclinic/api"
# 갈래: (종류, 상태, 설명, [확인한 테스트]).  종류 ok=성공, no=거절·오류
def tok(*t): return ("no", "401/403", "토큰이 없거나 틀림", list(t))
OW, PE, VE, RE, AU = "OwnerApiBlackBoxIT#", "PetApiBlackBoxIT#", "VetApiBlackBoxIT#", "ReservationApiBlackBoxIT#", "AuthApiBlackBoxIT#"
CO, TR = "ConcurrencyBlackBoxIT#", "TokenRejectionBlackBoxIT#"
RT = RE + "fullCrudRoundTrip"
REAL = [
 ("인증", "POST", "/api/auth/login", "로그인", "security/AuthController.java", "login(", [
  ("ok", "200", "맞는 계정이면 토큰 발급", [AU+"loginWithValidCredentialsReturnsToken"]),
  ("no", "400", "계정이나 비밀번호가 틀림", [AU+"loginWithInvalidCredentialsReturns400"])]),
 ("인증", "POST", "/api/auth/validate", "토큰 확인", "security/AuthController.java", "validateToken(", [
  ("ok", "200", "올바른 토큰", [AU+"validateValidTokenReturnsValidTrue"]),
  ("no", "200", "해석할 수 없는 토큰이면 valid: false", [AU+"validateInvalidTokenReturnsValidFalse"]),
  ("no", "200", "Bearer로 시작하지 않으면 valid: false", [])]),
 ("보호자", "GET", "/api/owners", "보호자 목록", "owner/OwnerRestController.java", "getAllOwners(", [
  ("ok", "200", "전체 목록", [OW+"listAllOwners"]),
  ("ok", "200", "성으로 검색", [OW+"filterOwnersByLastName"]),
  tok(OW+"listingOwnersRequiresAuthentication", TR+"tamperedSignatureTokenIsRejected", TR+"tokenSignedWithWrongSecretIsRejected", TR+"garbageTokenIsRejected", TR+"malformedTokenStructureIsRejected", TR+"tokenWithoutBearerSchemeIsRejected")]),
 ("보호자", "GET", "/api/owners/{ownerId}", "보호자 조회", "owner/OwnerRestController.java", "getOwner(", [
  ("ok", "200", "있는 보호자", [OW+"getOwnerById", CO+"concurrentPetCreatesForSameOwnerAreAllPersisted"]),
  ("no", "404", "없는 보호자", [OW+"getMissingOwnerReturns404"]), tok()]),
 ("보호자", "POST", "/api/owners", "보호자 등록", "owner/OwnerRestController.java", "createOwner(", [
  ("ok", "201", "새 보호자 등록", [OW+"createOwner", OW+"updateOwner", CO+"concurrentOwnerCreatesAllSucceedWithDistinctIds"]), tok()]),
 ("보호자", "PUT", "/api/owners/{ownerId}", "보호자 수정", "owner/OwnerRestController.java", "updateOwner(", [
  ("ok", "200", "있는 보호자 수정", [OW+"updateOwner"]),
  ("no", "404", "없는 보호자", [OW+"updateMissingOwnerReturns404"]), tok()]),
 ("반려동물", "GET", "/api/pets/types", "동물 종류 목록", "owner/PetRestController.java", "getPetTypes(", [
  ("ok", "200", "종류 목록", [PE+"getPetTypes"]), tok()]),
 ("반려동물", "GET", "/api/pets/{petId}", "반려동물 조회", "owner/PetRestController.java", "getPet(", [
  ("ok", "200", "있는 반려동물", [PE+"getPetById"]),
  ("no", "404", "없는 반려동물", [PE+"getMissingPetReturns404"]), tok(PE+"readingPetsRequiresAuthentication")]),
 ("반려동물", "POST", "/api/pets", "반려동물 등록", "owner/PetRestController.java", "createPet(", [
  ("ok", "201", "보호자에게 반려동물 등록", [PE+"createPet", CO+"concurrentPetCreatesForSameOwnerAreAllPersisted"]),
  ("no", "404", "없는 보호자", []), tok()]),
 ("반려동물", "PUT", "/api/pets/{petId}", "반려동물 수정", "owner/PetRestController.java", "updatePet(", [
  ("ok", "200", "있는 반려동물 수정", []), ("no", "404", "없는 반려동물", []), tok()]),
 ("수의사", "GET", "/api/vets", "수의사 목록", "vet/VetRestController.java", "getAllVets(", [
  ("ok", "200", "전체 목록", [VE+"listAllVets"]), ("ok", "200", "전공으로 검색", [VE+"filterVetsBySpecialty"]),
  tok(VE+"listingVetsRequiresAuthentication")]),
 ("수의사", "GET", "/api/vets/{vetId}", "수의사 조회", "vet/VetRestController.java", "getVet(", [
  ("ok", "200", "있는 수의사", [VE+"getVetById"]),
  ("no", "200", "없는 수의사면 빈 응답", [VE+"getMissingVetReturnsEmptyBody"]), tok()]),
 ("예약", "POST", "/api/reservations", "예약 만들기", "boarding/ReservationRestController.java", "create(", [
  ("ok", "201", "예약 생성", [RT, RE+"deleteWithoutConfirmReturns400"]),
  ("ok", "201", "WELCOME10 코드 적용", [RT]),
  ("ok", "201", "특정 코드에 50점 추가", []),
  ("no", "422", "숙박일이 1~30일 밖", [RE+"createWithInvalidNightsReturns422"]),
  ("no", "422", "방 번호가 100~499 밖", []), ("no", "422", "동물 수가 1~4 밖", []),
  ("no", "422", "이름 길이가 2~50자 밖", []), ("no", "422", "요금 등급 없음", []),
  ("no", "422", "VIP인데 포인트 500 미만", []), ("no", "422", "이메일 형식이 틀림", []),
  ("no", "422", "체크인 날짜가 오늘이거나 지남", []), ("no", "422", "보증금 부족", []),
  ("no", "409", "그 방의 확정 예약이 이미 2건", []), tok()]),
 ("예약", "GET", "/api/reservations/{id}", "예약 조회", "boarding/ReservationRestController.java", "get(", [
  ("ok", "200", "있는 예약", [RT]), ("no", "400", "번호가 0 이하", [RE+"getNonPositiveIdReturns400"]),
  ("no", "404", "없는 예약", [RT, RE+"getMissingReturns404"]),
  ("no", "404", "지난 예약을 빼고 볼 때", []), tok()]),
 ("예약", "GET", "/api/reservations", "예약 목록", "boarding/ReservationRestController.java", "list(", [
  ("ok", "200", "전체 목록", []), ("ok", "200", "최소 숙박일로 검색", []), ("ok", "200", "요금 등급으로 검색", []),
  ("ok", "200", "최근 7일만 보기", []), ("no", "400", "최소 숙박일이 음수", []),
  tok(RE+"listingRequiresAuthentication")]),
 ("예약", "PUT", "/api/reservations/{id}", "예약 수정", "boarding/ReservationRestController.java", "update(", [
  ("ok", "200", "상태 변경", [RT]), ("ok", "200", "숙박일 변경", []),
  ("no", "400", "번호가 0 이하", []), ("no", "400", "바꿀 내용이 없음", []), ("no", "404", "없는 예약", []),
  ("no", "422", "이미 시작된 숙박", []), ("no", "409", "허용되지 않는 상태 변경", []),
  ("no", "422", "숙박일이 1~30일 밖", []), ("no", "409", "그 방의 확정 예약이 이미 2건", []), tok()]),
 ("예약", "DELETE", "/api/reservations/{id}", "예약 삭제", "boarding/ReservationRestController.java", "delete(", [
  ("ok", "204", "예약 삭제", [RT, RE+"deleteWithoutConfirmReturns400"]),
  ("no", "400", "번호가 0 이하", []), ("no", "400", "confirm=true가 없음", [RE+"deleteWithoutConfirmReturns400"]),
  ("no", "404", "없는 예약", []), ("no", "409", "대기나 취소 상태가 아님", []),
  ("no", "409", "체크인까지 48시간 미만", []), tok()]),
]
SYN = {
 "회원": (.92, .72, """POST /auth/login 로그인;POST /auth/refresh 토큰 갱신;POST /auth/logout 로그아웃;POST /members 가입;GET /members/{id} 회원 조회;PUT /members/{id} 회원 수정;DELETE /members/{id} 탈퇴;GET /members/{id}/addresses 주소 목록;POST /members/{id}/addresses 주소 추가;DELETE /members/{id}/addresses/{no} 주소 삭제;PUT /members/{id}/password 비밀번호 변경;GET /members/{id}/grade 등급 조회"""),
 "상품": (.95, .8, """GET /products 상품 목록;GET /products/{id} 상품 조회;POST /products 상품 등록;PUT /products/{id} 상품 수정;DELETE /products/{id} 상품 삭제;GET /products/{id}/options 옵션 목록;POST /products/{id}/options 옵션 추가;PUT /products/{id}/price 가격 변경;GET /categories 분류 목록;POST /categories 분류 추가;PUT /categories/{id} 분류 수정;GET /brands 브랜드 목록;GET /products/ranking 인기 상품"""),
 "장바구니": (.9, .66, """GET /carts/{id} 장바구니 조회;POST /carts/{id}/items 담기;PUT /carts/{id}/items/{no} 수량 변경;DELETE /carts/{id}/items/{no} 빼기;DELETE /carts/{id} 비우기;POST /carts/{id}/estimate 금액 계산;POST /carts/merge 장바구니 합치기"""),
 "주문": (.86, .55, """POST /orders 주문하기;GET /orders 주문 목록;GET /orders/{id} 주문 조회;PUT /orders/{id}/address 배송지 변경;POST /orders/{id}/cancel 주문 취소;POST /orders/{id}/partial-cancel 부분 취소;GET /orders/{id}/history 주문 이력;POST /orders/{id}/confirm 구매 확정;POST /orders/{id}/exchange 교환 신청;POST /orders/{id}/return 반품 신청;PUT /orders/{id}/memo 메모 수정;GET /orders/stats 주문 통계;POST /orders/bulk 대량 주문"""),
 "결제": (.8, .46, """POST /payments 결제 요청;GET /payments/{id} 결제 조회;POST /payments/{id}/approve 결제 승인;POST /payments/{id}/cancel 결제 취소;POST /payments/{id}/refund 환불;POST /payments/{id}/partial-refund 부분 환불;GET /payments/methods 결제 수단 목록;POST /payments/methods 결제 수단 등록;DELETE /payments/methods/{id} 결제 수단 삭제;POST /payments/webhook 결제사 알림 받기;GET /receipts/{id} 영수증 조회;POST /payments/virtual-account 가상계좌 발급"""),
 "배송": (.7, .42, """POST /shipments 배송 접수;GET /shipments/{id} 배송 조회;PUT /shipments/{id}/status 배송 상태 변경;GET /shipments/{id}/tracking 위치 추적;POST /shipments/{id}/hold 배송 보류;POST /shipments/{id}/reroute 배송지 재지정;GET /carriers 택배사 목록;PUT /carriers/{id} 택배사 수정;GET /warehouses 창고 목록;GET /warehouses/{id}/stock 재고 조회;POST /warehouses/{id}/stock 재고 입고;PUT /warehouses/{id}/stock 재고 조정"""),
 "쿠폰·포인트": (.62, .4, """GET /coupons 쿠폰 목록;POST /coupons 쿠폰 발행;POST /coupons/{id}/issue 쿠폰 받기;POST /coupons/{id}/use 쿠폰 사용;DELETE /coupons/{id} 쿠폰 회수;GET /points/{id} 포인트 조회;POST /points/{id}/earn 포인트 적립;POST /points/{id}/use 포인트 사용;POST /points/{id}/expire 포인트 소멸;GET /events 행사 목록;POST /events 행사 등록;PUT /events/{id} 행사 수정"""),
 "고객 지원": (.52, .38, """GET /inquiries 문의 목록;POST /inquiries 문의 등록;GET /inquiries/{id} 문의 조회;PUT /inquiries/{id} 문의 수정;POST /inquiries/{id}/reply 답변 등록;DELETE /inquiries/{id} 문의 삭제;GET /reviews 후기 목록;POST /reviews 후기 등록;PUT /reviews/{id} 후기 수정;DELETE /reviews/{id} 후기 삭제;POST /reviews/{id}/report 후기 신고;GET /notices 공지 목록;GET /faqs 자주 묻는 질문"""),
 "정산": (.45, .3, """GET /settlements 정산 목록;GET /settlements/{id} 정산 조회;POST /settlements 정산 실행;POST /settlements/{id}/confirm 정산 확정;POST /settlements/{id}/reopen 정산 다시 열기;GET /sellers 판매자 목록;POST /sellers 판매자 등록;PUT /sellers/{id} 판매자 수정;GET /sellers/{id}/fees 수수료 조회;PUT /sellers/{id}/fees 수수료 변경;GET /tax-invoices 세금계산서 목록;POST /tax-invoices 세금계산서 발행"""),
}
UNK = {"정산": 6, "고객 지원": 3, "배송": 3}   # 측정 안 됨으로 둘 개수
def real():
    src = {p.stem: p.read_text() for p in IT.glob("*IT.java")}
    allt = [f"{c}#{m}" for c, s in sorted(src.items()) for m in re.findall(r"@Test\s+(?:@\w+\(.*?\)\s+)?void (\w+)\(", s)]
    names = {}
    for c, s in src.items():
        for d, m in re.findall(r'@DisplayName\("(.*?)"\)\s+void (\w+)\(', s): names[f"{c}#{m}"] = d
    assert len(allt) == 35, len(allt)
    apis, used = [], set()
    for d, m, p, s, f, h, os_ in REAL:
        lines = (J / f).read_text().splitlines()
        ln = next(i for i, l in enumerate(lines, 1) if re.search(r"public .*\b" + re.escape(h), l))
        o = []
        for k, c, l, ts in os_:
            for t in ts: assert t in allt, t
            used |= set(ts); o.append({"k": k, "c": c, "l": l, "t": [allt.index(t) for t in ts], "y": bool(ts)})
        apis.append({"d": d, "m": m, "p": p, "s": s, "f": f"{f.split('/')[-1]} {ln}번째 줄", "o": o})
    assert used == set(allt), set(allt) - used    # 테스트 35개가 모두 어딘가에 쓰임
    # 코드의 매핑 수와 목록이 맞는지
    n = sum(len(re.findall(r"@(?:Get|Post|Put|Delete|Patch)Mapping", (J / f).read_text())) for f in {r[4] for r in REAL}); assert n == len(apis) == 17, n
    return {"id": "real", "name": "spring-petclinic", "tests": [{"n": t, "d": names.get(t, "")} for t in allt], "apis": apis}
def syn():
    R = random.Random(20261224); apis = []
    for d, (pt, pc, txt) in SYN.items():
        rows = [r.split(" ", 2) for r in txt.split(";")]; unk = set(R.sample(range(len(rows)), UNK.get(d, 0)))
        for i, (m, p, s) in enumerate(rows):
            one, act = "{" in p, m == "POST" and p.count("/") > 1
            o = [("no", "401", "토큰이 없거나 틀림")]
            if m == "GET": o = [("ok", "200", "정상 조회")] + ([("no", "404", "없는 번호")] if one else [("ok", "200", "조건 검색"), ("no", "400", "잘못된 조건")]) + o
            elif m == "DELETE": o = [("ok", "204", "정상 삭제"), ("no", "404", "없는 번호"), ("no", "409", "지울 수 없는 상태")] + o
            else: o = [("ok", "200" if m == "PUT" or act else "201", "정상 처리"), ("no", "400", "필수 값 누락")] + ([("no", "404", "없는 번호")] if one else []) + o
            if m in ("POST", "PUT"):
                ex = [("no", "409", "허용되지 않는 상태"), ("no", "422", "허용 범위를 벗어난 값"), ("no", "409", "이미 처리됨"), ("no", "422", "한도 초과"), ("no", "422", "기간이 지남"), ("ok", "200", "할인 조건 적용"), ("no", "502", "외부 서비스 오류")]
                big = d in ("주문", "결제", "쿠폰·포인트", "정산"); o = o[:-1] + ex[:R.randint(2, 7) if big else R.randint(0, 3)] + o[-1:]
            hit = R.random() < pt; q = min(1, max(.12, R.gauss(pc, .22)))
            ys = [hit and R.random() < (min(1, q + .35) if k == "ok" else q) for k, _, _ in o]
            if hit and not any(ys): ys[0] = True
            if hit and R.random() < pc * .28: ys = [True] * len(o)
            u = i in unk
            apis.append({"d": d, "m": m, "p": "/api" + p, "s": s, "u": u, "o": [{"k": k, "c": c, "l": l, "y": None if u else y, "n": R.randint(1, 3) if y and not u else 0} for (k, c, l), y in zip(o, ys)]})
    return {"id": "syn", "name": "가상 쇼핑몰", "fake": True, "tests": [], "apis": apis}
D = [real(), syn()]
OUT.write_text("// build_data.py가 만든 파일. 직접 고치지 않는다.\nconst DATA=" + json.dumps(D, ensure_ascii=False, separators=(",", ":")) + ";\n")
for x in D:
    a = x["apis"]; ms = [q for q in a if not q.get("u")]; h = lambda q: sum(bool(o["y"]) for o in q["o"])
    print(x["name"], "api", len(a), "unk", len(a) - len(ms), "none", sum(h(q) == 0 for q in ms), "full", sum(h(q) == len(q["o"]) for q in ms), "out", sum(h(q) for q in ms), "/", sum(len(q["o"]) for q in ms))
    for d in dict.fromkeys(q["d"] for q in a):
        l = [q for q in ms if q["d"] == d]; print("  ", d, len(l), "none", sum(h(q) == 0 for q in l), round(100 * sum(map(h, l)) / max(1, sum(len(q["o"]) for q in l))))
