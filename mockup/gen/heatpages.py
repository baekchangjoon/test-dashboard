import json, html, sys
sys.path.insert(0,'gen')
from interact import CSS as ICSS, JS as IJS
e=html.escape
S=json.load(open('data/synth.json')); P=S['projects']; TL=dict(S['tags'])
H1=json.load(open('data/heat_h01.json')); H2=json.load(open('data/heat_h02.json')); H3=json.load(open('data/heat_h03.json')); SM=json.load(open('data/heat_summ.json'))
ORD={'crit':0,'warn':1,'none':2,'good':3}
tags=[t[0] for t in S['tags']]
# y position of first crit row per tag in full as-is table
y=32; firsty={}
for t in tags:
    y+=34
    ps=sorted([p for p in P if p['tag']==t],key=lambda p:(ORD[p['st']],p['name']))
    for i,p in enumerate(ps):
        if p['st']=='crit' and t not in firsty: firsty[t]=y+i*33
    y+=33*len(ps)
FULLH=H1['FULLH']; screens=round(FULLH/900)
def nav(cur):
    a=['<nav aria-label="보기" style="display: flex; flex-wrap: wrap; align-items: center; gap: 4px; font-size: 12px">']
    a.append('<a href="Main.dc.html" style="padding: 2px 8px; border-radius: 999px; border: 1px solid #d9dfe7; color: #465263; text-decoration: none">지금 20개</a>')
    a.append('<a href="S01.dc.html" style="padding: 2px 8px; border-radius: 999px; border: 1px solid #d9dfe7; color: #465263; text-decoration: none">수백 개 10안</a>')
    a.append('<span style="color: #6b7686; margin: 0 2px 0 8px">히트맵 420개:</span>')
    for f,lab in (('H01.dc.html','A 그대로'),('H02.dc.html','B 요약→펼침'),('H03.dc.html','C 밀집')):
        if f==cur: a.append(f'<span aria-current="page" style="padding: 2px 8px; border-radius: 999px; background: #2a78d6; color: #ffffff; font-weight: 700">{lab}</span>')
        else: a.append(f'<a href="{f}" style="padding: 2px 8px; border-radius: 999px; border: 1px solid #d9dfe7; color: #465263; text-decoration: none">{lab}</a>')
    a.append('<span style="color: #6b7686; margin: 0 2px 0 8px">범위 모호:</span>')
    for f,l in (('V01.dc.html','트리맵'),('V02.dc.html','히트맵')):
        if f==cur: a.append(f'<span aria-current="page" style="padding: 2px 8px; border-radius: 999px; background: #2a78d6; color: #ffffff; font-weight: 700">{l}</span>')
        else: a.append(f'<a href="{f}" style="padding: 2px 8px; border-radius: 999px; border: 1px solid #d9dfe7; color: #465263; text-decoration: none">{l}</a>')
    a.append('</nav>'); return ''.join(a)
HINT={'H01.dc.html':'행에 마우스를 올리거나 탭하면 내용이 뜬다 · 분류 줄을 누르면 거르기 · 오른쪽 지도의 분류 이름을 누르면 그 위치로 이동','H02.dc.html':'칸에 올리면 같은 지표 열이 함께 강조 · 분류 이름을 누르면 아래 펼침으로 이동 · ▸ 줄을 누르면 펼치고 접기','H03.dc.html':'세로 줄에 올리거나 탭하면 과제 이름과 지표가 뜬다 · 분류 이름을 누르면 거르기'}
def card(t,b): return f'<div style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 12px; padding: 10px 14px; display: flex; flex-direction: column; gap: 4px; font-size: 13px"><b style="font-size: 12.5px; color: #5b6676">{t}</b><span style="color: #131a24">{b}</span></div>'
def page(k,title,h,body,soft=False):
    vc='viz soft' if soft else 'viz'
    return f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<title>{title} (목업)</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<style>
body{{margin:0;background:#f4f6f9}}
a{{color:#2a78d6}}a:hover{{color:#1d5aa6}}
.sm{{border-collapse:separate;border-spacing:0;overflow:clip;width:100%}}
.sm th[scope="col"]{{font-size:11.5px;font-weight:600;color:#5b6676;text-align:center;padding:6px 4px;border-bottom:1px solid #d9dfe7}}
.sm th[scope="col"]:first-child{{text-align:left}}
.sm tbody td,.sm tbody th{{padding:4px;border-bottom:1px solid #eef1f5}}
.sm tbody tr:last-child td,.sm tbody tr:last-child th{{border-bottom:0}}
details>summary{{list-style:none;cursor:pointer}}details>summary::-webkit-details-marker{{display:none}}
details[open]>summary .car{{transform:rotate(90deg)}}.car{{display:inline-block;transition:transform .2s}}
.chip{{display:inline-block;padding:1px 7px;margin:2px;border-radius:999px;font-size:11.5px;border:1px solid #d9dfe7;background:#ffffff}}
{ICSS}
</style>
</helmet>
<div data-scroller="1" style="box-sizing: border-box; height: 100vh; overflow-y: auto; overscroll-behavior-y: contain; background: #f4f6f9; color: #131a24; font-family: 'Pretendard','Apple SD Gothic Neo','Malgun Gothic',system-ui,sans-serif; font-size: 14px; line-height: 1.5">
<header style="background: #ffffff; border-bottom: 1px solid #d9dfe7">
<div style="max-width: 1320px; margin: 0 auto; padding: 10px 24px; display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px">
<strong style="font-size: 15px">test-dashboard</strong>
{nav(k)}
<span style="margin-left: auto; font-size: 12px; color: #6e4a00; background: #fbefd3; border-radius: 6px; padding: 3px 10px">합성 데이터: 과제 420개 · 분류 6개 · org 3개</span>
</div>
</header>
<main ref="{{{{ setRoot }}}}" class="{vc}" style="max-width: 1320px; margin: 0 auto; padding: 20px 24px 48px; display: flex; flex-wrap: wrap; gap: 16px; align-items: flex-start">
<div class="tipbox" data-tipbox="1" aria-hidden="true"></div>
<div style="flex: 1 1 100%; display: flex; flex-wrap: wrap; align-items: center; gap: 6px 14px; font-size: 12.5px; color: #465263"><span>위험 <b style="color: #9f2323; font-size: 15px" data-count="33">33</b> · 주의 <b style="color: #9a6a00; font-size: 15px" data-count="73">73</b> · 과제 <b style="font-size: 15px" data-count="420">420</b></span><span style="color: #6b7686">{HINT[k]}</span><button type="button" class="fbadge" data-clearfilter="1" style="display: none"></button></div>
{body}
</main>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":1440,"height":{h}}}}}'>
{IJS}
</script>
</body>
</html>
'''
# H01
sv=H1['H01']; h01=1300
BY=H1['bandy']
jumps=''.join(f'<button type="button" data-scrollto="{firsty[t]-4}" style="font: 600 12px system-ui; border: 1px solid #d9dfe7; background: #ffffff; color: #2a78d6; border-radius: 999px; padding: 3px 10px; margin: 2px">{e(TL[t])} · {firsty[t]:,}px</button>' for t in tags if t in firsty)
body=f'''<section aria-label="히트맵 그대로" style="flex: 999 1 720px; min-width: 0; background: #ffffff; border: 1px solid #d9dfe7; border-radius: 14px; padding: 16px 18px; display: flex; flex-direction: column; gap: 10px">
<div style="display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 12px"><h1 style="margin: 0; font-size: 17px">A. 처음 히트맵 그대로, 과제 420개</h1><span style="font-size: 12.5px; color: #5b6676">행 높이 33px, 분류별 묶음, 묶음 안은 위험 → 주의 → 측정 없음 → 양호 순. 420행 전부를 760px 상자 안에 넣었다. 굴려 보면 길이가 느껴진다.</span></div>
<div style="max-width: 900px; width: 100%">{H1['H01HEAD']}</div>
<div data-scrollbox="1" data-units="{H1['FULLH']}" style="max-width: 900px; width: 100%; height: 760px; overflow-y: auto; overscroll-behavior: contain; border-top: 1px solid #eef1f5; border-bottom: 1px solid #eef1f5">{sv}</div>
</section>
<aside aria-label="문제" style="flex: 1 1 300px; min-width: 0; display: flex; flex-direction: column; gap: 10px">
<div style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 12px; padding: 10px 14px; display: flex; gap: 12px; align-items: flex-start"><div>{H1['MINI']}</div><span style="font-size: 12.5px; color: #465263">420행 전체를 줄인 지도. 파란 상자가 지금 보이는 범위이고, 표를 굴리면 같이 움직인다. 분류 이름을 누르면 그 위치로 간다.</span></div>
{card("세로 길이", f"전체 약 {FULLH:,}px. 노트북 화면 약 {screens}장 분량이다.")}
{card("첫 화면에 보이는 것", f"{H1['first_rows']}행, 전체의 {round(H1['first_rows']/420*100)}%. 모두 첫 분류(품질 도구)의 위험 과제다.")}
<div style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 12px; padding: 10px 14px; display: flex; flex-direction: column; gap: 4px; font-size: 13px"><b style="font-size: 12.5px; color: #5b6676">묻히는 위험 행 · 눌러서 가 보기</b><span style="color: #131a24">다른 분류의 첫 위험 행은 이만큼 내려가야 나온다.</span><div>{jumps}</div></div>
{card("라벨", "행마다 이름은 읽히지만, 20행을 넘으면 위아래 비교가 안 된다. 열 제목은 위에 고정했지만, 칸이 무엇인지보다 지금 어디쯤인지를 잊는다.")}
{card("결론", "C 레벨 첫 화면으로는 쓸 수 없다. 개발자·품질 담당이 한 분류를 깊게 볼 때만 쓸모가 있다.")}
</aside>'''
open('canvas/project/H01.dc.html','w').write(page('H01.dc.html','히트맵 A: 그대로 420개',h01,body,soft=True))
# H02 summary table + expanded
cols=SM['cols']
def sumcell(bad,tot,sev,t='',mi=0,ci=0):
    K=f' data-k="tag:{t} m:{mi}" data-hk="m:{mi}" data-tip="{e(TL[t])} · {heads[mi+3]}: {bad} / {tot}개 ({bad/tot*100 if tot else 0:.0f}%)"'
    A=f'animation-delay: {ci*25}ms; '
    share=bad/tot if tot else 0
    if sev=='hatch':
        return f'<td style="text-align: center"><div class="pop"{K} style="{A}height: 30px; border-radius: 6px; background: repeating-linear-gradient(135deg,#eef2f7 0 5px,#dfe5ee 5px 10px); color: #465263; font: 600 12.5px/30px ui-monospace,Menlo,monospace">{bad}</div></td>'
    if bad==0: return f'<td style="text-align: center"><div class="pop"{K} style="{A}height: 30px; border-radius: 6px; background: #dcf1e6; color: #0d5c3a; font: 600 12.5px/30px ui-monospace,Menlo,monospace">0</div></td>'
    if sev=='crit':
        bg,fg=('#cf3d3d','#ffffff') if share>=0.08 else ('#f3b3b3','#7a1414') if share>=0.03 else ('#fbe3e3','#9f2323')
    else:
        bg,fg=('#d99a1c','#ffffff') if share>=0.2 else ('#f2cf85','#5c3d00') if share>=0.1 else ('#fbefd3','#6e4a00')
    return f'<td style="text-align: center"><div class="pop{" ringb" if (sev=="crit" and share>=0.08) else ""}"{K} style="{A}height: 30px; border-radius: 6px; background: {bg}; color: {fg}; font: 700 12.5px/30px ui-monospace,Menlo,monospace" data-count="{bad}">{bad}</div></td>'
heads=['분류','위험','주의']+['최근 CI 실패','CI 성공률 미달','CI 악화','게이트 실패','취약점 있음','커버리지 0%']
rows=[]
for ti,(t,c,row) in enumerate(SM['summ']):
    tot=sum(c.values())
    bar=''.join(f'<span style="flex: {c[k]} 1 0; height: 10px; border-radius: 2px; background: {col}"></span>' for k,col in (('crit','#cf3d3d'),('warn','#e0a030'),('none','#c3cad4'),('good','#a9d5bd')) if c[k])
    rows.append(f'<tr><th scope="row" style="text-align: left; white-space: nowrap"><div data-open="tag-{t}" data-hk="tag:{t}" style="display: flex; flex-direction: column; gap: 3px"><span style="font-size: 13px; font-weight: 700; color: #1d5aa6; text-decoration: underline">{e(TL[t])} <span style="font-weight: 500; color: #6b7686">{tot}개</span></span><div style="display: flex; gap: 2px; width: 150px">{bar}</div></div></th><td style="text-align: center; font: 700 13px ui-monospace,Menlo,monospace; color: #9f2323" data-count="{c["crit"]}">{c["crit"]}</td><td style="text-align: center; font: 700 13px ui-monospace,Menlo,monospace; color: #6e4a00" data-count="{c["warn"]}">{c["warn"]}</td>'+''.join(sumcell(*x,t=t,mi=mi,ci=ti*6+mi) for mi,x in enumerate(row))+'</tr>')
widths=['22%','7%','7%']+['10.6%']*6
heads=['분류','위험','주의']+['최근 CI 실패','CI 성공률 미달','CI 악화','게이트 실패','취약점 있음','커버리지 0%']
thead='<tr>'+''.join(f'<th scope="col" style="width: {w}">{h}</th>' for w,h in zip(widths,heads))+'</tr>'
summary=f'<table class="sm"><thead>{thead}</thead><tbody>{"".join(rows)}</tbody></table>'
DOTC={'good':'#16855a','none':'#8490a0'}
def exblock(t,c,isopen):
    svg,n,_=H2['EXP'][t]
    fold=H2['FOLD'][t]
    chips=''.join(f'<span class="chip" data-k="p:{e(nm)} tag:{t} st:{st}" data-tip="{e(tp)}"><i style="display: inline-block; width: 7px; height: 7px; border-radius: 50%; background: {DOTC[st]}; margin-right: 4px"></i>{e(nm)}</span>' for nm,st,tp in fold)
    ng=sum(1 for x in fold if x[1]=='good'); nn=len(fold)-ng
    return f'''<details id="tag-{t}"{" open" if isopen else ""} style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 14px; padding: 10px 16px">
<summary style="display: flex; flex-wrap: wrap; align-items: center; gap: 6px 12px; font-size: 13px; padding: 2px 0"><span class="car" aria-hidden="true" style="color: #6b7686">▸</span><b style="font-size: 14px">{e(TL[t])}</b><span style="color: #9f2323; font-weight: 700">위험 {c["crit"]}</span><span style="color: #6e4a00; font-weight: 700">주의 {c["warn"]}</span><span style="margin-left: auto; color: #6b7686">펼치면 위험·주의 {n}행 + 나머지 {len(fold)}개 접힘</span></summary>
<div style="max-width: 900px; width: 100%; margin-top: 8px">{svg}</div>
<details style="margin-top: 6px; border: 1.5px dashed #c3cad4; border-radius: 10px; padding: 6px 12px"><summary style="font-size: 13px; color: #465263"><span class="car" aria-hidden="true">▸</span> 양호 {ng}개 · 측정 없음 {nn}개 접힘 (눌러서 모두 보기)</summary><div style="margin-top: 6px">{chips}</div></details>
</details>'''
blocks=''.join(exblock(t,c,t=='quality-tools') for t,c,_ in SM['summ'])
scale2=900/H2['EXW']
body=f'''<section aria-label="요약 히트맵" style="flex: 999 1 720px; min-width: 0; display: flex; flex-direction: column; gap: 12px">
<div style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 14px; padding: 16px 18px; display: flex; flex-direction: column; gap: 10px">
<div style="display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 12px"><h1 style="margin: 0; font-size: 17px">B. 분류 × 지표 요약 → 펼침</h1><span style="font-size: 12.5px; color: #5b6676">칸 숫자 = 그 지표에 걸린 과제 수, 진하기 = 분류 안 비율</span></div>
{summary}
</div>
{blocks}
</section>
<aside aria-label="평가" style="flex: 1 1 300px; min-width: 0; display: flex; flex-direction: column; gap: 10px">
{card("5초 안에 답하는 것", "어느 분류의 어떤 지표가 문제인가. 6행 × 8열 표 하나라 과제가 1,000개여도 크기가 같다.")}
{card("수백 개일 때", f"펼쳐도 위험·주의 행만 나오고 양호는 한 줄로 접힌다. 품질 도구 110개를 펼쳐도 {H2['n']}행이다.")}
{card("작은 위험 과제", "요약 칸의 숫자로 먼저 세고, 펼치면 이름이 보인다. 묻히지 않는다.")}
{card("드릴다운과 org", "요약 행 → 분류 펼침 → 과제 페이지. org는 요약 표 위에 org 탭 또는 org 묶음 행.")}
{card("구현", "쉬움 · 지금 히트맵 코드와 수용 테스트를 거의 그대로 쓴다 · 1~1.5일")}
</aside>'''
h02=int(400+len(rows)*48+H2['EXH']*scale2+5*50+260)
open('canvas/project/H02.dc.html','w').write(page('H02.dc.html','히트맵 B: 요약 → 펼침',h02,body,soft=True))
# H03 dense
body=f'''<section aria-label="밀집 히트맵" style="flex: 999 1 720px; min-width: 0; background: #ffffff; border: 1px solid #d9dfe7; border-radius: 14px; padding: 16px 18px; display: flex; flex-direction: column; gap: 10px">
<div style="display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 12px"><h1 style="margin: 0; font-size: 17px">C. 밀집 히트맵</h1><span style="font-size: 12.5px; color: #5b6676">행과 열을 바꿨다. 세로 줄 하나 = 과제 하나(폭 2px), 가로 줄 = 지표. 분류 안은 위험 순.</span></div>
<div style="max-width: 900px; width: 100%">{H3['H03']}</div>
<div style="display: flex; flex-wrap: wrap; gap: 4px 14px; font-size: 12px; color: #465263"><span><i style="display: inline-block; width: 11px; height: 11px; border-radius: 2px; background: #d93a3a; vertical-align: -1px"></i> 위험 신호</span><span><i style="display: inline-block; width: 11px; height: 11px; border-radius: 2px; background: #e3a52c; vertical-align: -1px"></i> 주의 신호</span><span><i style="display: inline-block; width: 11px; height: 11px; border-radius: 2px; background: #cfe9da; vertical-align: -1px"></i> 양호</span><span><i style="display: inline-block; width: 11px; height: 11px; border-radius: 2px; background: #c9d2de; vertical-align: -1px"></i> 커버리지 0%</span><span><i style="display: inline-block; width: 11px; height: 11px; border-radius: 2px; border: 1px solid #c3cad4; vertical-align: -1px"></i> 값 없음</span></div>
</section>
<aside aria-label="평가" style="flex: 1 1 300px; min-width: 0; display: flex; flex-direction: column; gap: 10px">
{card("5초 안에 답하는 것", "분류마다 붉은 줄이 왼쪽에 얼마나 몰려 있나, 그리고 어느 지표 줄에 몰렸나.")}
{card("수백 개일 때", "420개가 한 화면 폭에 들어간다. 1,000개가 넘으면 줄 폭이 1px 아래로 내려가 분류별로 나눠야 한다.")}
{card("작은 위험 과제", "줄 폭이 같아 묻히지 않는다. 다만 과제 이름은 툴팁으로만 볼 수 있다.")}
{card("드릴다운과 org", "분류 덩어리를 누르면 B안의 펼침 표로. org는 분류 덩어리 위에 org 띠 한 줄.")}
{card("구현", "쉬움 · 서버 SVG · 0.5~1일")}
</aside>'''
h03=int(H3['H03H']*900/H3['TW']+700)
open('canvas/project/H03.dc.html','w').write(page('H03.dc.html','히트맵 C: 밀집',max(h03,820),body))
json.dump({'H01':h01+200,'H02':h02,'H03':max(h03,820),'firsty':firsty,'FULLH':FULLH,'screens':screens,'first_rows':H1['first_rows']},open('data/heat_pages.json','w'),ensure_ascii=False)
print(json.load(open('data/heat_pages.json')))
