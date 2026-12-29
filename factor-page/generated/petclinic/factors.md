# petclinic: 테스트가 써 보지 않은 입력

- 대상: `petclinic`, 커밋 `b6f939355e8790202ddfc71e3f3507252745ed37`
- 실행: 읽기만 함. 서비스를 띄우지 않았고 요청을 보내지 않았다. 그래서 `보강 추천`과 `결함 의심`은 붙이지 않았다.

## 1. 요약

- 범위의 테스트 메서드 35개, 읽은 것 35개. 읽지 못했거나 뺀 테스트는 없다.
- 후보 15개: `규칙 확인 필요` 3, `에러 코드 노출 필요` 1, `확인 못 함` 11. `결함 의심`, `보강 추천`, `같은 경로`는 0.
- 먼저 볼 후보 셋(데이터가 망가질 수 있는 것): 5번, 6번, 7번
  - 반려동물이 있는 주인을 수정하면 반려동물이 떨어져 나간다
  - 이미 있는 id로 주인을 만들면 그 주인을 덮어쓴다
  - id를 넣어 반려동물을 만들면 201인데 저장되지 않는다
- `확인 못 함`은 모두 이번 실행이 코드만 읽어서 붙은 판정이다. 요청을 보내 예상대로 나오면 5~12번은 `결함 의심`, 13~15번은 `보강 추천`이 될 후보다.
- `규칙 확인 필요` 셋은 요청을 보내도 사람이 규칙을 정해야 한다.

## 2. 후보

### 1. 규칙 확인 필요: 가득 찬 방의 대기 예약을 확정할 수 있는지
- 요청: `PUT /api/reservations/{대기 예약}`, 본문 {"status": "CONFIRMED"}. 같은 방의 확정 예약이 정원만큼 있음
- 겨누는 코드: `ReservationService.java:138-141` (박 수가 바뀔 때만 정원 검사), `ReservationService.java:145-147` (확정은 검사 없이 저장)
- 기대: 규칙이 설계 문서에 없다. 확정할 때도 정원을 볼지 정해야 한다.
- 코드로 읽은 예상: 박 수를 바꿀 때만 정원을 보므로 정원을 넘겨 확정되고 200이 온다.
- 실제: 보내 보지 않음(코드로 판단)
- 빠진 이유: 빈 방의 예약만 확정했다. (`ReservationApiBlackBoxIT.java:75`)

### 2. 규칙 확인 필요: 박 수를 늘려 보증금이 모자라게 돼도 받을지
- 요청: `PUT /api/reservations/{보증금이 요금에 맞는 예약}`, 본문 {"nights": 30}
- 겨누는 코드: `ReservationService.java:73-75` (만들 때의 보증금 검사), `ReservationService.java:134-143` (고칠 때는 없음)
- 기대: 규칙이 설계 문서에 없다. 만들 때처럼 거절할지 정해야 한다.
- 코드로 읽은 예상: 고칠 때는 보증금을 다시 보지 않아 200이 온다.
- 실제: 보내 보지 않음(코드로 판단)
- 빠진 이유: 수정 테스트는 상태만 바꾼다. (`ReservationApiBlackBoxIT.java:75`, `ReservationApiBlackBoxIT.java:82`)

### 3. 규칙 확인 필요: 포인트가 음수인 예약을 받을지
- 요청: `POST /api/reservations`, loyaltyPoints만 음수로 바꾼 정상 본문
- 겨누는 코드: `ReservationService.java:64` (VIP일 때만 검사), `ReservationService.java:80` (그대로 씀)
- 기대: 규칙이 코드와 설계 문서에 없다. 거절할지 받을지 정해야 한다.
- 코드로 읽은 예상: VIP가 아니면 검사가 없어 음수로도 저장되고 201이 온다.
- 실제: 보내 보지 않음(코드로 판단)
- 빠진 이유: 도우미가 0으로 고정했다. (`ReservationApiBlackBoxIT.java:46`)

### 4. 에러 코드 노출 필요: 만료된 토큰이 다른 잘못된 토큰과 같은 응답으로 거절된다
- 요청: `GET /api/owners`, 헤더에 만료 시각이 지난 토큰
- 겨누는 코드: `JwtUtil.java:43` (파서가 만료를 거절), `JwtUtil.java:67` (만료를 한 번 더 확인), `JwtAuthenticationFilter.java:43-45` (예외를 로그로만 남김)
- 기대: 401 또는 403. 근거: 필터가 인증을 세우지 않는다.
- 코드로 읽은 예상: 서명 오류, 형식 오류와 응답이 같아 만료 검사가 없어져도 알 수 없다.
- 실제: 보내 보지 않음(코드로 판단)
- 빠진 이유: 밖에서 만들 수 없어 일부러 뺐다고 테스트 주석에 적혀 있다. (`TokenRejectionBlackBoxIT.java:30-32`)

### 5. 확인 못 함: 반려동물이 있는 주인을 수정하면 반려동물이 떨어져 나간다
- 요청: `PUT /api/owners/{반려동물이 있는 주인}`, 정상 본문. 이어서 GET으로 pets 확인
- 겨누는 코드: `OwnerRestController.java:70-71` (본문을 통째로 저장), `Owner.java:64-67` (owner_id로 이어진 목록)
- 기대: 200. 주인 정보만 바뀌고 반려동물은 그대로. 근거: 관례.
- 코드로 읽은 예상: 본문에 없는 목록이 빈 목록으로 저장돼 반려동물의 owner_id가 비워진다.
- 실제: 보내 보지 않음. 이유: 이번 실행은 코드만 읽는다.
- 빠진 이유: 반려동물이 없는 새 주인만 수정했다. (`OwnerApiBlackBoxIT.java:91-105`)

### 6. 확인 못 함: 이미 있는 id로 주인을 만들면 그 주인을 덮어쓴다
- 요청: `POST /api/owners`, 정상 본문에 이미 있는 주인의 id를 더함. 이어서 그 주인을 GET으로 확인
- 겨누는 코드: `OwnerRestController.java:58-59` (본문을 그대로 저장), `BaseEntity.java:47-49` (id가 있으면 새것으로 보지 않음)
- 기대: 새 id로 만들거나 4xx. 있던 주인은 그대로. 근거: 관례.
- 코드로 읽은 예상: 본문을 엔티티로 받아 그대로 저장하므로 있던 주인이 바뀌고 201이 온다.
- 실제: 보내 보지 않음. 이유: 이번 실행은 코드만 읽는다.
- 빠진 이유: 모든 테스트가 id 없이 만든다. (`OwnerApiBlackBoxIT.java:74`, `ConcurrencyBlackBoxIT.java:64`)

### 7. 확인 못 함: id를 넣어 반려동물을 만들면 201인데 저장되지 않는다
- 요청: `POST /api/pets?ownerId=1`, 정상 본문에 id를 더함. 이어서 GET /api/owners/1로 확인
- 겨누는 코드: `Owner.java:97-101` (새것일 때만 더함), `PetRestController.java:67-70` (결과를 보지 않고 201)
- 기대: 저장하거나 4xx. 근거: 201은 만들어졌다는 뜻이다.
- 코드로 읽은 예상: 새것일 때만 목록에 더하므로 아무것도 저장하지 않고 201이 온다.
- 실제: 보내 보지 않음. 이유: 이번 실행은 코드만 읽는다.
- 빠진 이유: 모든 테스트가 id 없이 만든다. (`PetApiBlackBoxIT.java:58`, `ConcurrencyBlackBoxIT.java:88`)

### 8. 확인 못 함: ownerId 없이 반려동물을 만들면 500이 난다
- 요청: `POST /api/pets`, 쿼리 없이 정상 본문
- 겨누는 코드: `PetRestController.java:60-61` (필수 표시 없이 받아 바로 조회)
- 기대: 400. 근거: 필수 값이 빠진 요청은 4xx로 거절하는 관례.
- 코드로 읽은 예상: 없으면 null이 그대로 조회에 들어가 500이 된다.
- 실제: 보내 보지 않음. 이유: 이번 실행은 코드만 읽는다.
- 빠진 이유: 모든 테스트가 ownerId를 넣는다. (`PetApiBlackBoxIT.java:63`, `ConcurrencyBlackBoxIT.java:87`)

### 9. 확인 못 함: 전화번호 형식이 틀린 주인을 만들면 500이 난다
- 요청: `POST /api/owners`, telephone만 "123-456-7890"으로 바꾼 정상 본문
- 겨누는 코드: `OwnerRestController.java:58-59` (@Valid 없이 저장), `Owner.java:61` (형식 규칙)
- 기대: 400. 근거: 엔티티에 형식 규칙이 있고 화면용 컨트롤러는 @Valid로 거절한다.
- 코드로 읽은 예상: @Valid가 없어 저장할 때 검증 예외가 나고 500이 된다.
- 실제: 보내 보지 않음. 이유: 이번 실행은 코드만 읽는다.
- 빠진 이유: 모든 테스트가 숫자 10자리만 쓴다. (`OwnerApiBlackBoxIT.java:75`, `ConcurrencyBlackBoxIT.java:65`)

### 10. 확인 못 함: 종류 없이 반려동물을 만들면 500이 난다
- 요청: `POST /api/pets?ownerId=1`, type을 뺀 정상 본문
- 겨누는 코드: `Pet.java:52-54` (검사 없음), `schema.sql:51` (type_id NOT NULL)
- 기대: 400. 근거: 화면용 PetValidator는 종류를 필수로 본다.
- 코드로 읽은 예상: 코드에 검사가 없고 컬럼이 NULL을 받지 않아 500이 된다.
- 실제: 보내 보지 않음. 이유: 이번 실행은 코드만 읽는다.
- 빠진 이유: 종류를 늘 채운다. (`PetApiBlackBoxIT.java:58-59`, `ConcurrencyBlackBoxIT.java:88`)

### 11. 확인 못 함: 긴 프로모션 코드로 예약하면 500이 난다
- 요청: `POST /api/reservations`, promoCode만 51자로 바꾼 정상 본문
- 겨누는 코드: `ReservationService.java:91` (검사 없이 넣음), `schema.sql:71` (50자 컬럼)
- 기대: 4xx. 근거: 같은 요청의 다른 항목은 저장 전에 거절한다.
- 코드로 읽은 예상: 코드에 길이 검사가 없고 컬럼 길이를 넘어 500이 된다.
- 실제: 보내 보지 않음. 이유: 이번 실행은 코드만 읽는다.
- 빠진 이유: 도우미가 짧은 코드로 고정했다. (`ReservationApiBlackBoxIT.java:42`)

### 12. 확인 못 함: 생일이 앞날인 반려동물이 저장된다
- 요청: `POST /api/pets?ownerId=1`, birthDate만 내일로 바꾼 정상 본문
- 겨누는 코드: `PetRestController.java:60-68` (날짜 검사 없음), `PetController.java:112-115` (화면에서는 거절)
- 기대: 4xx. 근거: 화면용 PetController가 앞날의 생일을 거절한다.
- 코드로 읽은 예상: API에는 그 검사가 없어 그대로 저장되고 201이 온다.
- 실제: 보내 보지 않음. 이유: 이번 실행은 코드만 읽는다.
- 빠진 이유: 지난 날짜만 썼다. (`PetApiBlackBoxIT.java:58`, `ConcurrencyBlackBoxIT.java:88`)

### 13. 확인 못 함: 로그인한 사용자의 예약 목록을 확인하는 테스트가 없다
- 요청: `GET /api/reservations`, 유효한 토큰. minNights, tier, recentOnly를 하나씩 더해 다시 보냄
- 겨누는 코드: `ReservationRestController.java:85-91` (목록), `ReservationService.java:113-118` (필터)
- 기대: 200과 예약 목록. 필터를 주면 맞는 예약만. 근거: 설계 문서와 코드.
- 코드로 읽은 예상: 기대와 같다. 필터 조건이 깨지면 목록이 달라져 테스트로 지킬 수 있다.
- 실제: 보내 보지 않음. 이유: 이번 실행은 코드만 읽는다.
- 빠진 이유: 토큰 없는 요청만 있다. (`ReservationApiBlackBoxIT.java:97`)

### 14. 확인 못 함: 확정 예약이 가득 찬 방에 예약하면 409
- 요청: `POST /api/reservations`, 같은 방의 예약을 정원만큼 확정한 뒤 그 방으로 정상 본문
- 겨누는 코드: `ReservationService.java:76-78` (정원 검사)
- 기대: 409. 근거: 설계 문서와 코드의 정원 검사.
- 코드로 읽은 예상: 기대와 같다. 검사가 없어지면 201로 바뀌어 테스트로 지킬 수 있다.
- 실제: 보내 보지 않음. 이유: 이번 실행은 코드만 읽는다.
- 빠진 이유: 빈 방에만 예약했다. (`ReservationApiBlackBoxIT.java:56`)

### 15. 확인 못 함: 확정된 예약을 지우면 409
- 요청: `DELETE /api/reservations/{확정한 예약}?confirm=true`
- 겨누는 코드: `ReservationService.java:155-157` (상태 검사)
- 기대: 409. 근거: 설계 문서와 코드의 상태 검사.
- 코드로 읽은 예상: 기대와 같다. 검사가 없어지면 204로 바뀌어 테스트로 지킬 수 있다.
- 실제: 보내 보지 않음. 이유: 이번 실행은 코드만 읽는다.
- 빠진 이유: 취소나 대기 상태만 지웠다. (`ReservationApiBlackBoxIT.java:89`, `ReservationApiBlackBoxIT.java:123`)

### 후보로 올리지 않은 것

빠진 값 181개 가운데 후보 15개를 뺀 166개는 3절의 표에 있다. 종류는 아래와 같다.

- 인증 헤더의 다른 값 29개. 대부분 다른 엔드포인트의 테스트가 같은 필터를 지킨다. 서명은 맞고 사용자가 없는 토큰, 소문자 `bearer`는 기대와 다를 수 있다(`JwtAuthenticationFilter.java:49`, `JwtAuthenticationFilter.java:38`).
- 같은 원인이 되풀이되는 것: 주인과 반려동물의 빈 필수 항목(9번과 같은 원인), 컬럼보다 긴 글자(11번과 같은 원인, 이메일 포함), 없는 종류 id(10번과 비슷한 원인).
- 예약 생성의 경계값과 거절값: 박 수, 방 번호, 동물 수, 이름 길이, 이메일, 입실일, 보증금, VIP의 포인트 조건.
- 예약 수정의 나머지: 허용되지 않는 상태 변경, 박 수의 범위, 이미 시작한 예약, 가득 찬 방에서 박 수 변경.
- 예약 삭제의 48시간 조건, 예약 조회의 `includeStale`, 예약 목록의 필터 값.
- 없는 id와 0 또는 음수 id, 필터의 빈 글자, 일부, 대소문자.
- 프레임워크가 막는 형식(글자, 모르는 등급, 날짜가 아닌 글자).
- 코드만으로 결과를 정하지 못한 것: 예약 본문에서 숫자를 뺀 요청, 소수 박 수. 프레임워크의 기본 설정에 달렸다.

깨진 JSON과 빈 본문은 모든 쓰기 엔드포인트에 공통이고 프레임워크가 다뤄 팩터로 넣지 않았다. 주인 본문의 `pets` 목록도 받는지가 프레임워크 설정에 달려 넣지 않았다.

범위의 테스트가 부르지 않는 엔드포인트: `PUT /api/pets/{petId}` (`PetRestController.java:75`).

`concurrentPetCreatesForSameOwnerAreAllPersisted`는 갱신이 사라지는 문제를 드러내려고 쓴 테스트다. 주인을 읽고 목록에 더해 통째로 저장하는 코드라(`PetRestController.java:61-68`) 실패할 수 있다. 통과하는지는 확인하지 않았다.

## 3. 팩터 표

- 값의 근거는 `파일:줄`과 확실성(정적, 해석, 추정)이다. 도우미가 채운 값은 도우미의 줄이다.
- 조합은 요청이 다음으로 넘어가는 값끼리 두 개씩 짝지어 센다. 앞에서 끝난 테스트가 닿지 못한 팩터는 덮은 것으로 세지 않는다. 함께 있을 수 없는 조합은 뺀다.
- 표의 파일 이름은 절 끝의 목록에서 전체 경로를 볼 수 있다.

### POST /api/auth/login (로그인)

`AuthController.java:44`

| 팩터 | 쓴 값과 근거 | 가능한 값과 출처 | 빠진 값 |
|---|---|---|---|
| 본문 username | **admin** (`AuthApiBlackBoxIT.java:23` 해석, `AuthApiBlackBoxIT.java:38` 해석) | admin `CustomUserDetailsService.java:24`<br>user (다른 계정) `CustomUserDetailsService.java:28`<br>없는 사용자 `CustomUserDetailsService.java:33`<br>없음 `AuthController.java:47` | user (다른 계정): 200과 토큰. 근거: 서비스 코드에 있는 계정이다.<br>없는 사용자: 400. 근거: 모든 예외를 같은 400으로 바꾼다. 틀린 비밀번호와 응답이 같다.<br>없음: 400. 근거: 모든 예외를 같은 400으로 바꾼다. |
| 본문 password | **맞는 비밀번호** (`AuthApiBlackBoxIT.java:23` 해석)<br>**틀린 비밀번호** (`AuthApiBlackBoxIT.java:38` 정적) | 맞는 비밀번호 `CustomUserDetailsService.java:25`<br>틀린 비밀번호 `AuthController.java:60-63`<br>없음 `AuthController.java:47` | 없음: 400. 근거: 모든 예외를 같은 400으로 바꾼다. |

테스트:

- `loginWithValidCredentialsReturnsToken` (`AuthApiBlackBoxIT.java:21`): 200과 토큰
- `loginWithInvalidCredentialsReturns400` (`AuthApiBlackBoxIT.java:36`): 400

덮은 조합: 2개 가운데 1개, 빠진 조합 1개

### POST /api/auth/validate (토큰 확인)

`AuthController.java:71`

| 팩터 | 쓴 값과 근거 | 가능한 값과 출처 | 빠진 값 |
|---|---|---|---|
| Authorization 헤더 | **유효한 토큰** (`AuthApiBlackBoxIT.java:49` 해석)<br>**토큰이 아닌 글자** (`AuthApiBlackBoxIT.java:61` 정적) | 유효한 토큰 `AuthController.java:78`<br>토큰이 아닌 글자 `AuthController.java:90-93`<br>서명을 바꾼 토큰 `JwtUtil.java:43`<br>만료된 토큰 `JwtUtil.java:43`<br>Bearer 없이 토큰만 `AuthController.java:74`<br>없음 `AuthController.java:72` | 서명을 바꾼 토큰: 200과 valid: false. 근거: 서명을 확인하다 예외가 나고 같은 응답으로 바뀐다.<br>만료된 토큰: 200과 valid: false. 근거: 만료도 같은 예외 처리로 간다.<br>Bearer 없이 토큰만: 200과 valid: false. 근거: Bearer로 시작하지 않으면 false를 돌려준다.<br>없음: 400. 근거: 필수 헤더로 선언돼 있다. |

테스트:

- `validateValidTokenReturnsValidTrue` (`AuthApiBlackBoxIT.java:48`): 200, valid: true
- `validateInvalidTokenReturnsValidFalse` (`AuthApiBlackBoxIT.java:60`): 200, valid: false

덮은 조합: 해당 없음

### GET /api/owners (주인 목록)

`OwnerRestController.java:39`

| 팩터 | 쓴 값과 근거 | 가능한 값과 출처 | 빠진 값 |
|---|---|---|---|
| Authorization 헤더 | **유효한 토큰** (`ApiBlackBoxTestSupport.java:127` 해석)<br>**없음** (`OwnerApiBlackBoxIT.java:26` 정적)<br>**서명을 바꾼 토큰** (`TokenRejectionBlackBoxIT.java:52-53` 해석)<br>**다른 키로 서명한 토큰** (`TokenRejectionBlackBoxIT.java:66` 해석)<br>**토큰이 아닌 글자** (`TokenRejectionBlackBoxIT.java:75` 정적)<br>**조각이 모자란 토큰** (`TokenRejectionBlackBoxIT.java:81` 정적)<br>**Bearer 없이 토큰만** (`TokenRejectionBlackBoxIT.java:87` 해석) | 유효한 토큰 `JwtAuthenticationFilter.java:51`<br>없음 `SecurityConfig.java:48-49`<br>서명을 바꾼 토큰 `JwtUtil.java:43`<br>다른 키로 서명한 토큰 `JwtUtil.java:43`<br>토큰이 아닌 글자 `JwtAuthenticationFilter.java:41-44`<br>조각이 모자란 토큰 `JwtAuthenticationFilter.java:41-44`<br>Bearer 없이 토큰만 `JwtAuthenticationFilter.java:38`<br>만료된 토큰 `JwtUtil.java:67`<br>서명은 맞고 사용자가 없는 토큰 `JwtAuthenticationFilter.java:49`<br>소문자 bearer `JwtAuthenticationFilter.java:38` | 만료된 토큰 [에러 코드 노출 필요]: 401 또는 403. 근거: 필터가 인증을 세우지 않는다. 코드로 읽은 예상: 서명 오류, 형식 오류와 응답이 같아 만료 검사가 없어져도 알 수 없다.<br>서명은 맞고 사용자가 없는 토큰: 401 또는 403. 근거: 관례. 코드로는 사용자 조회의 예외가 필터 밖으로 나간다.<br>소문자 bearer: 통과. 근거: 인증 방식 이름은 대소문자를 가리지 않는 표준. 코드로는 거절된다. |
| 쿼리 lastName | **없음** (`OwnerApiBlackBoxIT.java:26` 정적, `OwnerApiBlackBoxIT.java:33` 정적, `TokenRejectionBlackBoxIT.java:43` 해석)<br>**있는 성 전체** (`OwnerApiBlackBoxIT.java:43` 정적) | 없음 `OwnerRestController.java:41`<br>있는 성 전체 `OwnerRestController.java:43`<br>성의 앞부분 `OwnerRestController.java:43`<br>대소문자가 다른 성 `OwnerRestController.java:43`<br>맞는 주인이 없는 성 `OwnerRestController.java:43`<br>빈 글자 `OwnerRestController.java:41` | 성의 앞부분: 200과 그 글자로 시작하는 주인. 근거: startsWith로 비교한다.<br>대소문자가 다른 성: 200과 같은 결과. 근거: 양쪽을 소문자로 바꿔 비교한다.<br>맞는 주인이 없는 성: 200과 빈 목록. 근거: 걸러 낸 목록을 그대로 돌려준다.<br>빈 글자: 200과 전체 목록. 근거: 빈 글자는 필터로 보지 않는다. |

테스트:

- `listingOwnersRequiresAuthentication` (`OwnerApiBlackBoxIT.java:25`): 401 또는 403
- `listAllOwners` (`OwnerApiBlackBoxIT.java:31`): 200
- `filterOwnersByLastName` (`OwnerApiBlackBoxIT.java:42`): 200
- `tamperedSignatureTokenIsRejected` (`TokenRejectionBlackBoxIT.java:48`): 401 또는 403
- `tokenSignedWithWrongSecretIsRejected` (`TokenRejectionBlackBoxIT.java:60`): 401 또는 403
- `garbageTokenIsRejected` (`TokenRejectionBlackBoxIT.java:74`): 401 또는 403
- `malformedTokenStructureIsRejected` (`TokenRejectionBlackBoxIT.java:80`): 401 또는 403
- `tokenWithoutBearerSchemeIsRejected` (`TokenRejectionBlackBoxIT.java:86`): 401 또는 403

덮은 조합: 6개 가운데 2개, 빠진 조합 4개

### GET /api/owners/{ownerId} (주인 조회)

`OwnerRestController.java:51`

| 팩터 | 쓴 값과 근거 | 가능한 값과 출처 | 빠진 값 |
|---|---|---|---|
| Authorization 헤더 | **유효한 토큰** (`ApiBlackBoxTestSupport.java:127` 해석) | 유효한 토큰 `JwtAuthenticationFilter.java:51`<br>없음 `SecurityConfig.java:48-49`<br>잘못된 토큰 `JwtAuthenticationFilter.java:41-44` | 없음: 401 또는 403. 근거: SecurityConfig가 /api/**에 인증을 요구한다.<br>잘못된 토큰: 401 또는 403. 근거: 필터가 인증을 세우지 않는다. |
| 경로 ownerId | **양의 정수** (`OwnerApiBlackBoxIT.java:56` 정적, `OwnerApiBlackBoxIT.java:68` 정적, `ConcurrencyBlackBoxIT.java:81` 해석) | 양의 정수 `OwnerRestController.java:51`<br>0 또는 음수 `OwnerRestController.java:52`<br>글자 `OwnerRestController.java:51` | 0 또는 음수: 404. 근거: 검사 없이 조회하고 그런 행이 없다.<br>글자: 400. 근거: 경로 변수가 Integer 타입이다. |
| 그 id의 주인 (경로 ownerId: 양의 정수일 때) | **있음** (`data.sql:25` 해석, `data.sql:30` 해석)<br>**없음** (`OwnerApiBlackBoxIT.java:68` 해석) | 있음 `OwnerRestController.java:52`<br>없음 `OwnerRestController.java:53` | 없음 |
| 주인의 반려동물 (그 id의 주인: 있음일 때) | **있음** (`data.sql:36` 해석, `data.sql:42` 해석) | 있음 `Owner.java:67`<br>없음 `Owner.java:67` | 없음: 200과 빈 목록. 근거: 빈 목록으로 초기화돼 있다. |

테스트:

- `getOwnerById` (`OwnerApiBlackBoxIT.java:54`): 200
- `getMissingOwnerReturns404` (`OwnerApiBlackBoxIT.java:67`): 404
- `concurrentPetCreatesForSameOwnerAreAllPersisted` (`ConcurrencyBlackBoxIT.java:80`): 200, 반려동물 수가 늘어남

덮은 조합: 9개 가운데 6개, 빠진 조합 3개

### POST /api/owners (주인 생성)

`OwnerRestController.java:58`

| 팩터 | 쓴 값과 근거 | 가능한 값과 출처 | 빠진 값 |
|---|---|---|---|
| Authorization 헤더 | **유효한 토큰** (`ApiBlackBoxTestSupport.java:127` 해석) | 유효한 토큰 `JwtAuthenticationFilter.java:51`<br>없음 `SecurityConfig.java:48-49`<br>잘못된 토큰 `JwtAuthenticationFilter.java:41-44` | 없음: 401 또는 403. 근거: SecurityConfig가 /api/**에 인증을 요구한다.<br>잘못된 토큰: 401 또는 403. 근거: 필터가 인증을 세우지 않는다. |
| 본문 id | **없음** (`OwnerApiBlackBoxIT.java:74-75` 정적, `ConcurrencyBlackBoxIT.java:64-65` 정적) | 없음 `OwnerRestController.java:59`<br>이미 있는 id `OwnerRestController.java:59`<br>없는 id `OwnerRestController.java:59` | 이미 있는 id [확인 못 함]: 새 id로 만들거나 4xx. 있던 주인은 그대로. 근거: 관례. 코드로 읽은 예상: 본문을 엔티티로 받아 그대로 저장하므로 있던 주인이 바뀌고 201이 온다.<br>없는 id: 새 id로 만들거나 4xx. 근거: 관례. 코드로는 없는 행을 고치려다 오류가 날 수 있다. |
| 본문 firstName | **채워짐** (`OwnerApiBlackBoxIT.java:74-75` 정적, `ConcurrencyBlackBoxIT.java:64-65` 정적) | 채워짐 `Person.java:32`<br>없음 또는 빈 글자 `Person.java:32`<br>31자 (한도 초과) `schema.sql:39` | 없음 또는 빈 글자: 400. 근거: 엔티티에 @NotBlank가 있다. 컨트롤러에 @Valid가 없어 저장할 때 걸린다.<br>31자 (한도 초과): 400. 근거: 관례. 코드에 길이 검사가 없고 컬럼 길이를 넘는다. |
| 본문 lastName | **채워짐** (`OwnerApiBlackBoxIT.java:74-75` 정적, `ConcurrencyBlackBoxIT.java:64-65` 정적) | 채워짐 `Person.java:36`<br>없음 또는 빈 글자 `Person.java:36`<br>31자 (한도 초과) `schema.sql:40` | 없음 또는 빈 글자: 400. 근거: 엔티티에 @NotBlank가 있다. 컨트롤러에 @Valid가 없어 저장할 때 걸린다.<br>31자 (한도 초과): 400. 근거: 관례. 코드에 길이 검사가 없고 컬럼 길이를 넘는다. |
| 본문 address | **채워짐** (`OwnerApiBlackBoxIT.java:74-75` 정적, `ConcurrencyBlackBoxIT.java:64-65` 정적) | 채워짐 `Owner.java:53`<br>없음 또는 빈 글자 `Owner.java:53`<br>256자 (한도 초과) `schema.sql:41` | 없음 또는 빈 글자: 400. 근거: 엔티티에 @NotBlank가 있다. 컨트롤러에 @Valid가 없어 저장할 때 걸린다.<br>256자 (한도 초과): 400. 근거: 관례. 코드에 길이 검사가 없고 컬럼 길이를 넘는다. |
| 본문 city | **채워짐** (`OwnerApiBlackBoxIT.java:74-75` 정적, `ConcurrencyBlackBoxIT.java:64-65` 정적) | 채워짐 `Owner.java:57`<br>없음 또는 빈 글자 `Owner.java:57`<br>81자 (한도 초과) `schema.sql:42` | 없음 또는 빈 글자: 400. 근거: 엔티티에 @NotBlank가 있다. 컨트롤러에 @Valid가 없어 저장할 때 걸린다.<br>81자 (한도 초과): 400. 근거: 관례. 코드에 길이 검사가 없고 컬럼 길이를 넘는다. |
| 본문 telephone | **숫자 10자리** (`OwnerApiBlackBoxIT.java:74-75` 정적, `ConcurrencyBlackBoxIT.java:64-65` 정적) | 숫자 10자리 `Owner.java:61`<br>숫자 10자리가 아님 `Owner.java:61`<br>없음 또는 빈 글자 `Owner.java:62` | 숫자 10자리가 아님 [확인 못 함]: 400. 근거: 엔티티에 형식 규칙이 있고 화면용 컨트롤러는 @Valid로 거절한다. 코드로 읽은 예상: @Valid가 없어 저장할 때 검증 예외가 나고 500이 된다.<br>없음 또는 빈 글자: 400. 근거: 엔티티에 @NotBlank가 있다. @Valid가 없어 저장할 때 걸린다. |
| 보내는 방식 | **한 번씩** (`OwnerApiBlackBoxIT.java:77` 정적)<br>**동시에 여러 번** (`ConcurrencyBlackBoxIT.java:60` 해석) | 한 번씩 `OwnerRestController.java:59`<br>동시에 여러 번 `OwnerRestController.java:59` | 없음 |

테스트:

- `createOwner` (`OwnerApiBlackBoxIT.java:73`): 201
- `concurrentOwnerCreatesAllSucceedWithDistinctIds` (`ConcurrencyBlackBoxIT.java:59`): 201, 서로 다른 id

덮은 조합: 43개 가운데 35개, 빠진 조합 8개

### PUT /api/owners/{ownerId} (주인 수정)

`OwnerRestController.java:65`

| 팩터 | 쓴 값과 근거 | 가능한 값과 출처 | 빠진 값 |
|---|---|---|---|
| Authorization 헤더 | **유효한 토큰** (`ApiBlackBoxTestSupport.java:127` 해석) | 유효한 토큰 `JwtAuthenticationFilter.java:51`<br>없음 `SecurityConfig.java:48-49`<br>잘못된 토큰 `JwtAuthenticationFilter.java:41-44` | 없음: 401 또는 403. 근거: SecurityConfig가 /api/**에 인증을 요구한다.<br>잘못된 토큰: 401 또는 403. 근거: 필터가 인증을 세우지 않는다. |
| 경로 ownerId | **양의 정수** (`OwnerApiBlackBoxIT.java:105` 해석, `OwnerApiBlackBoxIT.java:120` 정적) | 양의 정수 `OwnerRestController.java:65`<br>0 또는 음수 `OwnerRestController.java:67`<br>글자 `OwnerRestController.java:65` | 0 또는 음수: 404. 근거: 검사 없이 조회하고 그런 행이 없다.<br>글자: 400. 근거: 경로 변수가 Integer 타입이다. |
| 그 id의 주인 (경로 ownerId: 양의 정수일 때) | **있음** (`OwnerApiBlackBoxIT.java:99` 해석)<br>**없음** (`OwnerApiBlackBoxIT.java:120` 해석) | 있음 `OwnerRestController.java:67`<br>없음 `OwnerRestController.java:67` | 없음 |
| 본문 id | **없음** (`OwnerApiBlackBoxIT.java:102-103` 정적, `OwnerApiBlackBoxIT.java:117-118` 정적) | 없음 `OwnerRestController.java:70`<br>경로와 다른 id `OwnerRestController.java:70` | 경로와 다른 id: 200이고 경로의 주인만 바뀐다. 근거: 본문의 id를 경로의 id로 덮어쓴다. |
| 본문 firstName | **채워짐** (`OwnerApiBlackBoxIT.java:102-103` 정적, `OwnerApiBlackBoxIT.java:117-118` 정적) | 채워짐 `Person.java:32`<br>없음 또는 빈 글자 `Person.java:32`<br>31자 (한도 초과) `schema.sql:39` | 없음 또는 빈 글자: 400. 근거: 엔티티에 @NotBlank가 있다. 컨트롤러에 @Valid가 없어 저장할 때 걸린다.<br>31자 (한도 초과): 400. 근거: 관례. 코드에 길이 검사가 없고 컬럼 길이를 넘는다. |
| 본문 lastName | **채워짐** (`OwnerApiBlackBoxIT.java:102-103` 정적, `OwnerApiBlackBoxIT.java:117-118` 정적) | 채워짐 `Person.java:36`<br>없음 또는 빈 글자 `Person.java:36`<br>31자 (한도 초과) `schema.sql:40` | 없음 또는 빈 글자: 400. 근거: 엔티티에 @NotBlank가 있다. 컨트롤러에 @Valid가 없어 저장할 때 걸린다.<br>31자 (한도 초과): 400. 근거: 관례. 코드에 길이 검사가 없고 컬럼 길이를 넘는다. |
| 본문 address | **채워짐** (`OwnerApiBlackBoxIT.java:102-103` 정적, `OwnerApiBlackBoxIT.java:117-118` 정적) | 채워짐 `Owner.java:53`<br>없음 또는 빈 글자 `Owner.java:53`<br>256자 (한도 초과) `schema.sql:41` | 없음 또는 빈 글자: 400. 근거: 엔티티에 @NotBlank가 있다. 컨트롤러에 @Valid가 없어 저장할 때 걸린다.<br>256자 (한도 초과): 400. 근거: 관례. 코드에 길이 검사가 없고 컬럼 길이를 넘는다. |
| 본문 city | **채워짐** (`OwnerApiBlackBoxIT.java:102-103` 정적, `OwnerApiBlackBoxIT.java:117-118` 정적) | 채워짐 `Owner.java:57`<br>없음 또는 빈 글자 `Owner.java:57`<br>81자 (한도 초과) `schema.sql:42` | 없음 또는 빈 글자: 400. 근거: 엔티티에 @NotBlank가 있다. 컨트롤러에 @Valid가 없어 저장할 때 걸린다.<br>81자 (한도 초과): 400. 근거: 관례. 코드에 길이 검사가 없고 컬럼 길이를 넘는다. |
| 본문 telephone | **숫자 10자리** (`OwnerApiBlackBoxIT.java:102-103` 정적, `OwnerApiBlackBoxIT.java:117-118` 정적) | 숫자 10자리 `Owner.java:61`<br>숫자 10자리가 아님 `Owner.java:61`<br>없음 또는 빈 글자 `Owner.java:62` | 숫자 10자리가 아님: 400. 근거: 엔티티의 형식 규칙. @Valid가 없어 저장할 때 걸린다.<br>없음 또는 빈 글자: 400. 근거: 엔티티에 @NotBlank가 있다. @Valid가 없어 저장할 때 걸린다. |
| 고칠 주인의 반려동물 (그 id의 주인: 있음일 때) | **없음** (`OwnerApiBlackBoxIT.java:92-93` 해석) | 없음 `OwnerRestController.java:71`<br>있음 `OwnerRestController.java:71` | 있음 [확인 못 함]: 200. 주인 정보만 바뀌고 반려동물은 그대로. 근거: 관례. 코드로 읽은 예상: 본문에 없는 목록이 빈 목록으로 저장돼 반려동물의 owner_id가 비워진다. |

테스트:

- `updateOwner` (`OwnerApiBlackBoxIT.java:90`): 200
- `updateMissingOwnerReturns404` (`OwnerApiBlackBoxIT.java:115`): 404

덮은 조합: 64개 가운데 45개, 빠진 조합 19개

### GET /api/pets/types (동물 종류)

`PetRestController.java:41`

| 팩터 | 쓴 값과 근거 | 가능한 값과 출처 | 빠진 값 |
|---|---|---|---|
| Authorization 헤더 | **유효한 토큰** (`ApiBlackBoxTestSupport.java:127` 해석) | 유효한 토큰 `JwtAuthenticationFilter.java:51`<br>없음 `SecurityConfig.java:48-49`<br>잘못된 토큰 `JwtAuthenticationFilter.java:41-44` | 없음: 401 또는 403. 근거: SecurityConfig가 /api/**에 인증을 요구한다.<br>잘못된 토큰: 401 또는 403. 근거: 필터가 인증을 세우지 않는다. |

테스트:

- `getPetTypes` (`PetApiBlackBoxIT.java:28`): 200

덮은 조합: 해당 없음

### GET /api/pets/{petId} (반려동물 조회)

`PetRestController.java:47`

| 팩터 | 쓴 값과 근거 | 가능한 값과 출처 | 빠진 값 |
|---|---|---|---|
| Authorization 헤더 | **유효한 토큰** (`ApiBlackBoxTestSupport.java:127` 해석)<br>**없음** (`PetApiBlackBoxIT.java:23` 정적) | 유효한 토큰 `JwtAuthenticationFilter.java:51`<br>없음 `SecurityConfig.java:48-49`<br>잘못된 토큰 `JwtAuthenticationFilter.java:41-44` | 잘못된 토큰: 401 또는 403. 근거: 필터가 인증을 세우지 않는다. |
| 경로 petId | **양의 정수** (`PetApiBlackBoxIT.java:23` 정적, `PetApiBlackBoxIT.java:41` 정적, `PetApiBlackBoxIT.java:52` 정적) | 양의 정수 `PetRestController.java:47`<br>0 또는 음수 `PetRestController.java:50`<br>글자 `PetRestController.java:47` | 0 또는 음수: 404. 근거: 검사 없이 조회하고 그런 행이 없다.<br>글자: 400. 근거: 경로 변수가 Integer 타입이다. |
| 그 id의 반려동물 (경로 petId: 양의 정수일 때) | **있음** (`data.sql:36` 해석)<br>**없음** (`PetApiBlackBoxIT.java:52` 해석) | 있음 `PetRestController.java:50`<br>없음 `PetRestController.java:55`<br>있지만 주인이 없음 `PetRestController.java:49` | 있지만 주인이 없음: 200 또는 404. 규칙이 코드에 없다. 코드로는 주인을 거쳐 찾으므로 404다. |

테스트:

- `readingPetsRequiresAuthentication` (`PetApiBlackBoxIT.java:22`): 401 또는 403
- `getPetById` (`PetApiBlackBoxIT.java:39`): 200
- `getMissingPetReturns404` (`PetApiBlackBoxIT.java:51`): 404

덮은 조합: 3개 가운데 3개, 빠진 조합 0개

### POST /api/pets (반려동물 생성)

`PetRestController.java:60`

| 팩터 | 쓴 값과 근거 | 가능한 값과 출처 | 빠진 값 |
|---|---|---|---|
| Authorization 헤더 | **유효한 토큰** (`ApiBlackBoxTestSupport.java:127` 해석) | 유효한 토큰 `JwtAuthenticationFilter.java:51`<br>없음 `SecurityConfig.java:48-49`<br>잘못된 토큰 `JwtAuthenticationFilter.java:41-44` | 없음: 401 또는 403. 근거: SecurityConfig가 /api/**에 인증을 요구한다.<br>잘못된 토큰: 401 또는 403. 근거: 필터가 인증을 세우지 않는다. |
| 쿼리 ownerId | **정수** (`PetApiBlackBoxIT.java:63` 정적, `ConcurrencyBlackBoxIT.java:81` 해석) | 정수 `PetRestController.java:60`<br>없음 `PetRestController.java:61`<br>글자 `PetRestController.java:60` | 없음 [확인 못 함]: 400. 근거: 필수 값이 빠진 요청은 4xx로 거절하는 관례. 코드로 읽은 예상: 없으면 null이 그대로 조회에 들어가 500이 된다.<br>글자: 400. 근거: Integer 타입이다. |
| 그 id의 주인 (쿼리 ownerId: 정수일 때) | **있음** (`data.sql:25` 해석, `data.sql:30` 해석) | 있음 `PetRestController.java:61`<br>없음 `PetRestController.java:62` | 없음: 404. 근거: 주인이 없으면 404를 돌려준다. |
| 본문 id | **없음** (`PetApiBlackBoxIT.java:58-59` 정적, `ConcurrencyBlackBoxIT.java:88` 정적) | 없음 `Owner.java:98-99`<br>있음 `Owner.java:98-99` | 있음 [확인 못 함]: 저장하거나 4xx. 근거: 201은 만들어졌다는 뜻이다. 코드로 읽은 예상: 새것일 때만 목록에 더하므로 아무것도 저장하지 않고 201이 온다. |
| 본문 name | **채워짐** (`PetApiBlackBoxIT.java:58-59` 정적, `ConcurrencyBlackBoxIT.java:88` 정적) | 채워짐 `NamedEntity.java:35`<br>없음 또는 빈 글자 `NamedEntity.java:35`<br>31자 (한도 초과) `schema.sql:49` | 없음 또는 빈 글자: 400. 근거: 엔티티에 @NotBlank가 있다. @Valid가 없어 저장할 때 걸린다.<br>31자 (한도 초과): 400. 근거: 관례. 코드에 길이 검사가 없고 컬럼 길이를 넘는다. |
| 같은 이름의 반려동물 | **없음** (`PetApiBlackBoxIT.java:58` 추정)<br>**이미 있음** (`ConcurrencyBlackBoxIT.java:88` 해석) | 없음 `Owner.java:98-99`<br>이미 있음 `Owner.java:98-99` | 없음 |
| 본문 birthDate | **지난 날짜** (`PetApiBlackBoxIT.java:58-59` 정적, `ConcurrencyBlackBoxIT.java:88` 정적) | 지난 날짜 `Pet.java:50`<br>앞날 `Pet.java:50`<br>없음 `Pet.java:50`<br>날짜가 아닌 글자 `Pet.java:50` | 앞날 [확인 못 함]: 4xx. 근거: 화면용 PetController가 앞날의 생일을 거절한다. 코드로 읽은 예상: API에는 그 검사가 없어 그대로 저장되고 201이 온다.<br>없음: 4xx. 근거: 화면용 PetValidator는 필수로 본다. 코드로는 비어 있는 채로 저장된다.<br>날짜가 아닌 글자: 400. 근거: 날짜 타입이다. |
| 본문 type.id | **있는 종류** (`PetApiBlackBoxIT.java:58-59` 정적, `ConcurrencyBlackBoxIT.java:88` 정적) | 있는 종류 `Pet.java:54`<br>type이 없음 `schema.sql:51`<br>없는 종류 id `schema.sql:55`<br>id 없이 이름만 `Pet.java:54` | type이 없음 [확인 못 함]: 400. 근거: 화면용 PetValidator는 종류를 필수로 본다. 코드로 읽은 예상: 코드에 검사가 없고 컬럼이 NULL을 받지 않아 500이 된다.<br>없는 종류 id: 400. 근거: 관례. 코드에 검사가 없어 저장할 때 걸린다.<br>id 없이 이름만: 400. 근거: 관례. 저장되지 않은 종류를 가리키게 된다. |
| type.name과 id (본문 type.id: 있는 종류일 때) | **id와 맞는 이름** (`PetApiBlackBoxIT.java:58-59` 정적, `ConcurrencyBlackBoxIT.java:88` 정적) | id와 맞는 이름 `Pet.java:54`<br>id와 다른 이름 `PetRestController.java:70` | id와 다른 이름: 4xx이거나 저장된 이름을 돌려준다. 코드로는 요청의 이름을 그대로 돌려줘 저장된 것과 다르다. |
| 보내는 방식 | **한 번씩** (`PetApiBlackBoxIT.java:66` 정적)<br>**같은 주인에게 동시에 여러 번** (`ConcurrencyBlackBoxIT.java:82` 해석) | 한 번씩 `PetRestController.java:68`<br>같은 주인에게 동시에 여러 번 `PetRestController.java:68` | 없음 |

테스트:

- `createPet` (`PetApiBlackBoxIT.java:57`): 201
- `concurrentPetCreatesForSameOwnerAreAllPersisted` (`ConcurrencyBlackBoxIT.java:80`): 201, 모두 저장

덮은 조합: 113개 가운데 62개, 빠진 조합 51개

### GET /api/vets (수의사 목록)

`VetRestController.java:34`

| 팩터 | 쓴 값과 근거 | 가능한 값과 출처 | 빠진 값 |
|---|---|---|---|
| Authorization 헤더 | **유효한 토큰** (`ApiBlackBoxTestSupport.java:127` 해석)<br>**없음** (`VetApiBlackBoxIT.java:21` 정적) | 유효한 토큰 `JwtAuthenticationFilter.java:51`<br>없음 `SecurityConfig.java:48-49`<br>잘못된 토큰 `JwtAuthenticationFilter.java:41-44` | 잘못된 토큰: 401 또는 403. 근거: 필터가 인증을 세우지 않는다. |
| 쿼리 specialty | **없음** (`VetApiBlackBoxIT.java:21` 정적, `VetApiBlackBoxIT.java:28` 정적)<br>**있는 전문 분야 전체** (`VetApiBlackBoxIT.java:38` 정적) | 없음 `VetRestController.java:37`<br>있는 전문 분야 전체 `VetRestController.java:41`<br>분야 이름의 일부 `VetRestController.java:41`<br>대소문자가 다른 이름 `VetRestController.java:41`<br>없는 분야 `VetRestController.java:41`<br>빈 글자 `VetRestController.java:37` | 분야 이름의 일부: 200과 그 글자가 든 분야의 수의사. 근거: contains로 비교한다.<br>대소문자가 다른 이름: 200과 같은 결과. 근거: 양쪽을 소문자로 바꿔 비교한다.<br>없는 분야: 200과 빈 목록. 근거: 걸러 낸 목록을 그대로 돌려준다.<br>빈 글자: 200과 전체 목록. 근거: 빈 글자는 필터로 보지 않는다. |

테스트:

- `listingVetsRequiresAuthentication` (`VetApiBlackBoxIT.java:20`): 401 또는 403
- `listAllVets` (`VetApiBlackBoxIT.java:26`): 200
- `filterVetsBySpecialty` (`VetApiBlackBoxIT.java:37`): 200

덮은 조합: 6개 가운데 2개, 빠진 조합 4개

### GET /api/vets/{vetId} (수의사 조회)

`VetRestController.java:49`

| 팩터 | 쓴 값과 근거 | 가능한 값과 출처 | 빠진 값 |
|---|---|---|---|
| Authorization 헤더 | **유효한 토큰** (`ApiBlackBoxTestSupport.java:127` 해석) | 유효한 토큰 `JwtAuthenticationFilter.java:51`<br>없음 `SecurityConfig.java:48-49`<br>잘못된 토큰 `JwtAuthenticationFilter.java:41-44` | 없음: 401 또는 403. 근거: SecurityConfig가 /api/**에 인증을 요구한다.<br>잘못된 토큰: 401 또는 403. 근거: 필터가 인증을 세우지 않는다. |
| 경로 vetId | **양의 정수** (`VetApiBlackBoxIT.java:51` 정적, `VetApiBlackBoxIT.java:63` 정적) | 양의 정수 `VetRestController.java:49`<br>0 또는 음수 `VetRestController.java:50`<br>글자 `VetRestController.java:49` | 0 또는 음수: 200과 빈 본문. 근거: 검사 없이 찾고 없으면 null을 돌려준다.<br>글자: 400. 근거: 경로 변수가 Integer 타입이다. |
| 그 id의 수의사 (경로 vetId: 양의 정수일 때) | **있음** (`data.sql:3` 해석)<br>**없음** (`VetApiBlackBoxIT.java:63` 해석) | 있음 `VetRestController.java:50`<br>없음 `VetRestController.java:50` | 없음 |
| 수의사의 전문 분야 (그 id의 수의사: 있음일 때) | **있음** (`data.sql:13` 해석) | 있음 `data.sql:13`<br>없음 `data.sql:1` | 없음: 200과 빈 목록. 근거: 없으면 빈 묶음을 만든다. |

테스트:

- `getVetById` (`VetApiBlackBoxIT.java:49`): 200
- `getMissingVetReturnsEmptyBody` (`VetApiBlackBoxIT.java:62`): 200, 빈 본문

덮은 조합: 14개 가운데 8개, 빠진 조합 6개

### POST /api/reservations (예약 생성)

`ReservationRestController.java:64`

| 팩터 | 쓴 값과 근거 | 가능한 값과 출처 | 빠진 값 |
|---|---|---|---|
| Authorization 헤더 | **유효한 토큰** (`ApiBlackBoxTestSupport.java:127` 해석) | 유효한 토큰 `JwtAuthenticationFilter.java:51`<br>없음 `SecurityConfig.java:48-49`<br>잘못된 토큰 `JwtAuthenticationFilter.java:41-44` | 없음: 401 또는 403. 근거: SecurityConfig가 /api/**에 인증을 요구한다.<br>잘못된 토큰: 401 또는 403. 근거: 필터가 인증을 세우지 않는다. |
| 본문 nights | **3** (`ReservationApiBlackBoxIT.java:44` 해석)<br>**0** (`ReservationApiBlackBoxIT.java:104` 정적) | 3 `ReservationService.java:49`<br>0 `ReservationService.java:49`<br>1 (가장 작은 값) `ReservationService.java:49`<br>30 (가장 큰 값) `ReservationService.java:49`<br>31 `ReservationService.java:49`<br>음수 `ReservationService.java:49`<br>소수 (예: 3.9) `ReservationDtos.java:29-31`<br>없음 `ReservationDtos.java:29-31` | 1 (가장 작은 값): 201. 근거: 코드가 허용하는 경계다.<br>30 (가장 큰 값): 201. 근거: 코드가 허용하는 경계다.<br>31: 422. 근거: 코드의 박 수 범위 검사.<br>음수: 422. 근거: 코드의 박 수 범위 검사.<br>소수 (예: 3.9): 400이거나 잘라서 저장. 규칙이 코드에 없다.<br>없음: 400 또는 422. 근거: 관례. 생략한 숫자를 어떻게 읽는지는 프레임워크 설정에 달렸다. |
| 본문 roomNumber | **100과 499 사이** (`ReservationApiBlackBoxIT.java:56` 해석, `ReservationApiBlackBoxIT.java:103` 해석) | 100과 499 사이 `ReservationService.java:52`<br>100 (가장 작은 값) `ReservationService.java:52`<br>499 (가장 큰 값) `ReservationService.java:52`<br>99 `ReservationService.java:52`<br>500 `ReservationService.java:52`<br>없음 `ReservationDtos.java:29-31` | 100 (가장 작은 값): 201. 근거: 코드가 허용하는 경계다.<br>499 (가장 큰 값): 201. 근거: 코드가 허용하는 경계다.<br>99: 422. 근거: 코드의 방 번호 범위 검사.<br>500: 422. 근거: 코드의 방 번호 범위 검사.<br>없음: 400 또는 422. 근거: 관례. 생략한 숫자를 어떻게 읽는지는 프레임워크 설정에 달렸다. |
| 본문 animalCount | **1 (가장 작은 값)** (`ReservationApiBlackBoxIT.java:45` 해석) | 1 (가장 작은 값) `ReservationService.java:55`<br>4 (가장 큰 값) `ReservationService.java:55`<br>0 `ReservationService.java:55`<br>5 `ReservationService.java:55`<br>없음 `ReservationDtos.java:29-31` | 4 (가장 큰 값): 201. 근거: 코드가 허용하는 경계다.<br>0: 422. 근거: 코드의 동물 수 범위 검사.<br>5: 422. 근거: 코드의 동물 수 범위 검사.<br>없음: 400 또는 422. 근거: 관례. 생략한 숫자를 어떻게 읽는지는 프레임워크 설정에 달렸다. |
| 본문 petName | **3자** (`ReservationApiBlackBoxIT.java:40` 해석) | 3자 `ReservationService.java:58`<br>2자 (가장 짧음) `ReservationService.java:58`<br>50자 (가장 긺) `ReservationService.java:58`<br>1자 `ReservationService.java:58`<br>51자 `ReservationService.java:58`<br>없음 `ReservationService.java:58` | 2자 (가장 짧음): 201. 근거: 코드가 허용하는 경계다.<br>50자 (가장 긺): 201. 근거: 코드의 한도와 컬럼 길이가 같다.<br>1자: 422. 근거: 코드의 이름 길이 검사.<br>51자: 422. 근거: 코드의 이름 길이 검사.<br>없음: 422. 근거: 코드의 이름 길이 검사. |
| 본문 priceTier | **BASIC** (`ReservationApiBlackBoxIT.java:47` 해석) | BASIC `PriceTier.java:24`<br>PREMIUM `PriceTier.java:24`<br>VIP `ReservationService.java:64`<br>모르는 등급 `PriceTier.java:24`<br>없음 `ReservationService.java:61` | PREMIUM: 보증금이 충분하면 201. 근거: 등급마다 요금이 다르다.<br>VIP: 포인트가 500 이상이면 201, 모자라면 422. 근거: 코드의 VIP 조건.<br>모르는 등급: 400. 근거: 정해진 값만 받는 타입이다.<br>없음: 422. 근거: 코드의 등급 필수 검사. |
| 본문 loyaltyPoints | **0** (`ReservationApiBlackBoxIT.java:46` 해석) | 0 `ReservationService.java:64`<br>500 이상 `ReservationService.java:64`<br>음수 `ReservationService.java:80`<br>정수의 최댓값 `ReservationService.java:82`<br>없음 `ReservationDtos.java:29-31` | 500 이상: 201. 근거: VIP가 되는 경계다.<br>음수 [규칙 확인 필요]: 규칙이 코드와 설계 문서에 없다. 거절할지 받을지 정해야 한다. 코드로 읽은 예상: VIP가 아니면 검사가 없어 음수로도 저장되고 201이 온다.<br>정수의 최댓값: 4xx이거나 그대로 저장. 코드로는 프로모션 점수를 더하다 음수로 바뀔 수 있다.<br>없음: 0으로 볼지 400인지 코드에 없다. 프레임워크 설정에 달렸다. |
| 본문 ownerEmail | **맞는 형식** (`ReservationApiBlackBoxIT.java:41` 해석) | 맞는 형식 `ReservationService.java:67`<br>@가 없는 글자 `ReservationService.java:67`<br>256자 이상 `schema.sql:70`<br>없음 `ReservationService.java:67` | @가 없는 글자: 422. 근거: 코드의 이메일 형식 검사.<br>256자 이상: 4xx. 근거: 관례. 형식만 보고 길이는 보지 않아 컬럼 길이를 넘는다.<br>없음: 422. 근거: 코드의 이메일 필수 검사. |
| 본문 checkInDate | **한 달 뒤** (`ReservationApiBlackBoxIT.java:49` 해석) | 한 달 뒤 `ReservationService.java:70`<br>내일 (가장 이른 날) `ReservationService.java:70`<br>오늘 `ReservationService.java:70`<br>지난 날짜 `ReservationService.java:70`<br>없음 `ReservationService.java:70`<br>날짜가 아닌 글자 `ReservationDtos.java:29-31` | 내일 (가장 이른 날): 201. 근거: 오늘보다 뒤면 받는다.<br>오늘: 422. 근거: 코드의 입실일 검사.<br>지난 날짜: 422. 근거: 코드의 입실일 검사.<br>없음: 422. 근거: 코드의 입실일 검사.<br>날짜가 아닌 글자: 400. 근거: 날짜 타입이다. |
| 보증금과 숙박 요금 | **충분함** (`ReservationApiBlackBoxIT.java:48` 해석) | 충분함 `ReservationService.java:73`<br>딱 맞는 가장 적은 금액 `ReservationService.java:73`<br>모자람 `ReservationService.java:73`<br>없음 `ReservationDtos.java:29-31` | 딱 맞는 가장 적은 금액: 201. 근거: 보증금의 1.1배가 요금 이상이면 받는다.<br>모자람: 422. 근거: 코드의 보증금 검사.<br>없음: 400 또는 422. 근거: 관례. 생략한 숫자를 어떻게 읽는지는 프레임워크 설정에 달렸다. |
| 같은 방의 확정 예약 | **자리 있음** (`ReservationApiBlackBoxIT.java:56` 추정) | 자리 있음 `ReservationService.java:76`<br>가득 참 `ReservationService.java:76` | 가득 참 [확인 못 함]: 409. 근거: 설계 문서와 코드의 정원 검사. 코드로 읽은 예상: 기대와 같다. 검사가 없어지면 201로 바뀌어 테스트로 지킬 수 있다. |
| 본문 promoCode | **WELCOME10** (`ReservationApiBlackBoxIT.java:42` 해석) | WELCOME10 `ReservationService.java:81`<br>없음 `ReservationService.java:84`<br>다른 코드 `ReservationService.java:81`<br>보너스 점수를 받는 코드 (예: WINTER) `ReservationService.java:84`<br>51자 (한도 초과) `schema.sql:71` | 없음: 201이고 promoApplied: false. 근거: 없는 값을 따로 다룬다.<br>다른 코드: 201이고 promoApplied: false. 근거: 정해진 코드와만 비교한다.<br>보너스 점수를 받는 코드 (예: WINTER): 201이고 포인트에 50이 더해진다. 근거: 해시 조건이 맞는 코드다.<br>51자 (한도 초과) [확인 못 함]: 4xx. 근거: 같은 요청의 다른 항목은 저장 전에 거절한다. 코드로 읽은 예상: 코드에 길이 검사가 없고 컬럼 길이를 넘어 500이 된다. |

테스트:

- `fullCrudRoundTrip` (`ReservationApiBlackBoxIT.java:55`): 201
- `createWithInvalidNightsReturns422` (`ReservationApiBlackBoxIT.java:102`): 422

덮은 조합: 405개 가운데 66개, 빠진 조합 339개

### GET /api/reservations (예약 목록)

`ReservationRestController.java:85`

| 팩터 | 쓴 값과 근거 | 가능한 값과 출처 | 빠진 값 |
|---|---|---|---|
| Authorization 헤더 | **없음** (`ReservationApiBlackBoxIT.java:97` 정적) | 유효한 토큰 `JwtAuthenticationFilter.java:51`<br>없음 `SecurityConfig.java:48-49`<br>잘못된 토큰 `JwtAuthenticationFilter.java:41-44` | 유효한 토큰 [확인 못 함]: 200과 예약 목록. 필터를 주면 맞는 예약만. 근거: 설계 문서와 코드. 코드로 읽은 예상: 기대와 같다. 필터 조건이 깨지면 목록이 달라져 테스트로 지킬 수 있다.<br>잘못된 토큰: 401 또는 403. 근거: 필터가 인증을 세우지 않는다. |
| 쿼리 minNights | **없음** (`ReservationApiBlackBoxIT.java:97` 정적) | 없음 `ReservationService.java:115`<br>양수 `ReservationService.java:115`<br>0 `ReservationRestController.java:87`<br>음수 `ReservationRestController.java:87`<br>글자 `ReservationRestController.java:85` | 양수: 200과 그 박 수 이상인 예약. 근거: 이상으로 비교한다.<br>0: 200과 전체 목록. 근거: 음수만 거절한다.<br>음수: 400. 근거: 코드의 음수 검사.<br>글자: 400. 근거: Integer 타입이다. |
| 쿼리 tier | **없음** (`ReservationApiBlackBoxIT.java:97` 정적) | 없음 `ReservationService.java:116`<br>있는 등급 `ReservationService.java:116`<br>모르는 등급 `ReservationRestController.java:86` | 있는 등급: 200과 그 등급의 예약. 근거: 같은 등급만 남긴다.<br>모르는 등급: 400. 근거: 정해진 값만 받는 타입이다. |
| 쿼리 recentOnly | **없음** (`ReservationApiBlackBoxIT.java:97` 정적) | 없음 `ReservationRestController.java:86`<br>true `ReservationService.java:117`<br>참·거짓이 아닌 글자 `ReservationRestController.java:86` | true: 200과 최근 한 주에 만든 예약. 근거: 만든 시각으로 거른다.<br>참·거짓이 아닌 글자: 400. 근거: boolean 타입이다. |

테스트:

- `listingRequiresAuthentication` (`ReservationApiBlackBoxIT.java:96`): 401 또는 403

덮은 조합: 23개 가운데 0개, 빠진 조합 23개

### GET /api/reservations/{id} (예약 조회)

`ReservationRestController.java:74`

| 팩터 | 쓴 값과 근거 | 가능한 값과 출처 | 빠진 값 |
|---|---|---|---|
| Authorization 헤더 | **유효한 토큰** (`ApiBlackBoxTestSupport.java:127` 해석) | 유효한 토큰 `JwtAuthenticationFilter.java:51`<br>없음 `SecurityConfig.java:48-49`<br>잘못된 토큰 `JwtAuthenticationFilter.java:41-44` | 없음: 401 또는 403. 근거: SecurityConfig가 /api/**에 인증을 요구한다.<br>잘못된 토큰: 401 또는 403. 근거: 필터가 인증을 세우지 않는다. |
| 경로 id | **양의 정수** (`ReservationApiBlackBoxIT.java:69` 해석, `ReservationApiBlackBoxIT.java:91` 해석, `ReservationApiBlackBoxIT.java:129` 정적)<br>**0** (`ReservationApiBlackBoxIT.java:135` 정적) | 양의 정수 `ReservationRestController.java:76`<br>0 `ReservationRestController.java:76`<br>음수 `ReservationRestController.java:76`<br>글자 `ReservationRestController.java:74` | 음수: 400. 근거: 코드의 양수 검사.<br>글자: 400. 근거: Integer 타입이다. |
| 쿼리 includeStale | **없음** (`ReservationApiBlackBoxIT.java:69` 정적, `ReservationApiBlackBoxIT.java:91` 정적, `ReservationApiBlackBoxIT.java:129` 정적, `ReservationApiBlackBoxIT.java:135` 정적) | 없음 `ReservationRestController.java:75`<br>true `ReservationRestController.java:75`<br>false `ReservationService.java:107`<br>참·거짓이 아닌 글자 `ReservationRestController.java:75` | true: 200. 근거: 뺐을 때와 같은 값이다.<br>false: 입실일이 앞날이면 200, 지났으면 404. 근거: 설계 문서와 코드.<br>참·거짓이 아닌 글자: 400. 근거: boolean 타입이다. |
| 그 id의 예약 (경로 id: 양의 정수일 때) | **있음** (`ReservationApiBlackBoxIT.java:58` 해석)<br>**없음** (`ReservationApiBlackBoxIT.java:129` 해석)<br>**방금 지움** (`ReservationApiBlackBoxIT.java:89` 해석) | 있음 `ReservationService.java:105`<br>없음 `ReservationService.java:106`<br>방금 지움 `ReservationService.java:106` | 없음 |
| 저장된 입실일 (그 id의 예약: 있음일 때) | **앞날** (`ReservationApiBlackBoxIT.java:49` 해석) | 앞날 `ReservationService.java:107`<br>지난 날짜 `ReservationService.java:107` | 지난 날짜: 200. includeStale=false면 404. 근거: 설계 문서와 코드. |

테스트:

- `fullCrudRoundTrip` (`ReservationApiBlackBoxIT.java:55`): 200
- `fullCrudRoundTrip #2` (`ReservationApiBlackBoxIT.java:55`): 404
- `getMissingReturns404` (`ReservationApiBlackBoxIT.java:128`): 404
- `getNonPositiveIdReturns400` (`ReservationApiBlackBoxIT.java:134`): 400

덮은 조합: 24개 가운데 10개, 빠진 조합 14개

### PUT /api/reservations/{id} (예약 수정)

`ReservationRestController.java:95`

| 팩터 | 쓴 값과 근거 | 가능한 값과 출처 | 빠진 값 |
|---|---|---|---|
| Authorization 헤더 | **유효한 토큰** (`ApiBlackBoxTestSupport.java:127` 해석) | 유효한 토큰 `JwtAuthenticationFilter.java:51`<br>없음 `SecurityConfig.java:48-49`<br>잘못된 토큰 `JwtAuthenticationFilter.java:41-44` | 없음: 401 또는 403. 근거: SecurityConfig가 /api/**에 인증을 요구한다.<br>잘못된 토큰: 401 또는 403. 근거: 필터가 인증을 세우지 않는다. |
| 경로 id | **양의 정수** (`ReservationApiBlackBoxIT.java:77` 해석, `ReservationApiBlackBoxIT.java:84` 해석) | 양의 정수 `ReservationRestController.java:97`<br>0 `ReservationRestController.java:97`<br>음수 `ReservationRestController.java:97`<br>글자 `ReservationRestController.java:95` | 0: 400. 근거: 코드의 양수 검사.<br>음수: 400. 근거: 코드의 양수 검사.<br>글자: 400. 근거: Integer 타입이다. |
| 본문에 든 항목 | **status만** (`ReservationApiBlackBoxIT.java:75` 정적, `ReservationApiBlackBoxIT.java:82` 정적) | status만 `ReservationRestController.java:100`<br>nights만 `ReservationRestController.java:100`<br>둘 다 `ReservationRestController.java:100`<br>둘 다 없음 `ReservationRestController.java:100` | nights만: 200이고 박 수만 바뀐다. 근거: 하나만 있어도 받는다.<br>둘 다: 200이고 둘 다 바뀐다. 근거: 차례로 처리한다.<br>둘 다 없음: 400. 근거: 하나는 있어야 한다는 코드의 검사. |
| 그 id의 예약 (경로 id: 양의 정수일 때) | **있음** (`ReservationApiBlackBoxIT.java:58` 해석) | 있음 `ReservationService.java:121`<br>없음 `ReservationService.java:122` | 없음: 404. 근거: 설계 문서와 코드. |
| 저장된 입실일 (그 id의 예약: 있음일 때) | **앞날** (`ReservationApiBlackBoxIT.java:49` 해석) | 앞날 `ReservationService.java:124`<br>오늘이거나 지남 `ReservationService.java:124` | 오늘이거나 지남: 422. 근거: 입실이 시작되면 고칠 수 없다는 코드의 검사. |
| 상태 바꾸기 (지금 → 요청) (본문에 든 항목: status만, 둘 다일 때) | **대기 → 확정** (`ReservationApiBlackBoxIT.java:75` 해석)<br>**확정 → 취소** (`ReservationApiBlackBoxIT.java:82` 해석) | 대기 → 확정 `ReservationStatus.java:31`<br>확정 → 취소 `ReservationStatus.java:32`<br>대기 → 취소 `ReservationStatus.java:31`<br>확정 → 입실 `ReservationStatus.java:32`<br>대기 → 입실 `ReservationService.java:129`<br>확정 → 대기 `ReservationService.java:129`<br>입실 → 다른 상태 `ReservationStatus.java:33`<br>취소 → 다른 상태 `ReservationStatus.java:33`<br>같은 상태로 `ReservationService.java:128`<br>모르는 상태 `ReservationDtos.java:35` | 대기 → 취소: 200. 근거: 코드가 허용하는 변경이다.<br>확정 → 입실: 200. 근거: 코드가 허용하는 변경이다.<br>대기 → 입실: 409. 근거: 허용하지 않는 변경은 409다.<br>확정 → 대기: 409. 근거: 허용하지 않는 변경은 409다.<br>입실 → 다른 상태: 409. 근거: 끝난 상태에서는 바꿀 수 없다.<br>취소 → 다른 상태: 409. 근거: 끝난 상태에서는 바꿀 수 없다.<br>같은 상태로: 200이고 그대로다. 근거: 같은 상태는 검사하지 않는다.<br>모르는 상태: 400. 근거: 정해진 값만 받는 타입이다. |
| 본문 nights (본문에 든 항목: nights만, 둘 다일 때) | 없음 | 범위 안, 보증금 충분 `ReservationService.java:135`<br>범위 안, 보증금 모자람 `ReservationService.java:142`<br>0 `ReservationService.java:135`<br>31 `ReservationService.java:135`<br>글자 `ReservationDtos.java:35` | 범위 안, 보증금 충분: 200이고 박 수가 바뀐다. 근거: 범위 안의 값이다.<br>범위 안, 보증금 모자람 [규칙 확인 필요]: 규칙이 설계 문서에 없다. 만들 때처럼 거절할지 정해야 한다. 코드로 읽은 예상: 고칠 때는 보증금을 다시 보지 않아 200이 온다.<br>0: 422. 근거: 코드의 박 수 범위 검사.<br>31: 422. 근거: 코드의 박 수 범위 검사.<br>글자: 400. 근거: Integer 타입이다. |
| 같은 방의 확정 예약 | **자리 있음** (`ReservationApiBlackBoxIT.java:56` 추정) | 자리 있음 `ReservationService.java:138`<br>가득 참, 박 수는 그대로 `ReservationService.java:146`<br>가득 참, 박 수를 바꿈 `ReservationService.java:138` | 가득 참, 박 수는 그대로 [규칙 확인 필요]: 규칙이 설계 문서에 없다. 확정할 때도 정원을 볼지 정해야 한다. 코드로 읽은 예상: 박 수를 바꿀 때만 정원을 보므로 정원을 넘겨 확정되고 200이 온다.<br>가득 참, 박 수를 바꿈: 409. 근거: 설계 문서와 코드. 고치는 예약이 이미 확정이면 자신도 세므로 규칙을 확인해야 한다. |

테스트:

- `fullCrudRoundTrip` (`ReservationApiBlackBoxIT.java:55`): 200
- `fullCrudRoundTrip #2` (`ReservationApiBlackBoxIT.java:55`): 200

덮은 조합: 98개 가운데 27개, 빠진 조합 71개

### DELETE /api/reservations/{id} (예약 삭제)

`ReservationRestController.java:109`

| 팩터 | 쓴 값과 근거 | 가능한 값과 출처 | 빠진 값 |
|---|---|---|---|
| Authorization 헤더 | **유효한 토큰** (`ApiBlackBoxTestSupport.java:127` 해석) | 유효한 토큰 `JwtAuthenticationFilter.java:51`<br>없음 `SecurityConfig.java:48-49`<br>잘못된 토큰 `JwtAuthenticationFilter.java:41-44` | 없음: 401 또는 403. 근거: SecurityConfig가 /api/**에 인증을 요구한다.<br>잘못된 토큰: 401 또는 403. 근거: 필터가 인증을 세우지 않는다. |
| 경로 id | **양의 정수** (`ReservationApiBlackBoxIT.java:89` 해석, `ReservationApiBlackBoxIT.java:120` 해석, `ReservationApiBlackBoxIT.java:123` 해석) | 양의 정수 `ReservationRestController.java:111`<br>0 `ReservationRestController.java:111`<br>음수 `ReservationRestController.java:111`<br>글자 `ReservationRestController.java:109` | 0: 400. 근거: 코드의 양수 검사.<br>음수: 400. 근거: 코드의 양수 검사.<br>글자: 400. 근거: Integer 타입이다. |
| 쿼리 confirm | **true** (`ReservationApiBlackBoxIT.java:89` 정적, `ReservationApiBlackBoxIT.java:123` 정적)<br>**없음** (`ReservationApiBlackBoxIT.java:120` 정적) | true `ReservationRestController.java:114`<br>없음 `ReservationRestController.java:114`<br>false `ReservationRestController.java:114`<br>참·거짓이 아닌 글자 `ReservationRestController.java:110` | false: 400. 근거: true가 아니면 거절한다.<br>참·거짓이 아닌 글자: 400. 근거: boolean 타입이다. |
| 그 id의 예약 (경로 id: 양의 정수일 때) | **있음** (`ReservationApiBlackBoxIT.java:58` 해석, `ReservationApiBlackBoxIT.java:111` 해석) | 있음 `ReservationService.java:152`<br>없음 `ReservationService.java:153` | 없음: 404. 근거: 설계 문서와 코드. |
| 저장된 상태 (그 id의 예약: 있음일 때) | **취소** (`ReservationApiBlackBoxIT.java:82` 해석)<br>**대기** (`ReservationApiBlackBoxIT.java:111` 해석) | 취소 `ReservationService.java:155`<br>대기 `ReservationService.java:155`<br>확정 `ReservationService.java:155`<br>입실 `ReservationService.java:155` | 확정 [확인 못 함]: 409. 근거: 설계 문서와 코드의 상태 검사. 코드로 읽은 예상: 기대와 같다. 검사가 없어지면 204로 바뀌어 테스트로 지킬 수 있다.<br>입실: 409. 근거: 설계 문서와 코드의 상태 검사. |
| 저장된 입실일 (그 id의 예약: 있음일 때) | **한 달 뒤** (`ReservationApiBlackBoxIT.java:49` 해석) | 한 달 뒤 `ReservationService.java:159`<br>48시간 안 `ReservationService.java:159` | 48시간 안: 409. 근거: 설계 문서와 코드의 시간 검사. |

테스트:

- `fullCrudRoundTrip` (`ReservationApiBlackBoxIT.java:55`): 204
- `deleteWithoutConfirmReturns400` (`ReservationApiBlackBoxIT.java:110`): 400
- `deleteWithoutConfirmReturns400 #2` (`ReservationApiBlackBoxIT.java:110`): 204

덮은 조합: 20개 가운데 20개, 빠진 조합 0개

### 파일 목록

| 이름 | 경로 |
|---|---|
| `ApiBlackBoxTestSupport.java` | `src/test/java/org/springframework/samples/petclinic/api/ApiBlackBoxTestSupport.java` |
| `AuthApiBlackBoxIT.java` | `src/test/java/org/springframework/samples/petclinic/api/AuthApiBlackBoxIT.java` |
| `AuthController.java` | `src/main/java/org/springframework/samples/petclinic/security/AuthController.java` |
| `BaseEntity.java` | `src/main/java/org/springframework/samples/petclinic/model/BaseEntity.java` |
| `ConcurrencyBlackBoxIT.java` | `src/test/java/org/springframework/samples/petclinic/api/ConcurrencyBlackBoxIT.java` |
| `CustomUserDetailsService.java` | `src/main/java/org/springframework/samples/petclinic/security/CustomUserDetailsService.java` |
| `JwtAuthenticationFilter.java` | `src/main/java/org/springframework/samples/petclinic/security/JwtAuthenticationFilter.java` |
| `JwtUtil.java` | `src/main/java/org/springframework/samples/petclinic/security/JwtUtil.java` |
| `NamedEntity.java` | `src/main/java/org/springframework/samples/petclinic/model/NamedEntity.java` |
| `Owner.java` | `src/main/java/org/springframework/samples/petclinic/owner/Owner.java` |
| `OwnerApiBlackBoxIT.java` | `src/test/java/org/springframework/samples/petclinic/api/OwnerApiBlackBoxIT.java` |
| `OwnerRestController.java` | `src/main/java/org/springframework/samples/petclinic/owner/OwnerRestController.java` |
| `Person.java` | `src/main/java/org/springframework/samples/petclinic/model/Person.java` |
| `Pet.java` | `src/main/java/org/springframework/samples/petclinic/owner/Pet.java` |
| `PetApiBlackBoxIT.java` | `src/test/java/org/springframework/samples/petclinic/api/PetApiBlackBoxIT.java` |
| `PetController.java` | `src/main/java/org/springframework/samples/petclinic/owner/PetController.java` |
| `PetRestController.java` | `src/main/java/org/springframework/samples/petclinic/owner/PetRestController.java` |
| `PriceTier.java` | `src/main/java/org/springframework/samples/petclinic/boarding/PriceTier.java` |
| `ReservationApiBlackBoxIT.java` | `src/test/java/org/springframework/samples/petclinic/api/ReservationApiBlackBoxIT.java` |
| `ReservationDtos.java` | `src/main/java/org/springframework/samples/petclinic/boarding/ReservationDtos.java` |
| `ReservationRestController.java` | `src/main/java/org/springframework/samples/petclinic/boarding/ReservationRestController.java` |
| `ReservationService.java` | `src/main/java/org/springframework/samples/petclinic/boarding/ReservationService.java` |
| `ReservationStatus.java` | `src/main/java/org/springframework/samples/petclinic/boarding/ReservationStatus.java` |
| `SecurityConfig.java` | `src/main/java/org/springframework/samples/petclinic/security/SecurityConfig.java` |
| `TokenRejectionBlackBoxIT.java` | `src/test/java/org/springframework/samples/petclinic/api/TokenRejectionBlackBoxIT.java` |
| `VetApiBlackBoxIT.java` | `src/test/java/org/springframework/samples/petclinic/api/VetApiBlackBoxIT.java` |
| `VetRestController.java` | `src/main/java/org/springframework/samples/petclinic/vet/VetRestController.java` |
| `data.sql` | `src/main/resources/db/h2/data.sql` |
| `schema.sql` | `src/main/resources/db/h2/schema.sql` |

## 4. 정할 것

1. 같은 방의 확정 예약이 가득 찼을 때 대기 예약을 확정할 수 있는가(1번). 이미 확정된 예약의 박 수를 바꿀 때 자기 자신도 정원에 세는가(`ReservationService.java:138-139`).
2. 박 수를 늘려 보증금이 모자라게 되는 수정을 받을 것인가(2번).
3. 포인트가 음수인 예약을 받을 것인가(3번).
4. 정수 자리에 소수가 오면 거절할 것인가, 잘라서 받을 것인가.
5. 한 주인에게 같은 이름의 반려동물을 여럿 만들 수 있는가. 화면은 거절하고(`PetController.java:109-110`) API는 받는다. 동시성 테스트는 받는 것을 전제로 한다(`ConcurrencyBlackBoxIT.java:95`).
6. 주인이 없는 반려동물을 조회하면 404인가.
7. 없는 수의사를 조회하면 200과 빈 본문이 맞는가. 테스트는 문서화된 동작이라고 적었고(`VetApiBlackBoxIT.java:61`) 주인과 반려동물은 404다.
8. 인증이 거절된 이유를 응답에 드러낼 것인가(4번, `error-code-report.md`).
