#!/usr/bin/env bash
# 팩터 조합 페이지(노선도·관문·꽃잎, 직접 조합)를 만든다. 결과는 파일 하나이고 게시하지 않는다.
#   factor-page.sh <sut> [--regenerate] [--read-only] [--tests '<글롭>']... [--out FILE] [--back URL] [--sut-file F]
#   factor-page.sh <sut> --workspace DIR      모델을 부르지 않고 작업 폴더만 만든다(대화형 claude로 직접 돌릴 때)
#   factor-page.sh <sut> --data DIR           DIR의 factors.json(직접 돌린 결과)으로 만든다
# 순서: SUT 커밋 고정 → 저장된 결과가 있으면 재사용, 없으면 claude가 extract-factors 스킬로 factors.json을 씀(떨어지면 2번까지 고침)
#       → 검사 → factor-page/generated/<sut>/에 저장 → 페이지. claude를 부르는 것은 가운데 한 단계뿐이다.
# --read-only: 서비스를 띄우지 않고 코드만 읽는다. claude에게 셸(Bash)을 주지 않는다.
# 기본 실행은 스킬이 서비스를 빌드해 띄우고 요청을 보내므로 claude가 이 PC에서 명령을 직접 실행한다. 믿을 수 있는 SUT에만 쓴다.
# 환경 변수: TD_LLM_MODEL(모델), TD_FACTOR_TIMEOUT(claude 호출당 초, 기본 5400)
# 종료 코드: 0 성공, 1 사용법·준비 실패, 2 claude 실패, 3 검사 실패. 표준 출력에는 만든 파일 경로 한 줄만 낸다.
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/common.sh"

usage() { sed -n '2,5p' "${BASH_SOURCE[0]}" | cut -c3- >&2; exit 1; }
die() { local code="$1"; shift; echo "factor-page: $*" >&2; exit "$code"; }

[[ $# -ge 1 && "$1" != -* ]] || usage
SUT="$1"; shift
SUT_FILE="" OUT="" BACK="" DATA="" WORKSPACE="" REGENERATE=false READ_ONLY=false
SCOPE_ARGS=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --sut-file) SUT_FILE="${2:?}"; shift 2 ;;
    --tests) SCOPE_ARGS+=(--tests "${2:?}"); shift 2 ;;
    --out) OUT="${2:?}"; shift 2 ;;
    --back) BACK="${2:?}"; shift 2 ;;
    --data) DATA="${2:?}"; shift 2 ;;
    --workspace) WORKSPACE="${2:?}"; shift 2 ;;
    --regenerate) REGENERATE=true; shift ;;
    --read-only) READ_ONLY=true; shift ;;
    *) usage ;;
  esac
done
[[ -n "$SUT_FILE" ]] || SUT_FILE="$TD_ROOT/suts/$SUT/sut.yaml"
[[ -f "$SUT_FILE" ]] || die 1 "sut 파일이 없다: $SUT_FILE"
SAVED="${TD_FACTOR_PAGE_DIR:-$TD_ROOT/factor-page/generated}/$SUT"
[[ -n "$OUT" ]] || OUT="$TD_WORK_DIR/factor-page/$SUT/index.html"
if [[ "$READ_ONLY" == true ]]; then SCOPE_ARGS+=(--read-only); fi

# --- SUT 커밋: expected_commit이 있으면 그것, 없으면 ref -------------------------------------------
SUT_VARS="$(td_py -m td.sutsrc "$SUT_FILE")" || die 1 "sut 파일을 읽지 못했다: $SUT_FILE"
eval "$SUT_VARS"
[[ "$SUT" == "$SUT_NAME" ]] || die 1 "sut 인자($SUT)가 설명 파일 name($SUT_NAME)과 다르다"
SRC_DIR="$TD_WORK_DIR/suts/$SUT_NAME/src"
mkdir -p "$(dirname "$SRC_DIR")"
if [[ -d "$SRC_DIR/.git" ]]; then
  td_run 600 -- git -c core.hooksPath=/dev/null -C "$SRC_DIR" fetch --quiet --tags origin >&2 || die 1 "SUT fetch 실패: $SUT_REPO"
else
  td_run 600 -- git -c init.templateDir= -c core.hooksPath=/dev/null clone --quiet "$SUT_REPO" "$SRC_DIR" >&2 || die 1 "SUT clone 실패: $SUT_REPO"
fi
PINNED="$(td_py -m td.sut_config get "$SUT_FILE" expected_commit 2>/dev/null)" || PINNED=""
COMMIT=""
for candidate in "$PINNED" "origin/$SUT_REF" "refs/tags/$SUT_REF" "$SUT_REF"; do
  [[ -n "$candidate" ]] || continue
  COMMIT="$(git -C "$SRC_DIR" rev-parse --verify --quiet "${candidate}^{commit}")" && break
  COMMIT=""
done
[[ -n "$COMMIT" ]] || die 1 "ref를 커밋으로 해석하지 못했다: $SUT_REF"
[[ -z "$PINNED" || "$COMMIT" == "$PINNED" ]] || die 1 "expected_commit ${PINNED:0:7}이 SUT 저장소에 없다"

render() { # 저장된 결과로 페이지를 만든다
  local args=(--data "$SAVED/factors.json" --sut-file "$SUT_FILE" --commit "$COMMIT" --out "$OUT")
  if [[ -n "$BACK" ]]; then args+=(--back "$BACK"); fi
  td_py -m td.factor_page render "${args[@]}" || die 3 "페이지를 만들지 못했다: $SAVED/factors.json"
}

# --- 저장된 결과 재사용 ------------------------------------------------------------------------
if [[ -z "$DATA" && -z "$WORKSPACE" && "$REGENERATE" == false && -f "$SAVED/factors.json" ]]; then
  if [[ "$(jq -r '.commit' "$SAVED/meta.json" 2>/dev/null)" == "$COMMIT" ]]; then
    td_log "저장된 결과를 쓴다(claude를 부르지 않음): $SAVED"
    render; exit 0
  fi
  td_log "저장된 결과가 다른 커밋의 것이라 새로 만든다"
fi

# --- 작업 폴더: SUT 사본, 스킬, 규격, 프롬프트 ----------------------------------------------------
SKILL_REPO="$(td_py -m td.prepare pin-get qualitySkills.repo)" && SKILL_PIN="$(td_py -m td.prepare pin-get qualitySkills.commit)" \
  || die 1 "tools.pin.yaml에 qualitySkills가 없다"
SKILL_COMMIT="$(fetch_git_tool "$TD_WORK_DIR/tools/quality-skills" https "$SKILL_REPO" "$SKILL_PIN")" \
  || die 1 "스킬을 받지 못했다($SKILL_REPO@$SKILL_PIN)"
TEMP="$(mktemp -d "${TMPDIR:-/tmp}/td-factor.XXXXXX")" || die 1 "임시 폴더를 만들지 못했다"
KEEP=false
cleanup() { if [[ "$KEEP" == true ]]; then td_log "작업 폴더를 남긴다: $TEMP"; else rm -rf "${TEMP:?}"; fi; }
trap cleanup EXIT
trap 'exit 143' INT TERM
make_workspace() {
  td_py -m td.factor_page workspace --sut-file "$SUT_FILE" --src "$SRC_DIR" --commit "$COMMIT" \
    --skill "$TD_WORK_DIR/tools/quality-skills/skills/extract-factors" --out "$1" ${SCOPE_ARGS[@]+"${SCOPE_ARGS[@]}"} || die 1 "작업 폴더를 만들지 못했다"
}
if [[ -n "$WORKSPACE" ]]; then
  make_workspace "$WORKSPACE"
  td_log "그 폴더에서 claude를 열어 'prompt.md대로 해 줘'라고 하고, 끝나면: pipeline/factor-page.sh $SUT --data $WORKSPACE/out"
  exit 0
fi
WS="$TEMP/ws"
make_workspace "$WS" > /dev/null

check() { # <factors.json이 있는 폴더>  — 문제를 $TEMP/problems.txt에 남긴다
  td_py -m td.factor_page check --data "$1/factors.json" --src "$WS/src" --scope "$WS/scope.txt" > "$TEMP/problems.txt" 2>&1
}
# --- 모델 단계 ------------------------------------------------------------------------------
ask() { # <프롬프트 파일>
  local tools="Read,Grep,Glob,Write,Edit,Skill" model java_home rc=0
  if [[ "$READ_ONLY" == false ]]; then tools="$tools,Bash"; fi
  model="$(td_py -m td.prepare model "$TD_ROOT/pipeline/config.yaml")" || die 1 "모델을 읽지 못했다"
  java_home="$(td_java_home "$(td_py -m td.sut_config get "$SUT_FILE" java)")" || java_home="${JAVA_HOME:-}"
  ( cd "$WS" && td_run "${TD_FACTOR_TIMEOUT:-5400}" -- \
      env -u TD_SUT_USER -u TD_SUT_PASS -u SONAR_TOKEN -u AWS_SECRET_ACCESS_KEY -u AWS_SESSION_TOKEN CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 JAVA_HOME="$java_home" \
      "$TD_ROOT/pipeline/lib/claude-shim" -p --tools "$tools" --allowedTools "$tools" --strict-mcp-config --mcp-config '{"mcpServers":{}}' \
      --setting-sources project --output-format json --model "$model" < "$1" > "$TEMP/answer.json" 2> "$TEMP/answer.err" ) || rc=$?
  if [[ $rc -ne 0 ]] || ! td_py -m td.prepare claude-result "$TEMP/answer.json" > /dev/null; then
    KEEP=true
    die 2 "claude 호출 실패(rc=$rc): $(head -c 600 "$TEMP/answer.err") $(jq -r '.result // empty' "$TEMP/answer.json" 2>/dev/null | head -c 600)"
  fi
}
RESULT="$DATA"
if [[ -z "$DATA" ]]; then
  RESULT="$WS/out"
  if [[ "$READ_ONLY" == true ]]; then td_log "claude가 코드를 읽는다(서비스를 띄우지 않음)"
  else td_log "claude가 스킬을 돌린다. 이 PC에서 $SUT를 빌드해 띄우고 요청을 보낸다"; fi
  ask "$WS/prompt.md"
  for attempt in 1 2; do
    check "$RESULT" && break
    td_log "검사에서 떨어져 고친다($attempt/2): 문제 $(wc -l < "$TEMP/problems.txt" | tr -d ' ')개"
    cat "$TD_ROOT/prompts/factor-repair.md" "$TEMP/problems.txt" > "$TEMP/repair.md"
    ask "$TEMP/repair.md"
  done
fi
if ! check "$RESULT"; then
  if [[ -z "$DATA" ]]; then KEEP=true; fi
  cat "$TEMP/problems.txt" >&2
  die 3 "factors.json이 검사를 통과하지 못했다"
fi
td_py -m td.factor_page save --data "$RESULT" --sut "$SUT" --commit "$COMMIT" --skill-commit "$SKILL_COMMIT" --to "$SAVED" || die 3 "결과를 저장하지 못했다"
td_log "저장했다: $SAVED"
render
