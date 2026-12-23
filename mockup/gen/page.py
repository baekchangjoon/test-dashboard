rows = open('data/rows.html').read()
page = r'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<title>test-dashboard 첫 화면 (C 레벨용 목업)</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<style>
body{margin:0;background:#f4f6f9}
a{color:#2a78d6}a:hover{color:#1d5aa6}
.hm{width:100%;border-collapse:separate;border-spacing:0;overflow:clip}
.hm th[scope="col"]{font-size:11.5px;font-weight:600;color:#5b6676;text-align:center;padding:6px 4px;border-bottom:1px solid #d9dfe7;white-space:nowrap}
.hm th[scope="col"]:first-child{text-align:left}
.hm tbody td,.hm tbody th{padding:3px 3px;border-bottom:1px solid #eef1f5}
.hm tbody tr:last-child td,.hm tbody tr:last-child th{border-bottom:0}
.hm tbody tr:hover td,.hm tbody tr:hover th{background:#f7f9fc}
.hm .cell{height:26px;border-radius:6px;font:600 12.5px/26px ui-monospace,SFMono-Regular,Menlo,monospace;text-align:center;font-variant-numeric:tabular-nums}
.hm .cell.empty{border:1.5px dashed #c3cad4;color:#6b7686;line-height:23px;font-weight:500}
.hm .cell.hatch{background:repeating-linear-gradient(135deg,#eef2f7 0 5px,#dfe5ee 5px 10px);color:#465263}
.hm .nm{text-align:left;font-weight:600;font-size:13px;white-space:nowrap}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:8px;vertical-align:1px}
.dot.s-crit{background:#cf3d3d}.dot.s-warn{background:#b97a00;border-radius:2px}.dot.s-good{background:#16855a}.dot.s-none{border:2px solid #8490a0;width:5px;height:5px}
.st{display:inline-block;font-size:11.5px;font-weight:600;padding:2px 8px;border-radius:999px;border:1px solid}
.st.s-crit{color:#9f2323;border-color:#cf3d3d}.st.s-warn{color:#6e4a00;border-color:#b97a00}.st.s-good{color:#0d5c3a;border-color:#16855a}.st.s-none{color:#5b6676;border-color:#a3acb9}
.pipe{margin-left:6px;font-size:10.5px;font-weight:600;color:#2a63b0;background:#e8f0fb;border-radius:4px;padding:1px 5px;vertical-align:1px}
.dim{color:#a3acb9;font-weight:400}
.act{display:inline-block;width:8px;height:8px;border-radius:50%;background:#2a78d6;vertical-align:1px}
summary{cursor:pointer}
</style>
</helmet>
<div style="box-sizing: border-box; min-height: 100vh; background: #f4f6f9; color: #131a24; font-family: 'Pretendard','Apple SD Gothic Neo','Malgun Gothic',system-ui,sans-serif; font-size: 14px; line-height: 1.5">
<header style="background: #ffffff; border-bottom: 1px solid #d9dfe7">
<div style="max-width: 1320px; margin: 0 auto; padding: 12px 24px; display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px">
<strong style="font-size: 15px">test-dashboard</strong>
<span style="font-size: 12.5px; color: #6b7686">과제 20개 · 데이터 기준 2026-11-21</span>
<span style="margin-left: auto; font-size: 12px; color: #6e4a00; background: #fbefd3; border-radius: 6px; padding: 3px 10px">목업: 설계 시안에 들어 있던 2026-11-21 값</span>
</div>
</header>
<main style="max-width: 1320px; margin: 0 auto; padding: 20px 24px 48px; display: flex; flex-direction: column; gap: 16px">

<section aria-label="전체 상태" style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 12px; padding: 16px 18px; display: flex; flex-direction: column; gap: 10px">
<div style="display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 6px 16px">
<h1 style="margin: 0; font-size: 15px; font-weight: 700">과제 상태</h1>
<span style="font-size: 12px; color: #6b7686">칸을 누르면 아래 과제가 그 상태로 걸러집니다</span>
</div>
<div role="img" aria-label="과제 20개: 위험 5, 주의 6, 측정 없음 2, 양호 7" style="display: flex; gap: 3px; height: 44px">
<div style="flex: 5 1 0; background: #cf3d3d; color: #ffffff; border-radius: 8px 3px 3px 8px; display: flex; align-items: center; justify-content: center; gap: 8px; font-weight: 700"><span style="font-size: 20px">5</span><span style="font-size: 13px">위험</span></div>
<div style="flex: 6 1 0; background: #b97a00; color: #ffffff; border-radius: 3px; display: flex; align-items: center; justify-content: center; gap: 8px; font-weight: 700"><span style="font-size: 20px">6</span><span style="font-size: 13px">주의</span></div>
<div style="flex: 2 1 0; background: #ffffff; color: #465263; border: 2px dashed #a3acb9; border-radius: 3px; display: flex; align-items: center; justify-content: center; gap: 6px; font-weight: 700"><span style="font-size: 18px">2</span><span style="font-size: 12px">측정 없음</span></div>
<div style="flex: 7 1 0; background: #16855a; color: #ffffff; border-radius: 3px 8px 8px 3px; display: flex; align-items: center; justify-content: center; gap: 8px; font-weight: 700"><span style="font-size: 20px">7</span><span style="font-size: 13px">양호</span></div>
</div>
</section>

<section aria-label="핵심 지표" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 12px">
<div style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 12px; padding: 14px 16px; display: flex; flex-direction: column; gap: 6px">
<span style="font-size: 12.5px; color: #5b6676; font-weight: 600">위험 과제</span>
<div style="display: flex; align-items: baseline; gap: 6px"><b style="font-size: 34px; line-height: 1.1; color: #9f2323">5</b><span style="font-size: 14px; color: #6b7686">/ 20</span></div>
<div style="display: flex; gap: 3px" aria-hidden="true"><span style="flex: 5 1 0; height: 6px; border-radius: 3px; background: #cf3d3d"></span><span style="flex: 15 1 0; height: 6px; border-radius: 3px; background: #e6eaf0"></span></div>
<span style="font-size: 11.5px; color: #8490a0">추세: 정기 수집을 붙이면 표시</span>
</div>
<div style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 12px; padding: 14px 16px; display: flex; flex-direction: column; gap: 6px">
<span style="font-size: 12.5px; color: #5b6676; font-weight: 600">전체 CI 성공률</span>
<div style="display: flex; align-items: baseline; gap: 6px"><b style="font-size: 34px; line-height: 1.1">91.2%</b><span style="font-size: 12.5px; color: #6b7686">239 / 262회</span></div>
<div style="position: relative; height: 6px; border-radius: 3px; background: #e6eaf0" title="기준선 90%"><span style="position: absolute; left: 0; top: 0; bottom: 0; width: 91.2%; border-radius: 3px; background: #16855a"></span><span style="position: absolute; left: 90%; top: -4px; width: 2px; height: 14px; background: #131a24"></span></div>
<span style="font-size: 11.5px; color: #8490a0">세로선이 기준 90%</span>
</div>
<div style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 12px; padding: 14px 16px; display: flex; flex-direction: column; gap: 6px">
<span style="font-size: 12.5px; color: #5b6676; font-weight: 600">Sonar 게이트 통과</span>
<div style="display: flex; align-items: baseline; gap: 6px"><b style="font-size: 34px; line-height: 1.1">14</b><span style="font-size: 14px; color: #6b7686">/ 18</span></div>
<div style="display: flex; gap: 3px" aria-hidden="true"><span style="flex: 14 1 0; height: 6px; border-radius: 3px; background: #16855a"></span><span style="flex: 4 1 0; height: 6px; border-radius: 3px; background: #cf3d3d"></span></div>
<span style="font-size: 11.5px; color: #8490a0">실패 4 · Sonar 연결 없음 2</span>
</div>
<div style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 12px; padding: 14px 16px; display: flex; flex-direction: column; gap: 6px">
<span style="font-size: 12.5px; color: #5b6676; font-weight: 600">열린 취약점</span>
<div style="display: flex; align-items: baseline; gap: 6px"><b style="font-size: 34px; line-height: 1.1; color: #6e4a00">42</b><span style="font-size: 14px; color: #6b7686">건 · 과제 6개</span></div>
<div style="display: flex; gap: 2px" aria-hidden="true"><span title="spring-petclinic 18" style="flex: 18 1 0; height: 6px; border-radius: 3px; background: #b97a00"></span><span title="sonarqube-ai-agent 8" style="flex: 8 1 0; height: 6px; border-radius: 3px; background: #d39a2a"></span><span title="parallel-per-test-coverage 7" style="flex: 7 1 0; height: 6px; border-radius: 3px; background: #e2b55c"></span><span title="ManualTestCoverageMeasurement 5" style="flex: 5 1 0; height: 6px; border-radius: 3px; background: #ecca8a"></span><span title="graph-rag-test-generator 2 · token-stats 2" style="flex: 4 1 0; height: 6px; border-radius: 3px; background: #f3ddb5"></span></div>
<span style="font-size: 11.5px; color: #8490a0">spring-petclinic 한 곳이 18건</span>
</div>
</section>

<div style="display: flex; flex-wrap: wrap; gap: 16px; align-items: flex-start">
<section aria-label="과제별 지표" style="flex: 999 1 720px; min-width: 0; background: #ffffff; border: 1px solid #d9dfe7; border-radius: 12px; padding: 14px 16px; display: flex; flex-direction: column; gap: 10px">
<div style="display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 6px 16px">
<h2 style="margin: 0; font-size: 15px; font-weight: 700">과제 × 지표</h2>
<span style="font-size: 12px; color: #6b7686">칸에 마우스를 올리면 값과 기준이 나옵니다 · 과제를 누르면 상세가 펼쳐집니다</span>
</div>
<div style="overflow-x: auto">
<table class="hm" style="min-width: 760px">
<thead><tr>
<th scope="col" style="width: 26%">과제</th>
<th scope="col" style="width: 9%">상태</th>
<th scope="col" style="width: 7.5%">최근 CI</th>
<th scope="col" style="width: 8%">CI 성공률</th>
<th scope="col" style="width: 7.5%">CI 추세</th>
<th scope="col" style="width: 8%">Sonar 게이트</th>
<th scope="col" style="width: 7.5%">취약점</th>
<th scope="col" style="width: 7.5%">버그</th>
<th scope="col" style="width: 9%">커버리지</th>
<th scope="col" style="width: 10%">최근 변경</th>
</tr></thead>
<tbody>
ROWS
</tbody>
</table>
</div>
<div style="display: flex; flex-wrap: wrap; gap: 6px 18px; font-size: 12px; color: #5b6676; border-top: 1px solid #eef1f5; padding-top: 10px">
<span><b style="color: #0d5c3a">✓</b> 양호 · <b style="color: #9f2323">✕</b> 위험 · <b style="color: #6e4a00">▲ 숫자</b> 주의 (판정 규칙과 같은 기준)</span>
<span>↓ 최근 5회가 이전보다 20%p 이상 나빠짐 · ↑ 좋아짐</span>
<span><span style="display: inline-block; width: 22px; height: 10px; border-radius: 3px; background: linear-gradient(90deg,#d6e4f5,#2a63b0); vertical-align: -1px"></span> 버그·커버리지: 많을수록 진함(판정 없음)</span>
<span><span style="display: inline-block; width: 16px; height: 10px; border-radius: 3px; background: repeating-linear-gradient(135deg,#eef2f7 0 3px,#dfe5ee 3px 6px); vertical-align: -1px"></span> 0%: 리포트 미전송일 수 있음</span>
<span>○ 값 없음 · ● 14일 안에 변경</span>
</div>
<details style="border-top: 1px solid #eef1f5; padding-top: 10px; font-size: 13px; color: #465263">
<summary style="font-weight: 600">표로 보기 · 판정 규칙</summary>
<p style="margin: 8px 0 0">지금의 9열 과제 표(정렬·검색·행 펼침)와 상태 판정 규칙 각주가 이 아래로 접혀 들어갑니다. 위험: Sonar 게이트 실패 / 기본 브랜치 최근 CI 실패 / 최신 커밋 검사 실패. 주의: CI 5회 이상이고 성공률 90% 미만 / Sonar 취약점 1건 이상.</p>
</details>
</section>

<aside aria-label="주목할 곳" style="flex: 1 1 300px; min-width: 0; display: flex; flex-direction: column; gap: 12px">
<h2 style="margin: 0; font-size: 15px; font-weight: 700">주목할 곳</h2>
<div style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 12px; padding: 12px 14px; display: flex; flex-direction: column; gap: 8px">
<div style="display: flex; align-items: center; gap: 8px"><span style="width: 24px; height: 24px; border-radius: 6px; background: #fbe3e3; color: #9f2323; font-weight: 700; text-align: center; line-height: 24px">↓</span><b style="font-size: 13px">나빠지는 곳</b></div>
<div style="font-size: 13px"><b>test-impact-analysis</b><br><span style="color: #465263">최근 CI 5회 중 2회 실패 (이전 96%)</span></div>
<div style="font-size: 13px"><b>mock-oauth2-server-poc</b><br><span style="color: #465263">최근 CI 5회 중 2회 실패 (이전 100%)</span></div>
</div>
<div style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 12px; padding: 12px 14px; display: flex; flex-direction: column; gap: 8px">
<div style="display: flex; align-items: center; gap: 8px"><span style="width: 24px; height: 24px; border-radius: 6px; background: #fbe3e3; color: #9f2323; font-weight: 700; text-align: center; line-height: 24px">✕</span><b style="font-size: 13px">지금 깨진 곳</b></div>
<div style="font-size: 13px"><b>CEF-Browser-Playwright</b><br><span style="color: #465263">기본 브랜치 최신 CI 실패</span></div>
<div style="font-size: 13px"><b>MailosaurDemo</b><br><span style="color: #465263">최신 커밋 검사 실패 · 게이트 실패</span></div>
</div>
<div style="background: #ffffff; border: 1.5px dashed #c3cad4; border-radius: 12px; padding: 12px 14px; display: flex; flex-direction: column; gap: 8px">
<div style="display: flex; align-items: center; gap: 8px"><span style="width: 24px; height: 24px; border-radius: 6px; background: #e8f0fb; color: #2a63b0; font-weight: 700; text-align: center; line-height: 24px">!</span><b style="font-size: 13px">릴리스 위험</b><span style="margin-left: auto; font-size: 11px; color: #6e4a00; background: #fbefd3; border-radius: 4px; padding: 1px 6px">대리값</span></div>
<div style="font-size: 13px"><b>hotspot-analysis · test-impact-analysis</b><br><span style="color: #465263">최근 14일 안에 바뀐 위험 과제 2개 (둘 다 Sonar 게이트 실패)</span></div>
<span style="font-size: 11.5px; color: #8490a0">릴리스 일정·태그를 수집하면 실제 릴리스 기준으로 바뀝니다</span>
</div>
</aside>
</div>
</main>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{"$preview":{"width":1440,"height":1240}}'>
class Component extends DCLogic {
renderVals() {
return {};
}
}
</script>
</body>
</html>
'''
open('canvas/project/Main.dc.html','w').write(page.replace('ROWS', rows))
import json, datetime
canvas = {"v":3,"createdOnFiles":{"v":1,"at":datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')},
 "title":"test-dashboard C 레벨 첫 화면 목업","launch":{"view":"focused","file":"Main.dc.html"},"pages":[],
 "boards":{"Main.dc.html":{"x":0,"y":0,"w":1440,"h":1240,"title":"첫 화면 (C 레벨용)","expand":"fill"}},
 "order":["Main.dc.html"],"notes":{},"designSystems":[]}
json.dump(canvas, open('canvas/project/canvas.json','w'), ensure_ascii=False, indent=1)
