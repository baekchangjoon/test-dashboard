import json
TAGS = [
 ("quality-tools","품질 도구","재사용할 수 있는 테스트·분석 도구"),
 ("test-suites","테스트 스위트","특정 대상을 검증하는 테스트 묶음·PoC"),
 ("sut-testbeds","테스트 대상·샘플","도구를 검증하는 SUT·샘플 앱"),
 ("ai-devtools","AI·개발 생산성","에이전트 스킬·메모리·지표 도구"),
 ("infra-misc","인프라·개인·기타","배포, 프로필, 투자·참고용 레포"),
]
# name -> (tag, reason, guessed)
A = {}
def put(tag, names, reason, guess=False):
    for n in names: A[n] = (tag, reason, guess)
put("quality-tools", ["hotspot-analysis"], "테스트 우선순위용 핫스팟 점수 도구")
put("quality-tools", ["test-impact-analysis"], "테스트별 커버리지로 영향 테스트 선별")
put("quality-tools", ["graph-rag-test-generator"], "Graph RAG 기반 테스트 자산 생성")
put("quality-tools", ["spring-chaos-harness"], "블랙박스 카오스 테스트 하니스")
put("quality-tools", ["parallel-per-test-coverage"], "병렬 테스트의 테스트별 커버리지 에이전트")
put("quality-tools", ["ManualTestCoverageMeasurement"], "수동 테스트 중 커버리지 측정")
put("quality-tools", ["sonarqube-ai-agent"], "Sonar 결함 자동 수정·오탐 판정")
put("quality-tools", ["test-dashboard"], "여러 과제의 품질 대시보드")
put("quality-tools", ["bbtg"], "블랙박스 API 테스트 생성 플러그인")
put("quality-tools", ["agentic-bbtg"], "CI 트리거 기반 테스트 자동화 오케스트레이터")
put("quality-tools", ["quality-skills"], "테스트 점검·PR 게이트용 에이전트 스킬")
put("quality-tools", ["jdbc-intercept-agent"], "PreparedStatement 가로채기 에이전트")
put("quality-tools", ["testcode-quality","SocketInterceptorAgent","CucumberHtmlParser"], "이름으로 추정: 테스트·분석 보조 도구", True)
put("test-suites", ["mock-oauth2-server-poc"], "소셜 로그인 블랙박스 API 테스트 PoC")
put("test-suites", ["CEF-Browser-Playwright"], "CEF-Browser의 Playwright E2E 스위트")
put("test-suites", ["MailosaurDemo"], "OTP 메일 흐름 E2E 테스트 데모")
put("test-suites", ["tainted-spring-blackbox-tests"], "마음쉼터 MSA 블랙박스 API 테스트")
put("test-suites", ["bbtg-bench"], "bbtg 회귀·개선 측정 벤치마크")
put("test-suites", ["CucumberApiTests","spring-mutation-tests","TwelveLabsSdkTestSuite","lemma-test","batch-samples-answers"], "이름으로 추정: 테스트 묶음", True)
put("sut-testbeds", ["spring-petclinic"], "파이프라인이 도는 기본 SUT")
put("sut-testbeds", ["CEF-Browser"], "Playwright 스위트가 검증하는 브라우저 앱")
put("sut-testbeds", ["tainted-spring-msa","tainted-spring-diary","tainted-spring-analytics","tainted-spring-notification","tainted-spring-community","tainted-spring-platform","tainted-spring-mindgraph","tainted-spring-counseling","tainted-spring-auth-user","tainted-spring-bff-gateway"], "마음쉼터 MSA 테스트베드")
put("sut-testbeds", ["spring-microservice-sample","advance-spring-boot-microservice","backend-samples","peace_of_mind","mind-diary"], "샘플·연습용 앱")
put("sut-testbeds", ["batch-samples","bbtg-batch-messaging-samples"], "이름으로 추정: bbtg 검증용 샘플", True)
put("ai-devtools", ["kn-estimator"], "LLM 에이전트 작업 비용 예측")
put("ai-devtools", ["atlassian-browser-skills"], "브라우저로 Jira·Confluence 읽기·쓰기 스킬")
put("ai-devtools", ["VcsStatistics"], "개발자 활동 수집·LLM 평가 도구")
put("ai-devtools", ["token-stats"], "실험 run 토큰 사용량 통계")
put("ai-devtools", ["humanize-sepia"], "한국어 글쓰기·검토 스킬(포크)")
put("ai-devtools", ["encrypted-memory"], "에이전트 메모리 파일 암호화")
put("ai-devtools", ["dotclaude-memory","dotruler"], "에이전트 메모리·규칙 동기화")
put("ai-devtools", ["reduce-token-rv"], "토큰 효율화 재실험")
put("ai-devtools", ["agent-skills","aiotests-mcp","MeetingScripter"], "이름·설명으로 추정: 에이전트·생산성 도구", True)
put("infra-misc", ["baekchangjoon"], "GitHub 프로필")
put("infra-misc", ["homebrew-tap"], "hotspot-analysis 배포용 Homebrew tap")
put("infra-misc", ["aws-resource-controller"], "임시 메일 서비스 인프라")
put("infra-misc", ["open-trading-api","prism-insight","portfolio-routine","tossinvest-cli","toss-invest-cli"], "투자·주식 관련")
put("infra-misc", ["binlog2sql","wiremock","wiremock-docker","restler-fuzzer"], "외부 오픈소스 사본")
put("infra-misc", ["g2-phone-bridge"], "스마트 글라스 연동 개인 앱")
put("infra-misc", ["documents","nimbus-axis-c-prebundled","deidentifier"], "이름으로 추정: 문서·기타", True)
print(len(A))
json.dump({"tags":TAGS,"assign":A}, open('data/tags.json','w'), ensure_ascii=False)
from collections import Counter
print(Counter(v[0] for v in A.values()))
d=json.load(open('data/data.json'))
missing=[r['name'] for r in d if r['name'] not in A]; print('missing',missing)
