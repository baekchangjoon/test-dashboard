import json, math, html
e=html.escape
d=json.load(open('data/data.json')); T=json.load(open('data/tags.json')); A=T['assign']
P=json.load(open('vendor/out.json'))
LAB={t[0]:t[1] for t in T['tags']}
ORDER={'crit':0,'warn':1,'none':2,'good':3}; SL={'crit':'위험','warn':'주의','good':'양호','none':'측정 없음'}
byname={r['name']:r for r in d}
def trend(h):
    if len(h)<6: return None
    last,prev=h[-5:],h[:-5]; lr,pr=sum(last)/5,sum(prev)/len(prev)
    if 5-sum(last)>=2 and pr-lr>=0.2: return 'down'
    if lr-pr>=0.2: return 'up'
    return 'flat'
def tip(r):
    sq=r['sq']; bits=[f"{r['name']} · {LAB[A[r['name']][0]]} · {SL[r['st']]}"]
    if r['why']: bits.append(r['why'])
    if r['n']: bits.append(f"CI {r['ok']}/{r['n']}회")
    if sq: bits.append(f"게이트 {'실패' if sq['gate']=='ERROR' else '통과'} · 취약점 {sq['vuln']} · 버그 {sq['bugs']}" + (f" · {sq['ncloc']:,}줄" if sq.get('ncloc') else ''))
    return ' | '.join(bits)
# ---------- MAP ----------
DARK={'crit':('#e85656','#ffb3b3'),'warn':('#d9a030','#ffe1a3'),'good':('#2aa877','#a6f0cf')}
LBL={'graph-rag-test-generator':['graph-rag-','test-generator'],'ManualTestCoverageMeasurement':['ManualTest','CoverageMeasurement'],
 'parallel-per-test-coverage':['parallel-per-','test-coverage'],'hotspot-analysis':['hotspot-','analysis'],'sonarqube-ai-agent':['sonarqube-','ai-agent'],
 'test-impact-analysis':['test-impact-','analysis'],'token-stats':['token-stats'],'VcsStatistics':['VcsStatistics'],'kn-estimator':['kn-estimator'],
 'CEF-Browser-Playwright':['CEF-Browser-','Playwright'],'spring-petclinic':['spring-','petclinic'],'MailosaurDemo':['Mailosaur','Demo']}
parts=[]
tags=[n for n in P if n['depth']==1]; projs=[n for n in P if n['depth']==2]
for t in tags:
    ps=[byname[n['name']] for n in projs if n['parent']==t['name']]
    c={k:sum(1 for r in ps if r['st']==k) for k in ORDER}
    sub=' · '.join(f"{SL[k]} {c[k]}" for k in ('crit','warn') if c[k]) or '문제 없음'
    parts.append(f'<circle cx="{t["x"]}" cy="{t["y"]}" r="{t["r"]}" fill="#16202e" stroke="#4a5a70" stroke-width="1.2" stroke-dasharray="4 4"/>')
    ly=t['y']-t['r']-8
    parts.append(f'<text x="{t["x"]}" y="{ly}" text-anchor="middle" fill="#dfe6ef" font-size="13" font-weight="700">{e(LAB[t["name"]])} <tspan fill="#8fa0b5" font-weight="500" font-size="11.5">{e(sub)}</tspan></text>')
for i,n in enumerate(sorted(projs,key=lambda n:-n['r'])):
    r=byname[n['name']]; st=r['st']; nc=r['sq'].get('ncloc') if r['sq'] else None
    g=[f'<g class="drift d{i%4}"><title>{e(tip(r))}</title>']
    if st=='none' or not nc or nc<100:
        fill,stroke = (DARK[st] if st in DARK else ('#16202e','#8490a0'))
        if st=='none': g.append(f'<circle cx="{n["x"]}" cy="{n["y"]}" r="{n["r"]}" fill="#16202e" stroke="#8fa0b5" stroke-width="1.5" stroke-dasharray="3 3"/>')
        else: g.append(f'<circle cx="{n["x"]}" cy="{n["y"]}" r="{n["r"]}" fill="{fill}" fill-opacity="0.55" stroke="{stroke}" stroke-width="1.5" stroke-dasharray="3 3"/>')
    else:
        fill,stroke=DARK[st]
        g.append(f'<circle cx="{n["x"]}" cy="{n["y"]}" r="{n["r"]}" fill="{fill}" fill-opacity="{0.92 if st=="crit" else 0.78}" stroke="{stroke}" stroke-width="1.2"/>')
    if trend(r['hist'])=='down':
        g.append(f'<circle class="pulse" cx="{n["x"]}" cy="{n["y"]}" r="{n["r"]+6}" fill="none" stroke="#ff7b7b" stroke-width="2" stroke-dasharray="5 4"/>')
        g.append(f'<g><circle cx="{n["x"]+n["r"]*0.72}" cy="{n["y"]-n["r"]*0.72}" r="9" fill="#ff7b7b"/><text x="{n["x"]+n["r"]*0.72}" y="{n["y"]-n["r"]*0.72+4}" text-anchor="middle" font-size="12" font-weight="800" fill="#16202e">↓</text></g>')
    if n['name'] in LBL:
        lines=LBL[n['name']]; fs=10.5 if n['r']>=40 else 9.5
        dark_text = '#0b1017'
        y0=n['y']-(len(lines)-1)*fs*0.6+fs*0.35
        for k,l in enumerate(lines):
            g.append(f'<text x="{n["x"]}" y="{y0+k*fs*1.15:.1f}" text-anchor="middle" font-size="{fs}" font-weight="700" fill="{dark_text}">{e(l)}</text>')
    g.append('</g>')
    parts.append(''.join(g))
map_svg=f'<svg role="img" aria-label="태그별 과제 지형도: 큰 원은 태그, 작은 원은 과제, 크기는 코드 줄 수, 색은 상태" viewBox="-10 -30 740 690" style="width: 100%; height: auto; display: block">{"".join(parts)}</svg>'
json.dump({'map':map_svg}, open('data/viz_map.json','w'), ensure_ascii=False)
# ---------- RING ----------
groups_order=['quality-tools','test-suites','sut-testbeds','ai-devtools','infra-misc']
seq=[]
for tid in groups_order:
    ps=sorted([r for r in d if A[r['name']][0]==tid], key=lambda r:(ORDER[r['st']], r['name'].lower()))
    seq.append((tid,ps))
CX=CY=400; GAP=4.0; N=len(d); per=(360-GAP*len(seq))/N
def pol(rad,deg): a=math.radians(deg-90); return CX+rad*math.cos(a), CY+rad*math.sin(a)
def arc(r0,r1,a0,a1):
    x0,y0=pol(r1,a0); x1,y1=pol(r1,a1); x2,y2=pol(r0,a1); x3,y3=pol(r0,a0); lg=1 if a1-a0>180 else 0
    return f'M{x0:.1f},{y0:.1f} A{r1},{r1} 0 {lg} 1 {x1:.1f},{y1:.1f} L{x2:.1f},{y2:.1f} A{r0},{r0} 0 {lg} 0 {x3:.1f},{y3:.1f} Z'
SOL={'crit':'#cf3d3d','warn':'#c98a12','good':'#16855a'}
CELL={'crit':('#cf3d3d',None),'warn':('#e0a030',None),'good':('#cfe9da',None),'none':('#ffffff','#b8c0cc')}
def metric_states(r):
    sq,h,n,ok=r['sq'],r['hist'],r['n'],r['ok']
    fc='검사 실패' in (r['why'] or '')
    m=[]
    m.append(('최근 CI','none' if not h else ('crit' if (h[-1]==0 or fc) else 'good')))
    m.append(('CI 성공률','none' if n<5 else ('good' if ok/n>=0.9 else 'warn')))
    m.append(('Sonar 게이트','none' if not sq else ('crit' if sq['gate']=='ERROR' else 'good')))
    m.append(('취약점','none' if not sq else ('warn' if sq['vuln']>0 else 'good')))
    return m
RINGS=[(176,196),(199,219),(222,242),(245,265)]
out=[]; a=0.0; labels=[]
for tid,ps in seq:
    a0=a
    for r in ps:
        b0,b1=a+0.6,a+per-0.6; mid=(a+a+per)/2
        st=r['st']
        if st=='none': out.append(f'<path d="{arc(120,170,b0,b1)}" fill="#ffffff" stroke="#8490a0" stroke-width="1.2" stroke-dasharray="3 2"><title>{e(tip(r))}</title></path>')
        else: out.append(f'<path d="{arc(120,170,b0,b1)}" fill="{SOL[st]}"><title>{e(tip(r))}</title></path>')
        for (lab,s),(r0,r1) in zip(metric_states(r),RINGS):
            f,sk=CELL[s]; skattr=f' stroke="{sk}" stroke-width="1" stroke-dasharray="2 2"' if sk else ''
            out.append(f'<path d="{arc(r0,r1,b0,b1)}" fill="{f}"{skattr}><title>{e(r["name"])} · {lab}: {SL[s] if s!="none" else "값 없음"}</title></path>')
        if trend(r['hist'])=='down':
            x,y=pol(277,mid); out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="#cf3d3d"><title>{e(r["name"])}: CI 나빠지는 중</title></circle><text x="{x:.1f}" y="{y+4:.1f}" text-anchor="middle" font-size="10" font-weight="800" fill="#ffffff">↓</text>')
        # label
        rot = mid-90; anchor='start'; lr=290
        if mid > 180: rot = mid+90; anchor="end"
        x,y=pol(lr,mid)
        wt='700' if st in ('crit',) else '500'; col='#9f2323' if st=='crit' else '#131a24'
        labels.append(f'<text x="{x:.1f}" y="{y:.1f}" transform="rotate({rot:.1f} {x:.1f} {y:.1f})" text-anchor="{anchor}" dominant-baseline="middle" font-size="11.5" font-weight="{wt}" fill="{col}">{e(r["name"])}</text>')
        a+=per
    a1=a
    # tag arc
    pid=f'tp-{tid}'
    out.append(f'<path d="{arc(78,116,a0+0.4,a1-0.4)}" fill="#1f2a3a"/>')
    # text path along middle radius
    rm=97; mid_tag=(a0+a1)/2
    if 90 < mid_tag < 270:
        x0,y0=pol(rm,a1-1); x1,y1=pol(rm,a0+1); sweep=0
    else:
        x0,y0=pol(rm,a0+1); x1,y1=pol(rm,a1-1); sweep=1
    lg=1 if (a1-a0)>180 else 0
    out.append(f'<path id="{pid}" d="M{x0:.1f},{y0:.1f} A{rm},{rm} 0 {lg} {sweep} {x1:.1f},{y1:.1f}" fill="none"/>')
    short={'quality-tools':'품질 도구','test-suites':'테스트 스위트','sut-testbeds':'대상·샘플','ai-devtools':'AI·생산성','infra-misc':'기타'}[tid]
    out.append(f'<text font-size="11.5" font-weight="700" fill="#ffffff" dominant-baseline="middle"><textPath href="#{pid}" startOffset="50%" text-anchor="middle">{short}</textPath></text>')
    a+=GAP
ring_names=[('최근 CI',186),('CI 성공률',209),('게이트',232),('취약점',255)]
center=f'<text x="{CX}" y="{CY-8}" text-anchor="middle" font-size="34" font-weight="800" fill="#9f2323">5</text><text x="{CX}" y="{CY+16}" text-anchor="middle" font-size="12" fill="#465263">위험 / 과제 20</text>'
ring_svg=f'<svg role="img" aria-label="품질 링: 안쪽부터 태그, 과제 상태, 최근 CI, CI 성공률, Sonar 게이트, 취약점" viewBox="-85 -85 970 970" style="width: 100%; height: auto; display: block">{"".join(out)}{"".join(labels)}{center}</svg>'
json.dump({'ring':ring_svg}, open('data/viz_ring.json','w'), ensure_ascii=False)
print(len(map_svg), len(ring_svg))
