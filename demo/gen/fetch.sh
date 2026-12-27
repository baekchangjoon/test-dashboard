#!/usr/bin/env bash
# 공개 저장소의 CI 기록을 읽어 $1 폴더에 모은다(gh 로그인 필요, 읽기만 한다).
# runs/<저장소>.json  main 브랜치 워크플로 실행   jobs/<저장소>-<실행>.json  실행별 작업
# outs.tsv            이름이 붙은 검사 결과(JUnit Report 등)   logs/<저장소>-<작업>.log  최근 90일 로그 중 건수를 세는 것
set -euo pipefail
W=$1; mkdir -p "$W"/{runs,jobs,chk,logs}; cd "$W"
O=baekchangjoon
gh api -X GET search/repositories -f q="user:$O fork:true is:public" -f per_page=100 > sr.json
for r in $(jq -r '.items[].name' sr.json); do
  p=1; : > runs/$r.pages
  while :; do gh api "repos/$O/$r/actions/runs?branch=main&per_page=100&page=$p" > page.json || break; cat page.json >> runs/$r.pages; [ "$(jq '.workflow_runs|length' page.json)" = 100 ] || break; p=$((p+1)); done
  jq -s '{workflow_runs:([.[].workflow_runs[]]|unique_by(.id)|sort_by(.created_at)|reverse)}' runs/$r.pages > runs/$r.json; rm runs/$r.pages
done; rm -f page.json
job() { f=jobs/$1-$2.json; [ -s $f ] || gh api "repos/baekchangjoon/$1/actions/runs/$2/jobs?per_page=100" > $f || rm -f $f; }
chk() { f=chk/$1-$2.json; gh api "repos/baekchangjoon/$1/commits/$2/check-runs?filter=all&per_page=100" > $f || rm -f $f; }
log() { f=logs/$1-$2.log; [ -s $f ] || gh api "repos/baekchangjoon/$1/actions/jobs/$2/logs" > $f 2>/dev/null || rm -f $f; }
export -f job chk log
for f in runs/*.json; do r=$(basename $f .json); jq -r --arg r $r '.workflow_runs[]|"\($r) \(.id)"' $f; done | xargs -P8 -L1 bash -c 'job "$@"' _
for f in runs/*.json; do r=$(basename $f .json); jq -r --arg r $r '[.workflow_runs[].head_sha]|unique|.[]|"\($r) \(.)"' $f; done | xargs -P8 -L1 bash -c 'chk "$@"' _
for f in chk/*.json; do jq -r --arg f $(basename $f .json) '.check_runs[]|select((.output.title//"")!="")|[$f,.name,.conclusion,.completed_at,.output.title,.html_url]|@tsv' $f; done > outs.tsv
for r in quality-skills spring-chaos-harness test-impact-analysis hotspot-analysis; do
  for f in jobs/$r-*.json; do jq -r --arg r $r '.jobs[]|select((.conclusion=="success" or .conclusion=="failure") and .name!="JUnit Report" and .started_at > (now-88*86400|todate))|"\($r) \(.id)"' $f; done
done | xargs -P8 -L1 bash -c 'log "$@"' _
# PR마다 SonarQube가 남긴 검사(게이트, 새 이슈 수)
sonar() { gh api "repos/baekchangjoon/$1/pulls?state=all&per_page=100" -q '.[]|[.number,.head.sha]|@tsv' | while read -r n s; do gh api "repos/baekchangjoon/$1/commits/$s/check-runs?per_page=100&check_name=SonarQube%20Code%20Analysis" -q '.check_runs[]|select(.completed_at)|{n:'$n',at:.completed_at,c:.conclusion,u:.html_url,s:.output.summary}'; done > pr/$1.json; }
export -f sonar; mkdir -p pr; jq -r '.items[].name' sr.json | xargs -P8 -L1 bash -c 'sonar "$@"' _
# 생성 API 테스트의 건수와 커버리지(API_REPORT 한 줄)
for f in jobs/tainted-spring-*.json; do r=$(basename $f .json); r=${r%-*}; jq -r --arg r $r '.jobs[]|select(.name=="api / API test" and (.conclusion=="success" or .conclusion=="failure"))|"\($r) \(.id)"' $f; done | xargs -r -P8 -L1 bash -c 'log "$@"' _
# Pages에 올라간 Allure 리포트 목록(통과 수와 주소)
S=https://$O.github.io/tainted-spring-blackbox-tests/
curl -fsSL "${S}reports.json" | jq --arg b "$S" '{base:$b,reports:.}' > pages.json
