# 품질 대시보드 데모구성 v1

baekchangjoon 공개 저장소 34개의 테스트 결과를 피라미드 구조로 보여 주는 정적 페이지다(2026-12-27 자료). 운영 대시보드(`site-gen/`)와는 따로 돌고, main의 코드는 바꾸지 않았다. 앞서 만든 목업은 `mockup/c-level-dashboard` 브랜치에 있다.

## 보기

`demo/site/index.html`을 브라우저로 연다. 빌드는 필요 없다. 글꼴만 jsDelivr에서 받는다.

## 화면

| 단계 | 주소 | 내용 |
|---|---|---|
| 1 | `#home` | 위는 점 격자 벽(칸마다 가장 최근 결과), 아래는 지금 대시보드. 분류의 빈 곳을 누르면 아래 목록으로 간다 |
| 2 | `#t-<분류>`, `#t-all` | 트리맵과 그 분류의 과제 목록 |
| 3 | `#p-<과제>` | 한눈에. `--trend` 추이, `--api` API(`-factor` 팩터 조합 목록, 뒤에 `-gate` 관문, `-petal` 꽃잎), `--quality` 코드 품질, `--map` 커버리지맵(`-ripple` 파급 물결, `-rank` 우선순위, `-fill` 직접 채우기, `-d-<도메인>`, `-r<규칙 번호>`) |
| 4 | `#f-<과제>-<API 번호>` | 조합 보기(노선도, `-gate` 관문, `-petal` 꽃잎)와 `-mix` 직접 조합, 팩터별 테스트 코드. 번호 뒤에 `-gen`이 붙으면 자동 생성 테스트에서 뽑은 것이다 |

기간(전체, 최근 1일, 최근 1주일, 날짜 지정)과 검색은 모든 화면의 오른쪽 위에 있다.

## 값을 정한 규칙

- **칸의 상태**: 기간 안에서 종류마다 가장 최근 결과를 본다. 하나라도 실패면 실패이고, 이름은 Unit, API, E2E, Sonar 순서로 하나만 적고 나머지는 `+n`으로 적는다. 셋이 모두 실패가 아닌데 어떤 워크플로의 마지막 실행이 실패면 CI 실패다. `BuildFailed`(워크플로 파일을 못 읽었을 때 GitHub이 붙이는 이름)는 상태에서 빼고 통과율에는 넣는다.
- **기간의 기준**: 최근 1일과 1주일은 데이터를 모은 때(2026-12-27 22:40 KST)부터 센다. 실제로 돈 과제가 적어 기본은 전체다.
- **실행 없음과 기록 없음**: 기간 밖에만 결과가 있으면 "이 기간에 실행 없음", 결과가 전혀 없으면 "기록 없음"이다. 둘 다 실패로 세지 않는다.
- **숫자의 링크**: 그 값이 나온 실행, 작업, 테스트 검사, 게시된 리포트, Sonar로만 건다. 그런 곳이 없는 값은 링크 없이 "실행 리포트 없음"이라고 적고, 값이 적힌 문서는 출처로만 보여 준다. 문서에만 있는 결과는 통과나 실패로 세지 않는다. `check/check.mjs`가 링크마다 어디로 가는지 종류로 나눠 확인한다.
- **Allure 리포트**: 통과 수의 링크는 그 실행의 Allure 리포트로 간다. `tainted-spring-blackbox-tests`의 `Publish test reports` 워크플로가 과제들의 main 결과를 모아 https://baekchangjoon.github.io/tainted-spring-blackbox-tests/ 에 올린다. 매시간 돌도록 예약했지만 GitHub의 지연으로 실제로는 몇 시간에 한 번 돈다. 로그인 없이 열리고, 과제와 종류마다 최근 10번만 남는다. 리포트가 있는 실행은 CI 작업 수 대신 리포트의 테스트 건수로 센다(건너뛴 테스트는 뺀다). 리포트가 없는 과제와 오래된 실행은 예전처럼 실행이나 검사로 링크한다.
- **Unit test**: 통합 테스트도 여기에 넣었다. 테스트 건수가 기록에 없으면 CI 작업 수로 세고 그렇게 적는다.
- **tainted-spring 서비스의 API test**: 2026-12-27부터 main의 `API test` 워크플로가 남긴 값이다. 건수는 그 실행의 Allure 리포트로, 리포트가 없던 첫 실행은 `API test report` 검사로, 커버리지는 숫자가 적힌 실행 요약으로 링크한다. 2026-06-13의 라인 커버리지는 사람이 쓴 전체 흐름 테스트로 잰 값이라 추이에서 선으로 잇지 않는다.
- **Sonar**: Overall은 2026-11-21에 모은 값이다. New code는 PR 검사 `SonarQube Code Analysis`에 남은 게이트와 새 이슈 수다. 이슈는 합계로만 남아서 0건일 때만 Bug, Vulnerability, Code smell을 0으로 적고, 아니면 합계만 적는다. 칸의 S는 Overall 게이트, 없으면 가장 최근 PR의 게이트이고, 둘 다 없는데 분석이 돌았으면 "분석만 돎"이다.
- **격리한 테스트**: 돌리지 않으므로 전체 건수에서 빼고 "격리(실행 안 함)"로 따로 적는다.
- **API 커버리지**: spring-petclinic은 코드에 적힌 응답 갈래 중 테스트가 결과까지 확인한 비율이다. 다른 과제는 주소를 부르는 테스트 코드가 있는지만 적는다.
- **팩터 조합**: 팩터를 뽑은 테스트가 다르면 결과도 달라서, 묶음마다 따로 두고 단추로 바꿔 본다. 이름, 커밋, 날짜는 `ref/factor-sets.json`에 있고 첫 묶음이 기본이다.
  - spring-petclinic, 사람이 쓴 테스트: 블랙박스 테스트 35개에서 extract-factors 스킬로 2026-12-29에 뽑았다. API 16개(`PUT /api/pets/{petId}`를 부르는 테스트가 없다). 빠진 값의 기대와 예상은 코드만 읽고 적었고 요청을 보내 확인하지 않았다.
  - spring-petclinic, 자동 생성 테스트: test-dashboard의 `det-45f35ad4-r1` 88개에서 생성기의 결과로 만들었다. API 17개. 2026-11-22 실행에서 81개가 통과했다.
  - bbtg: order-api의 생성 테스트 67개, API 2개. 스크립트로 다시 만든 결과와 테스트, 값, 조합이 모두 같아 한 묶음만 둔다.
- **커버리지맵**: 업무 규칙(코드에서 요청을 거절하거나 오류를 돌려주는 조건)을 테스트가 다른 규칙과 구분해서 확인했을 때만 지키는 것으로 센다. 도메인 그래프, 파급 물결, 우선순위, 직접 채우기가 같은 상태를 쓰고, 직접 채우기에서 더한 규칙은 저장하지 않는다. 도구(business-rule-coverage)의 2026-12-29 결과가 있는 spring-petclinic(47개)과 backend-samples의 order-service 모듈(69개)만 나오고, 나머지 과제는 결과가 없다고 적는다. petclinic의 지키는 8개 중 5개는 도구의 정적 추정이고, `rejectValue`로 화면 입력을 거절하는 9곳은 도구가 세지 않아 빠져 있다. 규칙이 속한 도메인은 도구의 짐작이고 한글 이름은 손으로 붙였다. 예시 값은 쓰지 않는다.
- **트리맵 크기**: 빈 줄을 뺀 코드 줄 수. 아주 작은 과제는 누를 수 있게 키웠다.

## 실제 값과 예시 값

기본 화면의 값은 모두 실제 값이다. 과제 상세의 "빈 칸을 예시 값으로 채워 보기"를 켰을 때, 그리고 팩터가 없는 API에서 예시 단추를 눌렀을 때만 지어낸 값이 나오고 빗금과 "예시"가 붙는다(`site/sample.js`). 첫 페이지와 트리맵의 상태에는 쓰지 않는다.

기록이 없어 비어 있는 것: 2026-11-21 뒤의 Sonar Overall 값과 그때 모으지 않은 11개(tainted-spring-*)의 Overall 값, PR에서 분석한 적이 없는 과제의 New code, 대부분 과제의 라인·브랜치 커버리지, spring-petclinic과 bbtg를 뺀 과제의 팩터.

실행 리포트가 없는 값:

| 과제 | 값 | 까닭 |
|---|---|---|
| tainted-spring-* 서비스 8개 | 2026-06의 API test 건수와 라인 커버리지 | 로컬에서 돌린 결과가 README에만 적혀 있다. 2026-12-27부터는 CI가 생성 테스트를 돌려 실행 링크가 있다 |
| hotspot-analysis | Unit Instruction·Branch 커버리지 | 배지 도구가 Line 대신 Instruction을 재서 Line 값은 없다. CI가 계산하지만 배지 파일에만 남긴다. 실행 화면, 로그, 산출물에는 숫자가 없다. 배지를 올린 실행 12개에만 값을 붙였다 |
| spring-petclinic | 2026-11-21의 E2E 73/80 | 실행 번호는 백서에 있지만 게시 주소가 적혀 있지 않다 |

## 다시 만들기

```bash
bash demo/gen/fetch.sh /tmp/w            # gh로 CI 기록을 모은다(읽기만). 로그는 최근 90일만 남아 있다
# 공개 저장소 34개를 /tmp/repos/<이름>에 clone한다
python3 -I demo/gen/build_data.py /tmp/w /tmp/repos . demo/ref   # site/data.js, site/factors.js
python3 -I demo/gen/cover_map.py /tmp/repos                    # ref/cover-map.json을 확인하고 site/cover-data.js를 만든다
python3 -I demo/gen/factor_sets.py /tmp/repos                  # ref/factor-sets.json과 ref/factor-pages/에서 site/factor-sets.js를 만든다
# 팩터를 다시 뽑았으면(feat/factor-page 브랜치의 pipeline/factor-page.sh petclinic --regenerate)
python3 -I demo/gen/factor_sets.py /tmp/repos --new factor-page/generated
npm i jsdom && node demo/check/check.mjs # 화면 이동, 기간, 검색, 숫자, 링크 확인
```

수집 시각은 `build_data.py`의 `ASOF`에 적혀 있으니 다시 모으면 함께 바꾼다. `fetch.sh`는 손으로 나눠 돌린 명령을 모은 것이라 처음부터 한 번에 돌려 보지는 않았다.

## 확인하지 못한 것

- iPhone과 Chrome. `check/check.mjs`의 항목은 WebKitGTK에서 폭 1280과 390으로 돌려 통과했다(2026-12-29). API 탭의 팩터 조합은 그 뒤에 더했고 jsdom에서만 확인했다.
- `reports.dev-temp-mail.com`, `sonar.dev-temp-mail.com` 링크. 저장소에 적힌 실행 번호, 게시 접두, `site-gen/td/site/layout.py`의 배치로 만들었고 열어 보지는 못했다.
