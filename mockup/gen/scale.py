import json, math, random, html
import sys; sys.path.insert(0,'gen'); from interact import KA, reset, DL
FT=lambda t: f' data-ft="tag:{t}" data-hk="tag:{t}" data-ftlabel="{TLX[t]}" style="cursor: pointer"'
random.seed(7)
e=html.escape
S=json.load(open('data/synth.json')); L=json.load(open('data/layouts.json'))
P=S['projects']; TAGS=S['tags']; TL=dict(TAGS); ORGS=dict(S['orgs']); TLX=TL
BY={p['name']:p for p in P}
C={'crit':'#d93a3a','warn':'#e3a52c','good':'#a9d5bd','none':'#ffffff'}
CS={'crit':'#9f2323','warn':'#9a6a00','good':'#7fbf9c','none':'#9aa3af'}
SL={'crit':'위험','warn':'주의','good':'양호','none':'측정 없음'}
ORD={'crit':0,'warn':1,'none':2,'good':3}
def tip(p):
    b=[f"{p['name']} · {TL[p['tag']]} · {ORGS[p['org']]} · {SL[p['st']]}"]
    if p['n']: b.append(f"CI {p['ok']}/{p['n']}회")
    if p['gate']: b.append(f"게이트 {'실패' if p['gate']=='ERROR' else '통과'}")
    if p['vuln']: b.append(f"취약점 {p['vuln']}")
    if p['trend']=='down': b.append('CI 악화')
    b.append(f"마지막 변경 {p['days']}일 전")
    return ' · '.join(b)
def shape(p, kind, **a):
    fill=C[p['st']]; st=f' stroke="{CS[p["st"]]}" stroke-width="1"' if p['st']=='none' else ''
    attrs=' '.join(f'{k}="{v}"' for k,v in a.items())
    return f'<{kind} {attrs} fill="{fill}"{st}{KA(p,tip(p))}></{kind}>'
tags_order=[t[0] for t in TAGS]
def cnt(ps):
    return {k:sum(1 for p in ps if p['st']==k) for k in ORD}
SVGS={}
reset()
# 1 waffle wall
out=[]; y=10; COLS=52; SZ=13; G=2
for tid in tags_order:
    ps=sorted([p for p in P if p['tag']==tid], key=lambda p:(ORD[p['st']],-p['risk'],p['name']))
    c=cnt(ps)
    out.append(f'<text{FT(tid)} x="0" y="{y+12}" font-size="13" font-weight="700" fill="#131a24">{e(TL[tid])}</text>')
    out.append(f'<text x="0" y="{y+30}" font-size="11.5" fill="#5b6676">{len(ps)}개 · <tspan fill="#9f2323" font-weight="700">위험 {c["crit"]}</tspan> · <tspan fill="#9a6a00" font-weight="700">주의 {c["warn"]}</tspan></text>')
    for i,p in enumerate(ps):
        cx=160+(i%COLS)*(SZ+G); cy=y+(i//COLS)*(SZ+G)
        out.append(shape(p,'rect',x=cx,y=cy,width=SZ,height=SZ,rx=2.5))
        if p['trend']=='down': out.append(f'<circle cx="{cx+SZ/2}" cy="{cy+SZ/2}" r="2.6" fill="#ffffff" pointer-events="none" class="dotp"/>')
    rows=math.ceil(len(ps)/COLS); y+=max(rows*(SZ+G),40)+22
SVGS['S01']=(f'<svg role="img" aria-label="점 격자 벽: 과제 하나가 칸 하나" viewBox="0 0 950 {y}" style="width: 100%; height: auto; display: block">{"".join(out)}</svg>','light')
# 2 circle packing risk weighted (dark)
DC={'crit':'#ef5350','warn':'#e0a030','good':'#2f7d5b','none':'#16202e'}
out=[]
pk=L['pack']
for n in pk:
    if n['depth']==1:
        ps=[p for p in P if p['tag']==n['name']]; c=cnt(ps)
        out.append(f'<circle cx="{n["x"]}" cy="{n["y"]}" r="{n["r"]}" fill="#141d2a" stroke="#475569" stroke-dasharray="4 4"/>')
for n in pk:
    if n['depth']==2:
        p=BY[n['name']]; st=p['st']
        stroke=' stroke="#8fa0b5" stroke-dasharray="2 2"' if st=='none' else (' stroke="#ffb3b3" stroke-width="1"' if st=='crit' else '')
        out.append(f'<circle cx="{n["x"]}" cy="{n["y"]}" r="{n["r"]}" fill="{DC[st]}"{stroke}{KA(p,tip(p))}></circle>')
        if p['trend']=='down' and st in('crit','warn'):
            out.append(f'<circle class="pulse" cx="{n["x"]}" cy="{n["y"]}" r="{n["r"]+3}" fill="none" stroke="#ff8a8a" stroke-width="1.5" stroke-dasharray="4 3"/>')
        if st=='crit' and n['r']>=24:
            out.append(f'<text x="{n["x"]}" y="{n["y"]+3}" text-anchor="middle" font-size="8.5" font-weight="700" fill="#1a0b0b" pointer-events="none">{e(p["name"][:14])}</text>')
for n in pk:
    if n['depth']==1:
        ps=[p for p in P if p['tag']==n['name']]; c=cnt(ps)
        out.append(f'<text{FT(n["name"])} x="{n["x"]}" y="{n["y"]-n["r"]-6}" text-anchor="middle" font-size="12.5" font-weight="700" fill="#e6edf5">{e(TL[n["name"]])} <tspan fill="#ff8a8a">위험 {c["crit"]}</tspan> <tspan fill="#e0a030">주의 {c["warn"]}</tspan></text>')
SVGS['S02']=(f'<svg role="img" aria-label="위험 가중 원 지형도" viewBox="-10 -30 880 820" style="width: 100%; height: auto; display: block">{"".join(out)}</svg>','dark')
# 3 treemap
out=[]
for n in L['tree']:
    if n['depth']==1:
        ps=[p for p in P if p['tag']==n['name']]; c=cnt(ps)
        out.append(f'<rect x="{n["x0"]}" y="{n["y0"]}" width="{n["x1"]-n["x0"]:.1f}" height="{n["y1"]-n["y0"]:.1f}" fill="#e9edf2"/>')
        out.append(f'<text{FT(n["name"])} x="{n["x0"]+5}" y="{n["y0"]+14}" font-size="12" font-weight="700" fill="#131a24">{e(TL[n["name"]])} <tspan font-weight="500" fill="#9f2323">위험 {c["crit"]}</tspan> <tspan font-weight="500" fill="#9a6a00">주의 {c["warn"]}</tspan></text>')
for n in L['tree']:
    if n['depth']==2:
        p=BY[n['name']]; w=n['x1']-n['x0']; h=n['y1']-n['y0']
        if w<=0 or h<=0: continue
        st=p['st']; strk=' stroke="#5c1010" stroke-width="1.6"' if st=='crit' else (' stroke="#9aa3af" stroke-dasharray="2 2"' if st=='none' else '')
        out.append(f'<rect x="{n["x0"]}" y="{n["y0"]}" width="{w:.1f}" height="{h:.1f}" fill="{C[st]}"{strk}{KA(p,tip(p))}></rect>')
        if w>64 and h>15:
            col='#ffffff' if st=='crit' else '#131a24'
            out.append(f'<text x="{n["x0"]+4}" y="{n["y0"]+12}" font-size="9.5" fill="{col}" pointer-events="none">{e(p["name"][:int(w/5.6)])}</text>')
SVGS['S03']=(f'<svg role="img" aria-label="트리맵: 크기는 코드 줄 수" viewBox="0 0 880 640" style="width: 100%; height: auto; display: block">{"".join(out)}</svg>','light')
# 4 sunburst org->tag->status (aggregated)
CX=CY=330
def pol(r,a): return CX+r*math.sin(a), CY-r*math.cos(a)
def arc(r0,r1,a0,a1):
    x0,y0=pol(r1,a0); x1,y1=pol(r1,a1); x2,y2=pol(r0,a1); x3,y3=pol(r0,a0); lg=1 if a1-a0>math.pi else 0
    return f'M{x0:.1f},{y0:.1f} A{r1},{r1} 0 {lg} 1 {x1:.1f},{y1:.1f} L{x2:.1f},{y2:.1f} A{r0},{r0} 0 {lg} 0 {x3:.1f},{y3:.1f} Z'
R={1:(70,130),2:(134,214),3:(218,268)}
ORGC={'org-a':'#1f2a3a','org-b':'#334155','org-c':'#475569'}
TAGC={'quality-tools':'#5b6b82','services':'#6b7b92','test-suites':'#7b8ba2','sut-testbeds':'#8b9bb2','ai-devtools':'#9babc2','infra':'#abbbd2'}
out=[];labs=[]
for n in L['part']:
    if n['depth']==0: continue
    r0,r1=R[n['depth']]; a0,a1=n['x0']+0.004,n['x1']-0.004
    if a1<=a0: continue
    if n['depth']==1: fill=ORGC[n['name']]; t=f"{ORGS[n['name']]}: 과제 {n['value']}개"
    elif n['depth']==2: fill=TAGC[n['name']]; t=f"{ORGS[n['path'][0]]} › {TL[n['name']]}: {n['value']}개"
    else:
        fill=C[n['name']]; t=f"{ORGS[n['path'][0]]} › {TL[n['path'][1]]} › {SL[n['name']]}: {n['value']}개"
    sk=' stroke="#9aa3af" stroke-width="0.8"' if (n['depth']==3 and n['name']=='none') else ''
    pth=n['path']
    if n['depth']==1: kk=f"o:{pth[0]}"; hk=kk
    elif n['depth']==2: kk=f"o:{pth[0]} ot:{pth[0]}/{pth[1]} tag:{pth[1]}"; hk=f"ot:{pth[0]}/{pth[1]}"
    else: kk=f"o:{pth[0]} ot:{pth[0]}/{pth[1]} tag:{pth[1]} st:{pth[2]} x:{'/'.join(pth)}"; hk=f"x:{'/'.join(pth)}"
    bl=' blink' if (n['depth']==3 and n['name']=='crit') else ''
    ft=f' data-ft="{hk}" data-ftlabel="{e(t.split(":")[0])}"' if n['depth']<3 else ''
    out.append(f'<path d="{arc(r0,r1,a0,a1)}" fill="{fill}"{sk} class="ent{bl}" style="{DL(n["depth"]*120+len(out), bool(bl))}" data-k="{kk}" data-hk="{hk}" data-tip="{e(t)}"{ft}></path>')
    mid=(a0+a1)/2; span=(a1-a0)*(r0+r1)/2
    if n['depth']==1:
        x,y=pol((r0+r1)/2,mid); labs.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" dominant-baseline="middle" font-size="13" font-weight="700" fill="#ffffff" pointer-events="none">{ORGS[n["name"]]}</text>')
    if n['depth']==2 and span>46:
        x,y=pol((r0+r1)/2,mid); rot=math.degrees(mid); rot = rot-90 if rot<180 else rot+90
        labs.append(f'<text x="{x:.1f}" y="{y:.1f}" transform="rotate({rot:.1f} {x:.1f} {y:.1f})" text-anchor="middle" dominant-baseline="middle" font-size="9.5" fill="#ffffff" pointer-events="none">{e(TL[n["name"]])}</text>')
    if n['depth']==3 and n['name']=='crit' and span>10:
        x,y=pol((r0+r1)/2,mid); labs.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" dominant-baseline="middle" font-size="10" font-weight="800" fill="#ffffff" pointer-events="none">{n["value"]}</text>')
tot=cnt(P)
center=f'<text x="{CX}" y="{CY-6}" text-anchor="middle" font-size="30" font-weight="800" fill="#9f2323" data-count="{tot["crit"]}">{tot["crit"]}</text><text x="{CX}" y="{CY+16}" text-anchor="middle" font-size="11.5" fill="#465263">위험 / 과제 {len(P)}</text>'
SVGS['S04']=(f'<svg role="img" aria-label="선버스트: 안쪽 org, 가운데 분류, 바깥 상태" viewBox="50 50 560 560" style="width: 100%; height: auto; display: block">{"".join(out)}{"".join(labs)}{center}</svg>','light')
# 5 radar screen (dark)
CX=CY=380; out=[]
RR={5:40,4:70,3:120,2:170,1:220,0:270}
for rv in (70,120,170,220,270):
    out.append(f'<circle cx="{CX}" cy="{CY}" r="{rv}" fill="none" stroke="#1f4d3a" stroke-width="1"/>')
out.append(f'<circle cx="{CX}" cy="{CY}" r="318" fill="none" stroke="#1f4d3a" stroke-dasharray="3 4"/>')
for rv,lab in ((70,'4+'),(120,'3'),(170,'2'),(220,'1'),(270,'0')):
    out.append(f'<text x="{CX+4}" y="{CY-rv+12}" font-size="10" fill="#4f8f72">위험 {lab}</text>')
out.append(f'<g class="sweep"><circle cx="{CX}" cy="{CY}" r="330" fill="none" stroke="none"/><path d="M{CX},{CY} L{CX},{CY-330} A330,330 0 0 1 {CX+330*math.sin(0.5):.1f},{CY-330*math.cos(0.5):.1f} Z" fill="url(#sw)"/></g>')
a=0.0; tot=len(P); GAP=0.06; per=(2*math.pi-GAP*6)/tot
labels=[]
for tid in tags_order:
    ps=sorted([p for p in P if p['tag']==tid], key=lambda p:(p['risk'],p['name']))
    a0=a
    for i,p in enumerate(ps):
        ang=a+per*(i+0.5)
        if p['st']=='none': r=318
        else: r=RR[min(p['risk'],5)] + random.uniform(-16,16)
        x,y=CX+r*math.sin(ang),CY-r*math.cos(ang)
        col={'crit':'#ff5a5a','warn':'#ffc34d','good':'#2f9e6e','none':'#5b6b82'}[p['st']]
        rad=5.5 if p['st']=='crit' else 4 if p['st']=='warn' else 2.6
        glow=' class="blip"' if p['st']=='crit' else ''
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad}" fill="{col}"{KA(p,tip(p))}></circle>')
        if p['risk']>=4: labels.append(f'<text x="{x+8:.1f}" y="{y+4+(len(labels)%3-1)*11:.1f}" font-size="10.5" font-weight="700" fill="#ffd0d0">{e(p["name"])}</text>')
    a+=per*len(ps)
    # sector line + label
    xl,yl=CX+330*math.sin(a0-GAP/2),CY-330*math.cos(a0-GAP/2)
    out.append(f'<line x1="{CX}" y1="{CY}" x2="{xl:.1f}" y2="{yl:.1f}" stroke="#1f4d3a"/>')
    mid=(a0+a)/2; xt,yt=CX+352*math.sin(mid),CY-352*math.cos(mid)
    c=cnt(ps)
    anchor='start' if math.sin(mid)>0.2 else 'end' if math.sin(mid)<-0.2 else 'middle'
    labels.append(f'<text{FT(tid)} x="{xt:.1f}" y="{yt:.1f}" text-anchor="{anchor}" font-size="12.5" font-weight="700" fill="#cfe9dc">{e(TL[tid])} <tspan fill="#ff7b7b">{c["crit"]}</tspan>/<tspan fill="#ffc34d">{c["warn"]}</tspan></text>')
    a+=GAP
defs='<defs><radialGradient id="sw" cx="0" cy="1" r="1"><stop offset="0" stop-color="#3ddc97" stop-opacity="0.0"/><stop offset="1" stop-color="#3ddc97" stop-opacity="0.18"/></radialGradient></defs>'
SVGS['S05']=(f'<svg role="img" aria-label="위험 레이더: 가운데일수록 위험" viewBox="-30 -10 820 790" style="width: 100%; height: auto; display: block">{defs}{"".join(out)}{"".join(labels)}</svg>','radar')
# 6 hex territory
def hex_spiral(n):
    coords=[(0,0)]; k=1
    dirs=[(1,0),(1,-1),(0,-1),(-1,0),(-1,1),(0,1)]
    while len(coords)<n:
        q,r=-k,k
        for i in range(6):
            for _ in range(k):
                coords.append((q,r)); q+=dirs[i][0]; r+=dirs[i][1]
        k+=1
    return coords[:n]
HR=8.6
def hexpath(cx,cy):
    pts=[(cx+HR*math.cos(math.radians(60*i-30)),cy+HR*math.sin(math.radians(60*i-30))) for i in range(6)]
    return 'M'+' L'.join(f'{x:.1f},{y:.1f}' for x,y in pts)+' Z'
centers=[(160,170),(460,170),(760,170),(160,480),(460,480),(760,480)]
out=[]
for (cx0,cy0),tid in zip(centers,tags_order):
    ps=sorted([p for p in P if p['tag']==tid], key=lambda p:(ORD[p['st']],-p['risk']))
    co=hex_spiral(len(ps)); c=cnt(ps)
    w=math.sqrt(3)*HR
    maxr=0
    for ci,(p,(q,r)) in enumerate(zip(ps,co)):
        x=cx0+w*(q+r/2); y=cy0+1.5*HR*r; maxr=max(maxr,cy0-y)
        fill=C[p['st']]; sk=' stroke="#9aa3af" stroke-width="0.8"' if p['st']=='none' else ' stroke="#ffffff" stroke-width="0.8"'
        out.append(f'<path d="{hexpath(x,y)}" fill="{fill}"{sk}{KA(p,tip(p),idx=ci*6)}></path>')
    out.append(f'<text{FT(tid)} x="{cx0}" y="{cy0-maxr-18}" text-anchor="middle" font-size="12.5" font-weight="700" fill="#131a24">{e(TL[tid])} <tspan font-weight="500" fill="#9f2323">위험 {c["crit"]}</tspan> <tspan font-weight="500" fill="#9a6a00">주의 {c["warn"]}</tspan></text>')
SVGS['S06']=(f'<svg role="img" aria-label="벌집 영토도: 분류마다 한 덩어리, 가운데가 위험" viewBox="0 0 920 620" style="width: 100%; height: auto; display: block">{"".join(out)}</svg>','light')
# 7 quadrant risk x activity
X0,X1,Y0,Y1=70,880,30,560
def sx(d): return X0+(X1-X0)*math.sqrt(min(d,200))/math.sqrt(200)
def sy(r): return Y1-(Y1-Y0)*(r+0.5)/5.8
out=[f'<rect x="{X0}" y="{sy(1.5):.1f}" width="{sx(14)-X0:.1f}" height="{sy(1.5)-Y0+10:.1f}" y2="0" fill="#fde8e8" transform="translate(0,{Y0-10-sy(1.5):.1f})"/>']
out=[f'<rect x="{X0}" y="{Y0-10}" width="{sx(14)-X0:.1f}" height="{sy(1.5)-Y0+10:.1f}" fill="#fde8e8" data-ft="hot:1" data-hk="hot:1" data-ftlabel="최근 바뀐 위험 과제" data-tip="누르면 이 영역의 과제만 남깁니다"/>']
out.append(f'<text x="{X0+8}" y="{Y0+8}" font-size="12" font-weight="700" fill="#9f2323">최근 14일 안에 바뀌었고 규칙에 2개 이상 걸림</text>')
for r in range(6):
    out.append(f'<line x1="{X0}" y1="{sy(r):.1f}" x2="{X1}" y2="{sy(r):.1f}" stroke="#eef1f5"/><text x="{X0-8}" y="{sy(r)+4:.1f}" text-anchor="end" font-size="11" fill="#5b6676">{r}</text>')
for d in (0,7,14,30,60,120,200):
    out.append(f'<line x1="{sx(d):.1f}" y1="{Y0-10}" x2="{sx(d):.1f}" y2="{Y1+8}" stroke="#eef1f5"/><text x="{sx(d):.1f}" y="{Y1+24}" text-anchor="middle" font-size="11" fill="#5b6676">{d}일</text>')
out.append(f'<text x="{(X0+X1)/2}" y="{Y1+44}" text-anchor="middle" font-size="11.5" fill="#465263">마지막 변경 후 지난 날(제곱근 축, 왼쪽이 최근)</text>')
out.append(f'<text x="18" y="{(Y0+Y1)/2}" transform="rotate(-90 18 {(Y0+Y1)/2})" text-anchor="middle" font-size="11.5" fill="#465263">걸린 규칙 수 + CI 악화</text>')
pts=sorted(P,key=lambda p:ORD[p['st']],reverse=True)
hot=0
for p in pts:
    if p['st']=='none': continue
    x=sx(p['days'])+random.uniform(-3,3); y=sy(p['risk'])+random.uniform(-14,14)
    rr=2.5+min(6,math.sqrt((p['ncloc'] or 1000)/1000))
    sk=' stroke="#5c1010" stroke-width="1"' if p['st']=='crit' else ' stroke="#ffffff" stroke-width="0.6"'
    out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rr:.1f}" fill="{C[p["st"]]}" fill-opacity="0.9"{sk}{KA(p,tip(p),extra_k=('hot:1' if (p['days']<=14 and p['risk']>=2) else ''))}></circle>')
    if p['days']<=14 and p['risk']>=2:
        hot+=1
        if p['risk']>=3: out.append(f'<text x="{x+rr+3:.1f}" y="{y+3:.1f}" font-size="9.5" font-weight="700" fill="#5c1010">{e(p["name"])}</text>')
SVGS['S07']=(f'<svg role="img" aria-label="위험 × 활동 사분면" viewBox="0 0 900 610" style="width: 100%; height: auto; display: block">{"".join(out)}</svg>','light')
HOT=hot
# 8 beeswarm rows by CI success rate
X0,X1=150,880
def bx(v): return X0+(X1-X0)*(v-0.5)/0.5
out=[]; y=30; ROWH=78
for v in (0.5,0.6,0.7,0.8,0.9,1.0):
    out.append(f'<line x1="{bx(v):.1f}" y1="10" x2="{bx(v):.1f}" y2="{20+ROWH*6}" stroke="{"#131a24" if v==0.9 else "#eef1f5"}" stroke-width="{1.5 if v==0.9 else 1}"{" stroke-dasharray=\"4 3\"" if v==0.9 else ""}/><text x="{bx(v):.1f}" y="{30+ROWH*6}" text-anchor="middle" font-size="11" fill="#5b6676">{int(v*100)}%</text>')
out.append(f'<text x="{bx(0.9)+4:.1f}" y="20" font-size="10.5" fill="#131a24">기준 90%</text>')
for tid in tags_order:
    ps=[p for p in P if p['tag']==tid and p['n']>=5]
    nci=sum(1 for p in P if p['tag']==tid and p['n']<5)
    c=cnt([p for p in P if p['tag']==tid])
    cy=y+ROWH/2
    out.append(f'<text{FT(tid)} x="0" y="{cy-4}" font-size="12.5" font-weight="700" fill="#131a24">{e(TL[tid])}</text><text x="0" y="{cy+12}" font-size="11" fill="#5b6676">CI 5회 미만 {nci}</text>')
    placed=[]
    for p in sorted(ps,key=lambda p:ORD[p['st']]):
        x=bx(max(0.5,p['rate'])); r=3.6 if p['st'] in('crit','warn') else 3
        for k in range(0,60):
            dy=((k+1)//2)*(1 if k%2 else -1)*2.2
            if all((x-px)**2+(cy+dy-py)**2>=(r+pr+0.6)**2 for px,py,pr in placed) and abs(dy)<ROWH/2-4: break
        placed.append((x,cy+dy,r))
        sk=' stroke="#5c1010" stroke-width="0.8"' if p['st']=='crit' else ''
        out.append(f'<circle cx="{x:.1f}" cy="{cy+dy:.1f}" r="{r}" fill="{C[p["st"]]}"{sk}{KA(p,tip(p),idx=(x-150)/1.5)}></circle>')
    y+=ROWH
SVGS['S08']=(f'<svg role="img" aria-label="분류별 CI 성공률 군집" viewBox="0 0 900 {y+30}" style="width: 100%; height: auto; display: block">{"".join(out)}</svg>','light')
# 9 stream small multiples
out=[]; W,H=270,150; GX,GY=30,60
ymax=max(w['crit']+w['warn'] for t in tags_order for w in S['hist'][t])
for i,tid in enumerate(tags_order):
    ox=(i%3)*(W+GX); oy=(i//3)*(H+GY)+20
    hs=S['hist'][tid]; n=len(hs)
    def px(k): return ox+W*k/(n-1)
    def py(v): return oy+H-H*v/ymax
    crit=[w['crit'] for w in hs]; warn=[w['crit']+w['warn'] for w in hs]
    top=' '.join(f'{px(k):.1f},{py(warn[k]):.1f}' for k in range(n)); mid=' '.join(f'{px(k):.1f},{py(crit[k]):.1f}' for k in range(n))
    midr=' '.join(f'{px(k):.1f},{py(crit[k]):.1f}' for k in reversed(range(n)))
    base=f'{px(n-1):.1f},{py(0):.1f} {px(0):.1f},{py(0):.1f}'
    out.append(f'<rect x="{ox}" y="{oy}" width="{W}" height="{H}" fill="#f7f9fc"/>')
    WK=' '.join(f'w:{k}' for k in range(n))
    out.append(f'<polygon class="grow" data-k="tag:{tid} {WK}" style="animation-delay: {i*120}ms" points="{top} {midr}" fill="#e3a52c" fill-opacity="0.85"/>')
    out.append(f'<polygon class="grow" data-k="tag:{tid} {WK}" style="animation-delay: {i*120+200}ms" points="{mid} {base}" fill="#d93a3a"/>')
    for k in range(n):
        x0=px(k)-W/(n-1)/2; w=W/(n-1)
        x0=max(ox,x0); w=min(ox+W,px(k)+W/(n-1)/2)-x0
        out.append(f'<rect x="{x0:.1f}" y="{oy}" width="{w:.1f}" height="{H}" fill="#2a78d6" fill-opacity="0" class="wk" data-k="w:{k} tag:{tid}" data-hk="w:{k}" data-tip="{e(TL[tid])} · {12-k}주 전{" (이번 주)" if k==n-1 else ""}\n위험 {crit[k]} · 주의 {warn[k]-crit[k]}"></rect>')
    d=crit[-1]-crit[0]
    arrow='↑' if d>0 else '↓' if d<0 else '→'; col='#9f2323' if d>0 else '#0d5c3a' if d<0 else '#465263'
    out.append(f'<text{FT(tid)} x="{ox}" y="{oy-8}" font-size="12.5" font-weight="700" fill="#131a24">{e(TL[tid])}</text>')
    out.append(f'<text x="{ox+W}" y="{oy-8}" text-anchor="end" font-size="12" font-weight="700" fill="{col}">위험 <tspan data-count="{crit[-1]}">{crit[-1]}</tspan> ({arrow}{abs(d)} / 12주)</text>')
    out.append(f'<text x="{ox}" y="{oy+H+14}" font-size="10" fill="#8490a0">12주 전</text><text x="{ox+W}" y="{oy+H+14}" text-anchor="end" font-size="10" fill="#8490a0">이번 주</text>')
SVGS['S09']=(f'<svg role="img" aria-label="분류별 위험·주의 과제 수 12주 흐름" viewBox="0 0 {3*W+2*GX} {2*(H+GY)+20}" style="width: 100%; height: auto; display: block">{"".join(out)}</svg>','light')
# 10 sankey tag -> cause
CAUSES=[('gate','Sonar 게이트 실패','#d93a3a'),('cifail','최근 CI 실패','#b52d2d'),('check','최신 커밋 검사 실패','#8f2020'),('rate','CI 성공률 90% 미만','#e3a52c'),('vuln','취약점 있음','#c98a12'),('down','CI 나빠지는 중','#7a5200')]
def causes(p):
    r=[]
    if p['gate']=='ERROR': r.append('gate')
    if p['lastfail']: r.append('cifail')
    if p['check']: r.append('check')
    if p['rate'] is not None and p['n']>=5 and p['rate']<0.9: r.append('rate')
    if p['vuln']>0: r.append('vuln')
    if p['trend']=='down': r.append('down')
    return r
flows={(t,c):0 for t in tags_order for c,_,_ in CAUSES}
for p in P:
    for c in causes(p): flows[(p['tag'],c)]+=1
TOT=sum(flows.values()); HH=560; GAPN=12; scale=(HH-GAPN*5)/TOT
out=[]; ly={}; y=20
for t in tags_order:
    v=sum(flows[(t,c)] for c,_,_ in CAUSES); h=v*scale
    out.append(f'<rect x="150" y="{y:.1f}" width="14" height="{h:.1f}" fill="#334155" data-ft="tag:{t}" data-hk="tag:{t}" data-ftlabel="{e(TL[t])}" data-tip="{e(TL[t])}: 걸린 규칙 {v}건"/><text{FT(t)} x="142" y="{y+h/2+4:.1f}" text-anchor="end" font-size="12.5" font-weight="700" fill="#131a24">{e(TL[t])} <tspan font-weight="500" fill="#5b6676">{v}</tspan></text>')
    ly[t]=[y,y]; y+=h+GAPN
ry={}; y=20; GAPC=(HH-TOT*scale)/5
for c,lab,col in CAUSES:
    v=sum(flows[(t,c)] for t in tags_order); h=v*scale
    out.append(f'<rect x="700" y="{y:.1f}" width="14" height="{h:.1f}" fill="{col}" data-ft="c:{c}" data-hk="c:{c}" data-ftlabel="{lab}" data-tip="{lab}: {v}건"/><text data-ft="c:{c}" data-hk="c:{c}" data-ftlabel="{lab}" x="722" y="{y+h/2+4:.1f}" font-size="12.5" font-weight="700" fill="#131a24">{lab} <tspan font-weight="500" fill="#5b6676" data-count="{v}">{v}</tspan></text>')
    ry[c]=[y,y]; y+=h+GAPC
for t in tags_order:
    for c,lab,col in CAUSES:
        v=flows[(t,c)]
        if not v: continue
        h=v*scale; y0=ly[t][1]; y1=ry[c][1]; ly[t][1]+=h; ry[c][1]+=h
        x0,x1=164,700; xm=(x0+x1)/2
        out.insert(0,f'<path d="M{x0},{y0:.1f} C{xm},{y0:.1f} {xm},{y1:.1f} {x1},{y1:.1f} L{x1},{y1+h:.1f} C{xm},{y1+h:.1f} {xm},{y0+h:.1f} {x0},{y0+h:.1f} Z" fill="{col}" fill-opacity="0.38" class="ent{" breathe" if c in ("gate","cifail","check") else ""}" style="{DL(len(out)*6)}" data-k="tag:{t} c:{c} r:{t}/{c}" data-hk="r:{t}/{c}" data-tip="{e(TL[t])} → {lab}: 과제 {v}개"></path>')
SVGS['S10']=(f'<svg role="img" aria-label="분류에서 문제 원인으로 가는 흐름" viewBox="0 0 900 600" style="width: 100%; height: auto; display: block">{"".join(out)}</svg>','light')
json.dump({k:{'svg':v[0],'theme':v[1]} for k,v in SVGS.items()},open('data/scale_svgs.json','w'),ensure_ascii=False)
json.dump({'hot':HOT,'tot':cnt(P),'flows':{f'{t}|{c}':v for (t,c),v in flows.items()},'causetot':{c:sum(flows[(t,c)] for t in tags_order) for c,_,_ in CAUSES}},open('data/scale_stats.json','w'),ensure_ascii=False)
for k,v in SVGS.items(): print(k,len(v[0]))
print('hot',HOT)
