# test-dashboard

Spring Boot SUT(기본: spring-petclinic fork)를 대상으로 테스트·분석 파이프라인을 실행하고, 결과를 정적 대시보드(S3 + CloudFront)에 게시하는 PoC다. 대시보드 첫 화면에는 `dashboard.yaml`에 등록한 과제(GitHub 저장소)가 한 줄씩 나오고, 과제마다 GitHub CI와 SonarQube 값으로 정한 상태(위험, 주의, 측정 없음, 양호)가 붙는다. 파이프라인은 다음을 한 번에 실행한다.

- 기존 블랙박스 IT 실행과 테스트별 커버리지 수집
- bbtg 정적 분석, jQAssistant 온톨로지, LLM으로 보강한 OWL 온톨로지
- 세 가지 입력 조건(arm)으로 BDD E2E 테스트 생성과 실행
- hotspot, TIA, SonarQube 리포트
- arm 비교 판정과 게시
- det 조합 시각화(`compare/det.html`): 조건식에서 나온 팩터·클래스, 케이스와 통과 여부, 비어 있는 조합(2-way 히트맵)

## 빠른 시작

사전 요구사항(아래)을 갖춘 뒤 다음 순서로 실행한다.

```bash
# 1. 인프라 식별자 파일을 만든다(gitignore 대상, 값은 커밋하지 않는다)
cp infra/local.env.example infra/local.env   # 실제 값으로 채운다

# 2. 정적 호스팅(S3 + CloudFront + ACM + Route53 reports 레코드)을 만든다. 처음 한 번만 실행한다.
infra/static/apply.sh

# 3. 파이프라인 전체를 실행하고 사이트에 게시한다
pipeline/run-all.sh petclinic
```

시작할 때 `run-all: runId=<runId> sut=petclinic commit=<7자리>`, 끝날 때 `run-all: finished runId=<runId> exit=<종료 코드>`가 표준 오류로 나온다. 표준 출력에는 마지막에 runId 한 줄만 나오므로 스크립트에서는 `RUN_ID=$(pipeline/run-all.sh petclinic | tail -1)`처럼 받는다. 결과는 로컬 `work/runs/<runId>/`(단계별 산출물은 아래 "단계" 표의 경로)와 `https://reports.<domain>/`(S3 + CloudFront)에서 볼 수 있다(`<domain>`은 `infra/local.env`의 `TD_DOMAIN`).

### dash 사이트(사용 중단)

2026-11-29부터 파이프라인(S13, `publish-index.sh`)은 Lightsail 서버의 `https://dash.<domain>/`에 게시하지 않고, dash 사이트를 정리하러 서버에 접속하지도 않는다. 같은 서버의 SonarQube는 계속 쓴다: S11과, 게시 중 과제 수집(Sonar 토큰 발급·회수)은 지금처럼 SSH로 서버에 접속한다. 그래서 `TD_LIGHTSAIL_IP`와 `TD_SSH_KEY_PATH`는 계속 필요하다.

- dash 사이트, Caddy 설정, 서버의 `/srv/dashboard`, Route53 `dash` 레코드는 지우지 않고 그대로 두었다. dash 사이트는 마지막 게시 상태로 고정돼 더 갱신되지 않는다.
- 그래서 dash 사이트에는 마지막 게시 때 있던 내용이 그대로 남는다. 그 뒤 `dashboard.yaml`에서 빼거나 비공개가 된 과제도 dash에서는 계속 보인다(reports 사이트에서는 지워진다). 이전에는 게시기가 dash에서도 그 과제 디렉터리를 지웠지만, 지금은 dash 정리를 하지 않는다.
- dash 사이트를 없애려면 `infra/lightsail/teardown.sh`를 실행한다. Caddyfile과 compose를 dash 추가 전 백업으로 되돌리고 Caddy만 다시 만든 뒤(SonarQube 앞단이 몇 초 끊긴다) Route53 `dash` 레코드를 지운다. 서버의 `/srv/dashboard` 디렉터리는 남긴다. `infra/lightsail/apply.sh`(dash 사이트를 만드는 도구)도 저장소에 남아 있지만 파이프라인은 쓰지 않는다.

운영 사이트에 올리지 않고 확인하려면 `TD_SITE_PREFIX`를 준다. 이때도 게시는 한다. 다만 S3 `_test/<prefix>` 아래에 올리고, 운영 첫 화면의 과제 목록에는 넣지 않는다. 접두를 준 실행은 `dashboard.yaml`을 읽지 않는다. 등록된 과제가 없는 것으로 보고, run이 있는 SUT를 SUT 이름의 과제로 그린다(`TD_DASHBOARD_CONFIG`로 설정 파일을 넘기면 그 파일을 쓴다. 그 파일의 `sut`가 가리키는 `sut.yaml`은 `TD_DASHBOARD_SUTS_DIR`에서 찾고, 지정하지 않으면 저장소의 `suts/`에서 찾는다). `/`처럼 구간이 없는 접두는 운영 루트로 보고 `dashboard.yaml`을 읽는다. 아예 게시하지 않으려면 `--only`로 S13을 뺀다.

```bash
TD_SITE_PREFIX=_test/my-try/ pipeline/run-all.sh petclinic          # _test/my-try/ 아래에 게시(운영 집계에서 빠진다)
pipeline/run-all.sh petclinic --only S00,S01,S08                      # 지정한 단계만 실행(나머지는 skipped, 게시 없음)
```

### 걸리는 시간

다음은 2026-11-29에 petclinic을 `--arms base,jqa,owl,det`, 스냅샷 재사용으로 새 작업 디렉터리에서 돌린 실측이다.

| 구간 | 실측 | 비고 |
|---|---|---|
| S00~S12 | 약 11분 | 가장 긴 단계는 S07(E2E 실행, 5분)과 S10(TIA, 3분) |
| S13 게시 | 약 86분 → 약 5분 | 86분은 미러 범위를 좁히기 전(버킷 전체 약 1GB를 받았다). 5분(310초)은 범위를 좁힌 뒤 새 `_test/` 접두에 게시한 실측(2026-11-29, 기본 arm): run 업로드 2,901개 149초, 미러 동기화 133초(방금 올린 그 run 2,902개를 다시 받았다), 나머지는 인덱스·무효화·호스팅 측정이다 |

- S13은 인덱스를 다시 만들기 전에 게시 접두 범위만 `work/site-mirror`로 맞춘다. 범위는 그 접두 아래 전체(운영 게시는 `_test/` 아래를 뺀 전체)와 각 테스트 접두의 `suts.json`(테스트 실행 기록 목록용)이다. 그래서 미러가 비어 있는 첫 게시는 그 접두에 쌓인 게시량에 비례해 걸린다. 새 `_test/` 접두는 거의 받을 것이 없고, 운영 게시는 운영 run이 쌓인 만큼 받는다. 미러가 채워진 뒤의 게시는 바뀐 파일만 받는다.
- S13은 진행 상황을 표준 오류에 `[td] 게시: ` 줄로 낸다(run 업로드 시작·끝과 개수, 미러 동기화 시작·끝과 받은·그대로 둔·지운 파일 수, 인덱스 업로드 파일 수, CloudFront 무효화 경로 수). 200개가 넘는 업로드·다운로드는 200개마다 한 줄씩 더 낸다.
- 이미 미러가 있는 다른 checkout이 있으면 새 작업 디렉터리에서 심볼릭 링크로 같이 쓸 수 있다: `mkdir -p work && ln -s <기존 checkout>/work/site-mirror work/site-mirror`. 게시 잠금은 링크를 따라간 실제 위치 옆에 두므로 두 checkout의 게시가 서로를 기다린다.
- 게시 없이 결과만 보려면 S13을 뺀다: `pipeline/run-all.sh petclinic --arms base,jqa,owl,det --only S00,S01,S02,S03,S04,S05,S06,S07,S08,S09,S10,S11,S12`. det 화면은 `work/runs/<runId>/S12/compare/det.html`을 브라우저로 연다.
- 저장소에 스냅샷이 없는 SUT를 처음 돌리거나 `--regenerate`를 주면 S05·S06이 `claude`를 부른다. 기본 설정(arm 3개 × 반복 3)에서 S06 호출이 9회이고, petclinic에서 약 1M 토큰을 썼다. 시간도 그만큼 늘어난다.

`--style`은 생성 테스트의 형식이다. 지금은 `cucumber`(기본값)만 지원한다. `--style junit`은 REQ-030이 연기돼 바로 오류로 끝난다.

### 실행 멈추기

- 앞에서 실행 중이면 Ctrl-C를 한 번 누른다. 현재 단계의 자식 프로세스를 끝내고 컨테이너 정리(`docker compose down -v`)와 Sonar 토큰 폐기를 마친 뒤 종료한다. 정리 중에 다시 누른 Ctrl-C는 무시된다.
- 백그라운드로 띄웠다면 프로세스 그룹 전체에 TERM을 보낸다: `kill -TERM -- -<pgid>`. `<pgid>`는 `ps -o pgid= -p <run-all의 pid>`로 찾는다. 백그라운드로 띄울 때 `pipeline/run-all.sh petclinic > run.log 2>&1 & echo $!`처럼 pid를 바로 적어 두면 편하다. `pgrep -f pipeline/run-all.sh`로 찾으면 그 명령을 감싼 셸 자신도 걸려 완료 대기가 끝나지 않을 수 있다. run-all의 pid 하나에만 TERM을 보내면 bash가 현재 단계 명령이 끝날 때까지 기다린 뒤에야 정리를 시작한다.

한 번에 하나의 run만 실행한다고 가정한다(게시 잠금은 있지만 컨테이너 포트와 `work/` 아래 공유 파일은 동시 실행을 고려하지 않았다). 실행이 끝난 뒤 남은 컨테이너가 없는지 확인하려면 다음을 실행한다. 출력이 헤더 한 줄뿐이면 정상이다.

```bash
docker ps -a --filter label=test-run
```

## 결정적 생성(det arm)과 조합 시각화

LLM을 부르지 않고 bbtg 조건식과 jQA 그래프에서 얻은 값만으로 테스트 케이스를 만들고, 그 조합을 한 화면에서 따라가려면 `det` arm을 함께 돌린다.

```bash
TD_SITE_PREFIX=_test/det-try/ pipeline/run-all.sh petclinic --arms base,jqa,owl,det                 # 기본: 2-way pairwise
TD_SITE_PREFIX=_test/det-try3/ pipeline/run-all.sh petclinic --arms base,jqa,owl,det --det-pairwise-order 3   # 3-way
```

- 처음 det를 돌릴 때 S00이 고정 커밋의 PICT를 소스에서 빌드한다(`clang++`, `make` 필요, 몇 초). 빌드에 실패해도 run은 계속되고 det는 pairwise 없이 `degraded`로 끝난다.
- LLM arm은 같은 입력이면 저장소의 스냅샷(`e2e/generated/<sut>/<arm>/`)을 다시 쓴다. det는 매번 코드로 다시 계산하지만 같은 입력이면 결과가 바이트 단위로 같다.

결과는 run 페이지의 "arm 비교 판정"(`compare/compare.html`)과 "det 조합 시각화"(`compare/det.html`)에 있다.

### `det.html` 읽는 법

| 영역 | 보여 주는 것 | 읽는 법 |
|---|---|---|
| 요약 | 엔드포인트·필드·클래스 수, 덮인 클래스, 2-way 쌍 덮임, 모델 밖 케이스 수 | "덮인 쌍 / 전체 쌍"이 조합 관점의 덮음률이다 |
| 추적 그래프 | 출처(bbtg가 코드에서 뽑은 조건식, 그래프 노드) → 필드 클래스 → 케이스 | 엔드포인트를 고르고 노드를 누르면 오른쪽에 조건식 원문, 기대 상태, 관측 상태가 나온다. 점선 노드는 생성 불가 슬롯이다 |
| 클래스 격자 | 필드(행) × 클래스(칸). 클래스는 "유효" 1개와 조건식에서 나온 위반·분기·count 클래스다 | 기호: ✓ 통과 케이스가 덮음, ✗ 실패 케이스만 덮음, ○ 실행 안 된 케이스만 덮음, ⊘ 생성 불가 슬롯만 있음(사유 표시), · 비어 있음 |
| 2-way 히트맵 | 필드 쌍마다 클래스 조합을 동시에 가진 케이스 수 | 0인 칸이 아직 시험하지 않은 조합이다. 위반×위반 칸은 마스킹(첫 위반에서 거부) 때문에 일부러 만들지 않는다 |
| 모델 밖 케이스 | 인증, 없는 id, 빈 본문, 필터 결과 없음처럼 필드 클래스 조합(모델)으로 나타낼 수 없는 케이스 | 격자·히트맵 집계에는 들어가지 않는다 |
| 생성 불가 목록 | 조건식은 찾았지만 요청 값으로 만들 수 없었던 케이스 자리(슬롯)와 사유(상태 전이 미상, 피연산자 미해결 등) | 다음에 보강할 입력이 무엇인지 알려 준다 |

클래스 종류:

- **유효**: 어떤 조건식도 위반하지 않는 값. 필드마다 1개다.
- **위반**: 조건식 하나를 어기는 값(예: `roomNumber < 100`). 오류 응답을 기대한다.
- **분기**: 오류는 아니지만 코드 경로를 바꾸는 값(예: 조건식 `"WELCOME10".equals(req.promoCode())`에서 나온 `body.promoCode == "WELCOME10"`).
- **count**: 값 자체가 아니라 먼저 저장된 레코드 수에 걸린 조건이다. 예를 들어 petclinic의 `POST /api/reservations`에는 `repository.countByRoomNumberAndStatus(req.roomNumber(), ReservationStatus.CONFIRMED) >= ROOM_CAPACITY`(같은 방의 확정 예약이 정원 2건 이상이면 409)가 있다. 이 클래스를 덮으려면 같은 방 예약을 정원만큼 미리 만들어야 한다. det가 그 선행 데이터를 만들 수 없으면 count 클래스는 비어 있다.
- **raw**, **contradicted**: 조건식을 값으로 바꾸지 못한 클래스(raw)와, 조건식끼리 서로 모순돼 만들 수 없는 클래스(contradicted)다. 격자에는 나오지만 케이스로는 덮이지 않는다.

히트맵의 0을 읽는 법:

- 한쪽이 위반 클래스인 칸의 0은 설계상 비운 칸이다. 위반 케이스는 위반을 하나만 넣고 나머지 필드는 유효 값으로 둔다. 위반을 둘 넣으면 첫 위반에서 거부돼 둘째를 시험할 수 없기 때문이다(마스킹).
- 그 밖의 0은 실제로 실행하지 않은 조합이다. 2026-11-29 실측에서 `POST /api/reservations`의 0인 칸 182개는 위반×위반 126, 위반×count 15, 위반×분기 30으로 171개가 설계상 빈칸이었다. 나머지 11개(유효×count 9, 분기×count 2)는 모두 `roomNumber` count 클래스를 덮는 케이스가 없다는 한 가지 원인이었다.
- 히트맵은 접힌 `<details>` 안에 있다. 펼쳐야 칸 값이 보인다.

#### `det-viz.json`에서 숫자 꺼내기

원본 데이터는 같은 디렉터리의 `det-viz.json`이다. 화면 대신 숫자만 필요하면 다음 키를 본다.

| 키 | 내용 |
|---|---|
| `aggregates.summary` | 요약 띠의 숫자(엔드포인트·필드·클래스 수, `classesCovered`, `pairsCovered`/`pairsTotal`, 모델 밖 사유별 수) |
| `factors.cases.<caseId>.rule` | 케이스를 만든 규칙(`pairwise`, `violation`, `valid-boundary`, `auth` 등) |
| `caseResults.<caseId>.status` | 실행 결과(`passed`, `failed` 등)와 `observed`(관측 상태 코드) |
| `factors.unresolved[].reason` | 생성 불가 슬롯의 사유 |
| `factors.sources.<sourceId>.condition` | 클래스가 나온 조건식 원문 |

```bash
J=work/runs/<runId>/S12/compare/det-viz.json
jq '. as $d | [$d.factors.cases | to_entries[] | select(.value.rule == "pairwise") | .key]
    | {pairwise: length, passed: (map(select($d.caseResults[.].status == "passed")) | length)}' "$J"   # pairwise 케이스 수와 통과 수
jq '.factors.unresolved | group_by(.reason) | map({reason: .[0].reason, n: length}) | sort_by(-.n)' "$J"   # 생성 불가 사유 빈도
```

pairwise 케이스 수는 `det.html` 요약 띠에는 없다. 비교 화면(`compare.html`)의 det 결과 표는 케이스가 아니라 상호작용 단위("실현 가능 상호작용 X개 중 Y개 커버")로 보여 준다.

### pairwise 결과를 읽을 때

- pairwise 케이스(규칙 `pairwise`)는 유효한 후보 값끼리만 조합한다. 위반 클래스는 기존처럼 한 케이스에 하나만 넣는다.
- 비교 화면의 det 결과 표에 "pairwise N-way 상호작용 커버(covered/feasible)" 행과 "실현 가능 상호작용 X개 중 Y개 커버" 문장이 나온다. 실현 가능 상호작용은 오류 조건을 피하면서 실제로 만들 수 있는 값 조합만 센 것이다.
- 분기가 필드별 단일 조건으로 이루어진 SUT에서는 pairwise를 더해도 라인·브랜치 커버리지가 그대로일 수 있다(petclinic에서 0.00%p). 이때 pairwise가 주는 것은 커버리지가 아니라 "모든 유효 조합 쌍이 한 번은 실행된다"는 보장이다. 자세한 해석은 백서(`docs/whitepaper/2026-11-21-test-dashboard-poc-whitepaper.md`) 9.7절에 있다.

### 같은 작업 디렉터리에서 동시에 돌리지 않는다

`pipeline/run-all.sh`와 전체 수용 테스트(`pytest tests/acceptance`)를 같은 저장소 디렉터리에서 동시에 돌리지 않는다. 둘이 `work/tools`의 도구와 SUT 작업 디렉터리를 함께 써서 bbtg 출력이 깨질 수 있고, 그러면 LLM arm의 입력 해시가 바뀌어 스냅샷 대신 Claude 생성이 다시 일어난다.

## 팩터 조합 페이지

테스트가 어떤 입력을 써 봤고 무엇을 안 써 봤는지 보여 주는 페이지다. "조합 보기" 탭에 노선도, 관문, 꽃잎이 있고, 다음 탭은 늘 "직접 조합"이다. det 화면(`det.html`)은 생성한 케이스를 보여 주고, 이 페이지는 이미 있는 테스트를 거꾸로 읽은 결과를 보여 준다.

```bash
pipeline/factor-page.sh petclinic                 # work/factor-page/petclinic/index.html
pipeline/factor-page.sh petclinic --regenerate    # claude가 extract-factors 스킬을 다시 돌린다
```

| 단계 | 누가 | 하는 일 |
|---|---|---|
| 읽기 | claude | [quality-skills](https://github.com/baekchangjoon/quality-skills)의 `extract-factors` 스킬로 `factors.md`(보고서)와 `factors.json`(화면용 데이터)을 쓴다 |
| 검사 | 스크립트 | 규격, 서로 어긋난 값, 근거 줄이 실제로 있는지, 범위의 테스트를 빠뜨리지 않았는지 본다. 떨어지면 claude에게 문제를 주고 2번까지 고치게 한다 |
| 저장 | 스크립트 | `factor-page/generated/<sut>/`에 남긴다. SUT 커밋이 같으면 다음부터 claude를 부르지 않는다 |
| 그리기 | 스크립트 | 개수, 조합, 멈춘 곳을 계산해 HTML 파일 하나를 만든다. 같은 데이터면 같은 페이지다 |

- **읽기 단계는 claude가 이 PC에서 명령을 직접 실행한다.** 스킬이 SUT를 빌드해 띄우고 요청을 보내 보기 때문이다. 믿을 수 있는 SUT에만 쓴다. `--read-only`를 주면 셸을 주지 않고 코드만 읽는다. 이때는 `결함 의심`과 `보강 추천` 판정이 나오지 않는다.
- **검사가 보지 못하는 것**: 팩터를 제대로 뽑았는지, 판정이 맞는지. 근거 줄은 있는지만 보고 뜻은 보지 않는다. 다시 돌리면 결과가 달라질 수 있다.
- 범위는 `suts/<sut>/expected-tests.yaml`의 테스트 클래스다. 다르게 하려면 `--tests 'src/test/java/**/*IT.java'`를 준다(여러 번 쓸 수 있다). 다른 SUT는 `suts/<name>/sut.yaml`과 이 둘 가운데 하나가 있으면 된다.
- 대화형 claude로 직접 돌리려면 `--workspace <폴더>`로 작업 폴더를 만들고, 끝난 뒤 `--data <폴더>/out`을 준다.
- `--back <주소>`를 주면 왼쪽 위에 "뒤로"가 생긴다. 저장소가 공개이면 테스트 이름과 근거가 그 커밋의 줄을 연다.
- 이 명령은 게시하지 않는다. 대시보드의 과제 페이지에서 이어지지도 않는다.

## 대시보드 과제와 화면

### 사이트 구성

| 주소 | 내용 |
|---|---|
| `index.html` | 첫 화면. 과제 표, 상태별 개수, 판정 규칙 각주, "테스트 실행 기록"(`_test/index.html`) 링크 |
| `projects.json` | 과제 목록과 상태 판정 결과(첫 화면과 같은 데이터) |
| `projects/<과제>/index.html` | 과제 페이지. 한눈에, 추이, 테스트, 커버리지, 위험 지점, 코드 품질, 생성 실험, 실행 이력 탭 |
| `suts/<sut>/index.html` | 그 SUT와 이어진 과제 페이지로 보내는 안내 페이지 |
| `suts/<sut>/runs/<runId>/index.html` | run 페이지와 그 run의 리포트 |

### 글자 링크

화면의 이름과 수치는 근거가 있는 곳을 연다: 대시보드 안의 그 항목, 없으면 커밋·파일과 줄·CI 실행·SonarQube. 자물쇠가 붙은 링크는 SonarQube라서 로그인이 필요하다. 어떤 글자가 어디를 여는지는 `docs/superpowers/specs/2026-12-28-dashboard-links-inventory.md`에 있다.

- 커밋과 파일 링크는 로그인 없이 읽히는 저장소에만 만든다. 파이프라인은 시작할 때 SUT 저장소가 공개인지 확인해 `run.json`의 `repository`에 주소를 남긴다.
- 게시된 run은 바뀌지 않으므로, 실행 페이지와 그 아래 리포트의 링크는 다음 파이프라인 실행부터 보인다.

### `dashboard.yaml`로 과제 등록하기

과제는 저장소 루트의 `dashboard.yaml`에 직접 적는다. GitHub 계정의 저장소를 자동으로 읽어 오지 않는다.

```yaml
projects:
  - name: spring-petclinic
    repo: baekchangjoon/spring-petclinic
    sut: petclinic            # 파이프라인을 돌리는 과제만 적는다. suts/petclinic/sut.yaml이 있어야 한다
  - name: VcsStatistics
    repo: baekchangjoon/VcsStatistics
    sonarKey: vcsstatistics   # SonarQube 프로젝트 키가 저장소 이름과 다를 때만 적는다
```

- `name`은 영문자, 숫자, `.`, `_`, `-`만 쓰고, 대소문자를 무시하고 겹치지 않아야 한다. `repo`도 겹치지 않아야 한다.
- 공개 저장소만 화면에 나온다. 비공개이거나 찾을 수 없는 저장소는 수집에서 빠지고, 이미 게시된 그 과제의 파일은 다음 게시에서 지워진다.
- 등록하지 않은 SUT라도 완료된 run이 있으면 SUT 이름의 과제로 나온다. 이 이름이 등록한 과제 이름과 겹치면 설정 오류다.

### CI 테스트 결과 가져오기

과제의 CI(GitHub Actions, GitLab CI)가 올린 결과 파일을 받아 과제 페이지 "한눈에" 탭의 "CI 테스트 결과" 카드에 통과 수, Line, Branch, 출처를 보여 준다. 상태 판정에는 쓰지 않는다. 대상 저장소의 CI가 아래 이름으로 묶음을 올리면 설정에 더 적을 것이 없다(`<종류>`는 `unit`, `api`, `e2e`).

| 묶음 이름 | 파일 |
|---|---|
| `junit-<종류>` 또는 `junit-<종류>-<구분>` | JUnit XML, 닷넷은 TRX |
| `coverage-<종류>` 또는 `coverage-<종류>-<구분>` | JaCoCo XML 또는 Cobertura XML. 같은 실행의 테스트 결과가 있을 때만 읽는다 |

이름이 다르면 과제에 `collect.files`를 적는다(`schema: 2`에서만 쓴다). 값은 글롭이고, `/`가 없으면 파일 이름에 맞춘다.

```yaml
schema: 2
defaults:
  collect: {staleAfterDays: 14}        # 이보다 오래된 결과는 흐리게 그린다(기본 14)
projects:
  - name: hotspot-analysis
    repo: baekchangjoon/hotspot-analysis
    collect:
      files:
        unit: {artifact: "test-results-[0-9]*", junit: "*.xml"}      # jacoco, cobertura, exclude도 적을 수 있다
```

- 종류마다 기본 브랜치에서 가장 최근에 끝난 실행을 성공과 실패에 상관없이 읽는다. 그 실행에 파일이 없으면 지난 성공으로 돌아가지 않고 "결과 없이 실패"나 "결과 파일 없음"으로 적는다.
- 여러 환경(JDK 버전 등)에서 돈 같은 테스트는 한 번만 세고, 하나라도 실패하면 실패다.
- 결과는 `projects/<과제>/results/<종류>/<실행 번호>.json`에 남는다. GitHub의 산출물 보관 기간이 지나도 남고, 같은 실행은 다시 받지 않는다.
- 통과 수, Line, Branch를 누르면 상세 페이지(`results/<종류>/<실행 번호>.html`)가 열린다. 실패 메시지, 테스트 목록, 파일별 커버리지와 안 지나간 줄 번호가 있다. 대시보드와 같은 곳에 올라가므로 CI에 로그인하지 않아도 열린다. 실패 메시지는 공개 사이트에 나온다. 토큰처럼 보이는 글은 가리지만 모든 비밀값을 알아보지는 못한다.
- `collect.order`의 `direct`(직접 실행)는 이름만 정해 두었다. 과제가 쓰면 "아직 지원하지 않는다"는 설정 오류가 난다.

GitLab에 있는 과제는 서버를 `hosts`에 적고 과제의 `host`로 고른다. GitHub 과제와 같은 표에 나오고, CI 성공 여부도 GitLab 파이프라인으로 판정한다.

```yaml
schema: 2
hosts:
  lab: {type: gitlab, url: https://gitlab.example.com}      # 공개 프로젝트만 읽으므로 토큰 없이도 된다
projects:
  - {name: my-service, repo: group/subgroup/my-service, host: lab}
```

- 작업 이름이 `unit-test`, `api-test`, `e2e-test`로 시작하면 설정에 더 적을 것이 없다. 이름이 다르면 `artifact` 대신 `job`을 적는다: `unit: {job: verify, junit: "target/surefire-reports/*.xml"}`.
- 작업은 결과 XML을 `artifacts.paths`에도 올리고 `when: always`로 둔다. `reports: junit`에만 올리면 건수만 읽힌다.
- 공개(Public)가 아닌 프로젝트는 비공개 GitHub 저장소처럼 사이트에 나오지 않는다.
- 토큰을 쓰려면 서버에 `tokenEnv: TD_GITLAB_TOKEN`처럼 환경 변수 이름만 적는다(`read_api` 범위). 변수가 비어 있으면 그 서버의 과제는 "미확인"이 된다.

설정이 틀리면 인덱스를 만들지 않고 어디가 왜 틀렸는지 낸다. 게시하기 전에 빈 디렉터리에 그려 보면 설정을 확인할 수 있다(수집 스냅숏이 없으므로 과제 표는 비어 있다).

```bash
uv run --project site-gen python -m td.site.index "$(mktemp -d)" --config dashboard.yaml   # 틀리면 종료 코드 2와 틀린 위치
```

### 상태 규칙과 탭·열 바꾸기

`dashboard.yaml`의 `status`, `home`, `project` 절이 화면을 정한다. 세 절은 생략할 수 있고, 생략한 절은 기본값(설계 문서 §6.2의 예시, 지금 저장소의 `dashboard.yaml`과 같은 값)을 쓴다. 절을 적으면 그 절 전체를 적은 내용으로 바꾼다(절 안의 일부 키만 덮어쓰지 않는다).

- `status.rules`: 규칙 하나는 `{level, when, reason}`이다. `when`은 `{metric, op, value}` 하나이거나 `{all: [...]}`(모두 참)이고, `op`는 `eq, ne, lt, le, gt, ge` 가운데 하나다. 걸린 규칙 가운데 `status.order`에서 가장 앞선 수준이 그 과제의 상태가 된다. 규칙이 쓰는 값이 없으면 그 규칙은 걸리지 않는다.
- `status.none.allMissing`: 여기 적은 값이 모두 없으면 그 과제는 "측정 없음"이다.
- `home.columns`, `home.summary`: 첫 화면의 열과 위쪽 요약 칸. 적은 순서대로 나오고, 빼면 화면에서 빠진다.
- `project.tabs`, `project.trend`, `project.headline`: 과제 페이지의 탭, 추이 차트에 그릴 값, 상태가 "양호"일 때 쓰는 결론 문장.

규칙과 열에 쓸 수 있는 값의 이름(`ci.successRate`, `sonar.gate`, `tests.passRate` 등)은 설계 문서 `docs/superpowers/specs/2026-11-22-dashboard-ui-design.md` §6.2의 지표 카탈로그에 있다. 카탈로그에 없는 이름을 쓰면 설정 오류다. 열이나 탭의 종류를 새로 만드는 것은 코드를 바꿔야 한다.

### run 없이 과제 목록 갱신하기

```bash
pipeline/publish-index.sh
```

파이프라인 run 없이 과제 수집과 인덱스(첫 화면, `projects.json`, 과제 페이지, SUT 안내 페이지)만 다시 만들어 S3에 올린다. 설정에서 빠졌거나 공개가 아닌 과제의 `projects/<과제>/`는 S3에서 지운다(고정된 dash 사이트에서는 지우지 않는다). 결과(상태, 사유, 호스트별 결과)는 `publish-log/index.json`에 남는다. 종료 코드는 상태가 `failed`일 때만 1이다. 수집 문제와 CloudFront 실패는 `degraded`이고 종료 코드는 0이다.

- 파이프라인을 돌리지 않는 과제의 값은 이 명령(또는 S13)을 돌릴 때만 새로 읽힌다.
- `dashboard.yaml`을 고쳤거나 화면 코드(`site-gen/td/site/`)만 바꾼 뒤에도 이 명령으로 다시 게시한다. 게시된 run 디렉터리는 바꿀 수 없어서, 화면 코드를 바꾼 뒤 옛 run을 `S13-publish.sh`로 다시 올리면 run 페이지 내용이 달라져 게시가 거부된다(`ContentConflict`).
- `TD_SITE_PREFIX`를 주면 그 접두 아래만 갱신한다.

### 수집이 쓰는 것

게시(S13과 `publish-index.sh`)는 인덱스를 만들기 전에 `pipeline/collect.sh`로 과제마다 GitHub와 SonarQube 값을 읽어 `projects/<과제>/snapshots/<날짜>.json`에 남긴다.

- GitHub: `gh api`로 저장소 정보, 기본 브랜치의 최근 Actions 실행 30개, 최신 커밋의 검사 결과를 읽는다. `gh auth login`이 되어 있어야 한다.
- SonarQube: S11과 같은 방식으로 Lightsail 서버에 SSH로 들어가 Sonar DB에 2시간짜리 임시 토큰(`td-collect-<시각>-<난수>`)을 넣고, 수집이 끝나면 지운다. `infra/local.env`의 `TD_LIGHTSAIL_IP`와 `TD_SSH_KEY_PATH`가 필요하다. 토큰을 지우지 못하면 경고를 내고 수집은 `degraded`가 된다(토큰은 2시간 뒤 만료된다). Sonar를 읽을 과제가 없으면 토큰을 만들지 않는다.
- SUT와 이어진 과제에 완료된 run이 있으면 그 과제의 Sonar 값은 수집하지 않고 최신 run의 S11 결과를 쓴다.
- 읽지 못한 값은 0으로 채우지 않고 화면에 "측정 없음"과 사유로 나온다. 수집 전체가 5분을 넘으면 남은 과제는 읽지 않는다(`TD_COLLECT_BUDGET_SEC`로 초 단위로 바꿀 수 있다). 수집에 문제가 있어도 인덱스는 있는 스냅숏으로 다시 만들어 게시하고, 게시 상태는 `degraded`다.

### 옛 run 페이지

이미 게시된 run 디렉터리는 바뀌지 않으므로, 화면 재설계 전에 게시된 run의 페이지와 리포트는 옛 모양 그대로 남는다(옛 스타일 `static/site.css`를 계속 쓴다). 새로 게시하는 run부터 새 모양이다. 옛 run 페이지의 SUT 링크는 `suts/<sut>/index.html`을 거쳐 지금의 과제 페이지로 이어진다.

### 두 게시를 동시에 돌리지 않는다

S13과 `publish-index.sh`는 같은 접두에서 같은 게시 잠금을 잡는다. 하나가 도는 동안 다른 게시를 시작하면 기다리지 않고 잠금 정보(attemptId, 소유자, 획득 시각)와 함께 실패한다. 앞 게시가 비정상으로 끝나 잠금이 남았다면, 출력된 안내대로 `--force-unlock <attemptId>`로 푼다.

## 사전 요구사항

| 항목 | 용도 |
|---|---|
| macOS, Docker | SUT 컨테이너 실행(S01, S07, S10) |
| JDK 17과 JDK 21(`/usr/libexec/java_home -v 17`, `-v 21`로 찾는다) | SUT 빌드·실행은 17, hotspot-analysis는 21 |
| Python 3.12, [uv](https://docs.astral.sh/uv/) | `site-gen`(파이프라인 Python 모듈), bbtg 전용 venv |
| `jq`, `git`, `ssh` | 단계 스크립트, S11·수집의 Sonar 토큰 관리(`ssh`). `rsync`는 2026-11-29부터 쓰지 않는다 |
| Terraform | `infra/static/apply.sh` |
| AWS 자격 증명(boto3가 읽는 기본 자격) | S3 업로드, CloudFront 무효화, Route53 조회 |
| `gh` CLI 로그인(`gh auth login`) | 게시할 때 과제의 GitHub 값(Actions, 검사 결과)을 읽는다. 파이프라인 실행(S00~S12)에는 필요 없다 |
| Xcode Command Line Tools(`clang++`, `make`) | det arm을 요청할 때만 필요하다. S00이 고정한 PICT를 빌드한다 |
| `claude` CLI 로그인 | S05·S06 생성(`pipeline/config.yaml`의 `llm.model`, `TD_LLM_MODEL`로 바꿀 수 있다) |
| Lightsail 서버 SSH 키(`TD_SSH_KEY_PATH`) | Sonar 토큰 관리(S11, 게시할 때의 수집). 게시 자체에는 쓰지 않는다 |

`aws` CLI는 쓰지 않는다. 모든 AWS 호출은 boto3로 한다.

### `infra/local.env` 키

`infra/local.env.example`을 복사해 채운다. 값은 커밋하지 않는다.

| 키 | 쓰는 곳 | 없으면 |
|---|---|---|
| `TD_DOMAIN` | 정적 호스팅 설정, S11 Sonar 주소, S13 호스팅 측정 | `infra/static/apply.sh`가 실패하고, S11은 사전 점검에서 실패한다. S13은 게시는 하지만 호스팅 측정이 실패해 `degraded`로 끝난다 |
| `TD_LIGHTSAIL_IP`, `TD_SSH_KEY_PATH` | SonarQube 서버 접속(S11 Sonar 토큰, 게시할 때 수집의 Sonar 토큰). 사용 중단한 `infra/lightsail/*.sh`도 쓴다 | S11은 Sonar 토큰을 받지 못해 실패하고, 수집은 Sonar 값을 읽지 못해 `degraded`가 된다. S13 게시 자체는 이 키를 쓰지 않는다 |
| `TD_AWS_ACCOUNT_ID` | `infra/static/apply.sh`(Terraform) | 정적 호스팅을 만들 수 없다 |
| `TD_SUT_USER`, `TD_SUT_PASS` | SUT 로그인 계정. `suts/petclinic/sut.yaml`의 `auth.user_env`/`pass_env`가 이 이름을 가리키고, S07이 생성 테스트에 넘긴다(`claude` 호출 환경에서는 지운다) | S07이 시나리오를 실행하기 전에 "인증 정보를 읽지 못했다"로 실패한다 |
| `TD_IAM_USER` | 게시물에서 이 값을 가리는 데만 쓴다 | 가림 대상에서 빠진다 |

`TD_AWS_ACCOUNT_ID`, `TD_IAM_USER`, `TD_LIGHTSAIL_IP`, `TD_SSH_KEY_PATH` 값은 게시 전에 산출물에서 `<redacted>`로 바뀐다. `TD_DOMAIN`은 공개 주소라 가리지 않는다.

### 외부 도구 고정

S00은 `tools.pin.yaml`에 고정한 버전·커밋으로 도구를 받는다. bbtg(`baekchangjoon/bbtg`), TIA, hotspot, PICT(det arm을 요청했을 때만)는 모두 공개 저장소에서 https로 받으므로 별도 권한이 필요 없다. 고정 커밋이 원격에 없거나 내려받기에 실패하면 S00이 실패하고 run 전체가 중단된다(종료 코드 1).

## 단계

| ID | 스크립트 | 하는 일 | 주요 산출물(`work/runs/<runId>/`) |
|---|---|---|---|
| S00 | `S00-prepare.sh` | SUT 전체 clone과 커밋 고정, 도구 받기와 sha256 검증, SUT 빌드, `claude` 플래그 확인 | `tools.lock`, `S00/` |
| S01 | `S01-blackbox.sh` | 기존 블랙박스 IT를 컨테이너 SUT에 실행하고 테스트별 `.exec` 수집 | `S01/blackbox/` |
| S02 | `S02-bbtg.sh` | bbtg 7개 스킬 실행과 산출물 정제 | `S02/bbtg/` |
| S03 | `S03-jqa.sh` | jQAssistant 스캔과 온톨로지 추출 | `S03/ontology-jqa.json` |
| S05 | `S05-owl-build.sh` | 결정적 OWL 골격 + LLM 보강(스냅샷 재사용) | `S05/ontology-owl.ttl`, `owl-gen.json` |
| S04 | `S04-onto-viz.sh` | 온톨로지 HTML(오프라인 동작). S05 뒤에 실행한다 | `S04/` |
| S06 | `S06-bdd-gen.sh` | arm(base, jqa, owl) × 반복(기본 3)으로 Cucumber 시나리오 생성 | `e2e/generated/<sut>/<arm>/<genId>/`, `S06/bdd-gen.json` |
| S07 | `S07-e2e.sh` | 생성한 시나리오를 컨테이너 SUT에 실행 | `S07/<genId>/` |
| S08 | `S08-coverage.sh` | 스위트별 귀속·집계 커버리지와 TC별 화면 | `S08/coverage.html` |
| S09 | `S09-hotspot.sh` | hotspot 리포트 | `S09/hotspot/` |
| S10 | `S10-tia.sh` | TIA(base = first-parent `HEAD~10`) | `S10/tia/tia.html`, `S10/tia.db` |
| S11 | `S11-sonar.sh` | 전용 프로젝트 `spring-petclinic-td` 분석과 결과 export | `S11/sonar/sonar.json`, `S11/sonar/sonar.html` |
| S12 | `S12-compare.sh` | arm 비교 지표와 판정, det 조합 시각화 | `S12/compare/compare.json`, `S12/compare/compare.html`, det를 돌렸으면 `S12/compare/det-viz.json`·`det.html` |
| S13 | `S13-publish.sh` | S3 게시, 과제 수집과 인덱스 재생성, CloudFront 무효화, 호스팅 측정(S3 + CloudFront) | `stages/S13.json` |

단계 상태는 `passed`, `failed`, `degraded`, `skipped` 중 하나이고 `stages/<ID>.json`에 남는다. `run-all.sh`의 종료 코드는 S00이나 S13이 실패하면 1, 다른 단계가 실패하면 2, 실패가 없으면 0이다.

### 주요 옵션

```
pipeline/run-all.sh <sut> [--sut-file F] [--only IDS] [--arms base,jqa,owl[,det]] [--reps 1..9] [--regenerate] [--det-pairwise-order 2|3]
```

- `--arms`: 실행할 arm 목록(기본 `base,jqa,owl`). `det`를 더하면 LLM 없이 bbtg 조건식과 jQA 그래프(보강 질의 `S03/ontology-jqa-ext.json` 포함)만으로 케이스를 펼치는 결정적 arm이 함께 돈다. det는 `--reps`와 무관하게 1회만 생성하고, 비교 화면에는 참고 열(입력 체제: LLM 없음, 조건식 포함)로 나오며 판정 계산에서는 빠진다. det는 기본 케이스에 더해 PICT로 만든 pairwise 케이스도 낸다. 유효한 후보 값(bbtg 조건식과 jQA 그래프에서 얻은 값)의 조합만 쓰며 기본은 2-way이고 `--det-pairwise-order 3`으로 3-way까지 올릴 수 있다. 무효 클래스는 기존처럼 한 번에 한 필드만 어긴다. 설계: `docs/superpowers/specs/2026-11-22-deterministic-arm-design.md`.
- `--det-pairwise-order 2|3`: det의 pairwise 조합 차수(기본 2). 3을 주면 3-way 조합을 만든다. det를 요청하지 않으면 쓰이지 않는다.

- `--reps`: arm별 생성 반복 횟수(기본 3). 줄이면 `compare.html`에 실제 횟수가 표시된다.
- `--regenerate`: 같은 입력이어도 새 generation(`-g<n>`)을 추가한다. 기존 스냅샷은 바꾸지 않는다. det arm은 같은 genId로 다시 만들고, 내용이 달라졌으면 `checksum-changed` 경고를 남긴다.
- 생성 결과는 입력 해시(번들, 프롬프트, 모델)로 스냅샷해 커밋한다. 입력이 같으면 다음 run은 `claude`를 부르지 않고 스냅샷을 재사용한다.

### 다른 SUT 추가

`suts/<name>/sut.yaml`(스키마: `site-gen/td/schemas/sut.schema.json`)과 기대 목록 파일을 만들고 `pipeline/run-all.sh <name>`으로 실행한다. 파이프라인 코드에는 SUT 이름이 들어가지 않는다. 예: `tests/fixtures/mini-sut/`.

## 결과 해석에서 알아 둘 한계

- 테스트별 커버리지는 pjacoco가 `HttpServlet#service`에서 시작한다. Spring Security 필터 체인에서 거절된 요청(예: 인증 실패 테스트)은 테스트에 귀속되지 않고 집계 커버리지에만 남는다. petclinic에서 이런 블랙박스 TC 8개는 `suts/petclinic/expected-tests.yaml`의 `no_attribution`에 적혀 있다.
- arm 비교는 arm마다 generation 3개라서 통계적 결론이 아니라 탐색적 관찰이다. OWL 온톨로지는 jQA 결과에서 파생되고, 생성 모델이 petclinic을 사전에 알고 있을 수 있다(`compare.html` 한계 서술 참고).
- 생성 시나리오가 SUT 요청 본문 형식을 잘못 만들어 400을 받는 경우도 실험 결과로 그대로 기록한다.

## 수용 테스트

```bash
uv run --project site-gen playwright install chromium        # 처음 한 번
uv run --project site-gen python tests/acceptance/run_baseline.py   # 기준 run과 두 번째 run(운영 게시 2회)
uv run --project site-gen pytest tests/acceptance -v
```

- `run_baseline.py`는 기준 run과 두 번째 run을 실행해 Docker 자원 전후 목록, GradleDaemon PID, 게시 객체 ETag, `claude` 호출 수를 `work/acceptance-session.json`에 남긴다. `@pytest.mark.baseline` 테스트는 이 파일을 읽어 검사하고, 파일이 없으면 실패한다. 디버깅할 때는 `--prefix _test/<id>/ --session-file work/<id>.json`으로 운영 경로와 분리한다.
- 다른 테스트는 장애 주입 실행과 단계별 실행을 `_test/<sessionId>/` 접두에 게시한다(보존한다).
- 전제(AWS, SSH, Docker, `claude`)가 없으면 skip하지 않고 실패한다. 전체 실행은 40분 이상 걸린다.
- 테스트 실행 중에는 같은 맥에서 다른 Docker 작업을 하지 않는다(자원 누수 검사가 전후 차이를 본다).
- 알려진 한계: 호스팅 크롤 테스트(`test_hosting.py`의 크롤 테스트와 `test_baseline.py`의 같은 검사)는 시작 페이지에서 너비 우선으로 호스트당 400쪽까지만 확인한다. 운영 사이트는 이보다 커서 크롤이 사이트 전체를 돌지 않는다. 과제 페이지와 그 아래 run 페이지는 깊이 2라 이 범위 안에 든다.

요구사항과 테스트의 대응은 `docs/superpowers/requirements/2026-11-18-test-dashboard-poc-requirements.md`(PoC)와 `docs/superpowers/requirements/2026-11-22-dashboard-ui-requirements.md`(화면 재설계)의 추적 매트릭스에 있다.

## 문서

- 설계: `docs/superpowers/specs/2026-11-18-test-dashboard-poc-design.md`
- 요구사항명세: `docs/superpowers/requirements/2026-11-18-test-dashboard-poc-requirements.md`
- 구현 계획: `docs/superpowers/plans/2026-11-18-test-dashboard-poc.md`
- 화면 재설계: 설계 `docs/superpowers/specs/2026-11-22-dashboard-ui-design.md`, 요구사항명세 `docs/superpowers/requirements/2026-11-22-dashboard-ui-requirements.md`, 구현 계획 `docs/superpowers/plans/2026-11-22-dashboard-ui.md`
- 글자 링크: 목록 `docs/superpowers/specs/2026-12-28-dashboard-links-inventory.md`, 요구사항명세 `docs/superpowers/requirements/2026-12-28-dashboard-links-requirements.md`
- 팩터 조합 페이지: 요구사항명세 `docs/superpowers/requirements/2026-12-29-factor-page-requirements.md`
