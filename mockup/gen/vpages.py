import json, html, sys
sys.path.insert(0,'gen')
src=open('gen/heatpages.py').read().split('# H01\n')[0]
exec(src)
_h=open('gen/heatpages.py').read(); _a=_h.index('def sumcell'); _b=_h.index('\nrows=[]',_a)
heads=['분류','위험','주의']+['최근 CI 실패','CI 성공률 미달','CI 악화','게이트 실패','취약점 있음','커버리지 0%']
exec(_h[_a:_b])
e=html.escape
V=json.load(open('data/vdata.json')); U=V['U']; EST=V['EST']
VZ=json.load(open('data/vviz.json'))
HINT['V01.dc.html']='칸에 올리거나 탭하면 과제와 검증 여부가 뜬다 · 분류 이름·범례·사유·org 칩을 겹쳐 눌러 거르기'
HINT['V02.dc.html']='분류 이름을 누르면 아래 펼침으로 이동 · ▸ 줄을 누르면 펼치고 접기 · 행에 올리면 과제 내용'
def vpage(k,title,h,body):
    s=page(k,title,h,body,soft=(k=='V02.dc.html'))
    s=s.replace('합성 데이터: 과제 420개 · 분류 6개 · org 3개','합성 데이터: 검증 420 · 검증 미대상 170 · 추정 전체는 예시')
    s=s.replace('<span>위험 <b style="color: #9f2323; font-size: 15px" data-count="33">33</b> · 주의 <b style="color: #9a6a00; font-size: 15px" data-count="73">73</b> · 과제 <b style="font-size: 15px" data-count="420">420</b></span>',
      '<span>파악 <b style="font-size: 15px" data-count="590">590</b> · 검증 <b style="font-size: 15px" data-count="420">420</b> · 미대상 <b style="color: #5b6676; font-size: 15px" data-count="170">170</b> · 검증 중 위험 <b style="color: #9f2323; font-size: 15px" data-count="33">33</b> · 주의 <b style="color: #9a6a00; font-size: 15px" data-count="73">73</b></span>')
    return s
chip=lambda key,lab,extra='': f'<span data-ft="{key}" data-hk="{key}" data-ftlabel="{lab}" style="padding: 2px 10px; border-radius: 999px; border: 1px solid #c3cad4; font-size: 12px; color: #465263; background: #ffffff">{extra}{lab}</span>'
sw=lambda c,b='': f'<i style="display: inline-block; width: 10px; height: 10px; border-radius: 2px; background: {c}; {b}vertical-align: -1px; margin-right: 4px"></i>'
HATCH='repeating-linear-gradient(135deg,#f1f3f6 0 3px,#d5dbe3 3px 5px)'
legend=f'''<div style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 12px; padding: 10px 14px; display: flex; flex-direction: column; gap: 6px; font-size: 12px">
<b style="font-size: 12.5px; color: #5b6676">상태 · 누르면 그것만 (겹쳐 누르기 가능)</b>
<div style="display: flex; flex-wrap: wrap; gap: 6px">{chip("st:crit","위험",sw("#d93a3a"))}{chip("st:warn","주의",sw("#e3a52c"))}{chip("st:good","양호",sw("#a9d5bd"))}{chip("st:none","측정 없음",sw("#ffffff","border: 1px dashed #9aa3af; "))}{chip("st:unv","검증 미대상",sw(HATCH))}</div>
<b style="font-size: 12.5px; color: #5b6676; margin-top: 4px">미대상 사유</b>
<div style="display: flex; flex-wrap: wrap; gap: 6px">{chip("r:plan","검증 예정")}{chip("r:excl","대상 아님")}{chip("r:none","사유 미기재")}</div>
<b style="font-size: 12.5px; color: #5b6676; margin-top: 4px">org</b>
<div style="display: flex; flex-wrap: wrap; gap: 6px">{chip("org:org-a","org A")}{chip("org:org-b","org B")}{chip("org:org-c","org C")}</div>
<span style="color: #6b7686">점선 테두리 = 크기를 몰라 분류 중앙값 크기로 그린 칸</span>
</div>'''
# ---------- V01
body=f'''<section aria-label="트리맵 3상태" style="flex: 999 1 720px; min-width: 0; background: #ffffff; border: 1px solid #d9dfe7; border-radius: 14px; padding: 16px 18px; display: flex; flex-direction: column; gap: 10px">
<div style="display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 12px"><h1 style="margin: 0; font-size: 17px">트리맵: 파악된 과제만, 검증 여부를 나눠서</h1><span style="font-size: 12.5px; color: #5b6676">크기 = 코드 줄 수. 분류마다 왼쪽(위)은 검증 과제(상태 색), 점선 상자 안은 검증 미대상(회색 빗금).</span></div>
<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px 12px; font-size: 12.5px; color: #465263"><button type="button" class="tgl" data-toggle="t-est" aria-pressed="false" data-on="미파악(추정) 숨기기" data-off="미파악(추정) 보기">미파악(추정) 보기</button><span>추정 출처가 있는 분류(서비스 백엔드, 인프라·플랫폼)에만 빈 상자가 생긴다. 출처가 없는 분류는 '전체 규모 모름'이라고만 쓴다.</span></div>
<div style="max-width: 900px; width: 100%"><div class="no-est">{VZ["TM_BASE"]}</div><div class="only-est">{VZ["TM_EST"]}</div></div>
<p style="margin: 0; font-size: 12.5px; color: #465263">이 화면의 범위: 품질 PMO가 파악한 과제 590개. 회사 전체가 아니다. 비율은 모두 '파악한 과제' 기준이다.</p>
</section>
<aside aria-label="설명" style="flex: 1 1 300px; min-width: 0; display: flex; flex-direction: column; gap: 10px">
{legend}
{card("분모", "기본은 파악한 과제만 그린다. 분류 머리에 '파악 141 · 검증 95 · 미대상 46'처럼 세 숫자를 같이 쓴다. 검증률 같은 비율은 파악 기준이라고 밝힌다.")}
{card("빈 자리를 두지 않는 이유", "모르는 부분을 빈칸으로 두면 '왜 비었나, 채워 오라'는 질문이 먼저 나온다. 그래서 기본 화면에는 그리지 않고, 범위 문구로 '파악한 것만'이라고 미리 밝힌다.")}
{card("미파악(추정)", "추정 출처가 있을 때만 켜서 보는 빈 상자. 출처와 기준일을 툴팁에 쓴다. 크기는 개수 × 분류 중앙값이라 정확하지 않다.")}
{card("크기 미상", "검증하지 않는 과제는 코드 줄 수가 없는 경우가 많다(이 데이터에서 미대상의 35%). 분류 중앙값 크기 + 점선으로 그려, 크기를 안다고 오해하지 않게 한다.")}
{card("남는 위험", "미대상이 큰 분류(인프라·플랫폼은 66개 중 36개)는 화면이 회색으로 덮인다. 사실이지만 '검증을 안 한다'로 읽힌다. 미대상 사유 칩으로 예정·대상 아님을 나눠 보여야 방어가 된다.")}
</aside>'''
open('canvas/project/V01.dc.html','w').write(vpage('V01.dc.html','범위 모호: 트리맵 3상태',1180,body))
# ---------- V02
SM=json.load(open('data/heat_summ.json'))
MAXN=max(max(EST[t] or 0, sum(1 for p in P if p['tag']==t)+sum(1 for u in U if u['tag']==t)) for t in tags)
def scopebar(t,c):
    nv=sum(c.values()); nu=sum(1 for u in U if u['tag']==t); est=EST[t]
    W=170; px=lambda n: max(1,n/MAXN*W)
    seg=''.join(f'<span style="width: {px(c[k]):.1f}px; height: 10px; background: {col}"></span>' for k,col in (('crit','#cf3d3d'),('warn','#e0a030'),('none','#c3cad4'),('good','#a9d5bd')) if c[k])
    seg+=f'<span title="검증 미대상" style="width: {px(nu):.1f}px; height: 10px; background: {HATCH}"></span>'
    if est: seg+=f'<span style="width: {px(est-nv-nu):.1f}px; height: 8px; border: 1px dashed #8490a0; box-sizing: border-box"></span>'
    txt=f'파악 {nv+nu} · 검증 {nv} · 미대상 {nu} · ' + (f'추정 약 {est}' if est else '전체 모름')
    return f'<div style="display: flex; gap: 1px; align-items: center; width: {W}px">{seg}</div><span style="font-size: 11px; font-weight: 500; color: #5b6676">{txt}</span>'
heads=['분류','위험','주의']+['최근 CI 실패','CI 성공률 미달','CI 악화','게이트 실패','취약점 있음','커버리지 0%']
rows=[]
for ti,(t,c,row) in enumerate(SM['summ']):
    cells_=''.join(sumcell(*x,t=t,mi=mi,ci=ti*6+mi) for mi,x in enumerate(row))
    rows.append(f'<tr><th scope="row" style="text-align: left; white-space: nowrap"><div data-open="vtag-{t}" data-hk="tag:{t}" style="display: flex; flex-direction: column; gap: 3px"><span style="font-size: 13px; font-weight: 700; color: #1d5aa6; text-decoration: underline">{e(TL[t])}</span>{scopebar(t,c)}</div></th><td style="text-align: center; font: 700 13px ui-monospace,Menlo,monospace; color: #9f2323" data-count="{c["crit"]}">{c["crit"]}</td><td style="text-align: center; font: 700 13px ui-monospace,Menlo,monospace; color: #6e4a00" data-count="{c["warn"]}">{c["warn"]}</td>{cells_}</tr>')
widths=['25%','6.5%','6.5%']+['10.3%']*6
thead='<tr>'+''.join(f'<th scope="col" style="width: {w}">{h}</th>' for w,h in zip(widths,heads))+'</tr>'
summary=f'<table class="sm"><thead>{thead}</thead><tbody>{"".join(rows)}</tbody></table>'
RL={'plan':'예정','excl':'대상 아님','none':'사유 미기재'}
def kf(n): return '크기 미상' if not n else (f'{n/1000:.0f}k줄' if n>=10000 else f'{n/1000:.1f}k줄')
blocks=[]
for t,c,_ in SM['summ']:
    vsvg,nr,usvg,nu,good=VZ['EXPS'][t]
    us=[u for u in U if u['tag']==t]
    rc={r:sum(1 for u in us if u['reason']==r) for r in RL}
    gchips=''.join(f'<span class="chip" data-k="p:{e(p["name"])} tag:{t} st:{p["st"]} v:yes" data-tip="{e(p["name"])} · {"양호" if p["st"]=="good" else "측정 없음"} · {kf(p.get("ncloc"))}">{e(p["name"])} <span style="color: #8490a0">{kf(p.get("ncloc"))}</span></span>' for p in good)
    scope=(f'미파악 약 {EST[t]-sum(c.values())-nu}개 (추정 출처: 조직 과제 목록, 예시)' if EST[t] else '전체 규모 모름 · 파악한 과제만 보여 준다')
    blocks.append(f'''<details id="vtag-{t}"{" open" if t=="services" else ""} style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 14px; padding: 10px 16px">
<summary style="display: flex; flex-wrap: wrap; align-items: center; gap: 6px 12px; font-size: 13px; padding: 2px 0"><span class="car" aria-hidden="true" style="color: #6b7686">▸</span><b style="font-size: 14px">{e(TL[t])}</b><span style="color: #9f2323; font-weight: 700">위험 {c["crit"]}</span><span style="color: #6e4a00; font-weight: 700">주의 {c["warn"]}</span><span style="color: #5b6676">검증 미대상 {nu}</span><span style="margin-left: auto; color: #6b7686">{scope}</span></summary>
<div style="font-size: 12px; color: #5b6676; margin-top: 6px">위험 → 주의 순, 같은 상태 안에서는 큰 과제부터</div>
<div style="max-width: 900px; width: 100%; margin-top: 4px">{vsvg}</div>
<details style="margin-top: 6px; border: 1.5px dashed #c3cad4; border-radius: 10px; padding: 6px 12px"><summary style="font-size: 13px; color: #465263"><span class="car" aria-hidden="true">▸</span> 양호·측정 없음 {len(good)}개 접힘 (큰 과제부터)</summary><div style="margin-top: 6px">{gchips}</div></details>
<details style="margin-top: 6px; border: 1.5px dashed #9aa3af; border-radius: 10px; padding: 6px 12px; background: #f7f8fa"><summary style="font-size: 13px; color: #465263"><span class="car" aria-hidden="true">▸</span> 검증 미대상 {nu}개 접힘 · 예정 {rc["plan"]} · 대상 아님 {rc["excl"]} · 사유 미기재 {rc["none"]}</summary><div style="max-width: 900px; width: 100%; margin-top: 6px">{usvg}</div></details>
</details>''')
body=f'''<section aria-label="히트맵 B 3상태" style="flex: 999 1 720px; min-width: 0; display: flex; flex-direction: column; gap: 12px">
<div style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 14px; padding: 16px 18px; display: flex; flex-direction: column; gap: 10px">
<div style="display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 12px"><h1 style="margin: 0; font-size: 17px">히트맵 B: 범위 막대 + 검증 미대상 접힘 + 크기 막대</h1><span style="font-size: 12.5px; color: #5b6676">칸 숫자는 검증 과제만 센다. 분류 이름 아래 막대 = 상태 색 · 회색 빗금(미대상) · 점선(미파악 추정).</span></div>
{summary}
<p style="margin: 0; font-size: 12.5px; color: #465263">이 화면의 범위: 파악한 과제 590개 중 검증 420개. 칸 숫자와 비율은 검증 과제 기준이다.</p>
</div>
{"".join(blocks)}
</section>
<aside aria-label="설명" style="flex: 1 1 300px; min-width: 0; display: flex; flex-direction: column; gap: 10px">
{legend}
{card("모호함은 어디에", "요약표 분류 이름 아래 범위 막대 하나에 모았다. 칸 색은 검증한 과제만으로 계산해, 미대상이 많아도 위험 색이 흐려지지 않는다.")}
{card("검증 미대상", "펼친 분류 맨 아래 한 줄로 접힌다. 펼치면 회색 행으로 이름·org·크기·사유가 나온다. 지표 칸은 비워 두지 않고 '검증 안 함'이라고 쓴다.")}
{card("크기", "이름 옆 크기 막대. 코드 줄 수를 로그 눈금으로(1천~25만 줄). 크기를 모르면 점선 막대에 '미상'. 나중에 API 수·테스트 수로 바꿔도 막대 자리는 같다.")}
{card("정렬", "위험 → 주의, 같은 상태 안에서는 큰 과제부터. 미대상은 큰 과제부터.")}
{card("남는 위험", "사유 미기재가 많으면 '관리가 안 된다'로 읽힌다. 미대상마다 사유를 dashboard.yaml에 한 줄씩 적게 하는 것이 화면보다 먼저다.")}
</aside>'''
h=int(560+5*60+(21+46)*33*900/1000+300)
open('canvas/project/V02.dc.html','w').write(vpage('V02.dc.html','범위 모호: 히트맵 B 3상태',max(h,1700),body))
print('ok',h)
