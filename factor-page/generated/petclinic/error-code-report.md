# 에러 코드 노출 요청: 인증 거절

결함 보고가 아니다. 서로 다른 인증 실패가 같은 응답으로 나와 테스트가 원인을 구분하지 못한다는 것을 알린다. 드러낼지, 어떻게 드러낼지는 서비스를 맡은 쪽이 정한다. 인증 실패는 원인을 숨기는 것이 맞을 수도 있다.

## `/api/**`의 토큰 거절

1. **요청**: `GET /api/owners`에 아래의 `Authorization` 헤더를 넣는다. 같은 필터를 쓰는 다른 `/api/**` 주소도 같다. `/api/auth/**`는 빼고 본다.
2. **구분되지 않는 실패와 검사의 위치**

| 실패 | 검사 | 지금 테스트 |
|---|---|---|
| 헤더가 없음 | `src/main/java/org/springframework/samples/petclinic/security/JwtAuthenticationFilter.java:38` | 있음 |
| `Bearer` 없이 토큰만 | `src/main/java/org/springframework/samples/petclinic/security/JwtAuthenticationFilter.java:38` | 있음 |
| 토큰의 형식이 깨짐 | `src/main/java/org/springframework/samples/petclinic/security/JwtUtil.java:43` | 있음 |
| 서명이 다름 | `src/main/java/org/springframework/samples/petclinic/security/JwtUtil.java:43` | 있음 |
| 만료됨 | `src/main/java/org/springframework/samples/petclinic/security/JwtUtil.java:43`, `src/main/java/org/springframework/samples/petclinic/security/JwtUtil.java:67` | 없음 |

3. **지금 돌아오는 응답**: 테스트는 401 또는 403만 확인한다(`src/test/java/org/springframework/samples/petclinic/api/TokenRejectionBlackBoxIT.java:43`). 필터는 예외를 로그로만 남기고(`src/main/java/org/springframework/samples/petclinic/security/JwtAuthenticationFilter.java:43-45`) 인증 없이 다음으로 넘긴다. 그래서 다섯 실패가 모두 `src/main/java/org/springframework/samples/petclinic/security/SecurityConfig.java:48-49`에서 같은 이유로 거절된다. 실제 상태 코드와 본문은 보지 못했다.
4. **확인한 방법**: 코드를 읽음. 요청은 보내지 않았다.
5. **테스트가 지키지 못하는 것**
   - 만료를 따로 확인하는 검사(`JwtUtil.java:67`)가 없어져도 파서가 만료를 먼저 거절해 응답이 같다.
   - `Bearer` 확인(`JwtAuthenticationFilter.java:38`)이 없어져도 앞 글자가 잘린 토큰이 파서에서 거절돼 `tokenWithoutBearerSchemeIsRejected`가 그대로 통과한다.
   - 서명 검사는 지켜진다. 없어지면 바꾼 토큰이 통과해 테스트가 실패한다.
6. **요청**: 실패의 원인마다 구분되는 값이 응답에 드러났으면 한다. 예약 API는 이미 `error` 항목에 원인을 적어 돌려준다(`src/main/java/org/springframework/samples/petclinic/boarding/ReservationRestController.java:127-145`).
7. **드러나면 쓸 수 있는 테스트**
   - 만료된 토큰은 만료를 이유로 거절된다. 만료된 토큰을 얻을 방법(예: 짧은 만료 시간의 시험 환경)도 있어야 한다.
   - `Bearer`가 없는 헤더는 형식을 이유로 거절된다.
   - 깨진 토큰과 서명이 다른 토큰은 서로 다른 이유로 거절된다.
