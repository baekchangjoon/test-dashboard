import json, random, math
random.seed(20261223)
TAGS=[("quality-tools","품질 도구",110,(0.13,0.20,0.06)),("services","서비스 백엔드",95,(0.07,0.17,0.05)),
      ("test-suites","테스트 스위트",80,(0.11,0.15,0.08)),("sut-testbeds","테스트 대상·샘플",60,(0.03,0.20,0.15)),
      ("ai-devtools","AI·개발 생산성",45,(0.04,0.13,0.18)),("infra","인프라·플랫폼",30,(0.10,0.10,0.03))]
ORGS=[("org-a","org A"),("org-b","org B"),("org-c","org C")]
W1=["order","billing","auth","catalog","search","notify","report","gateway","inventory","payment","profile","coupon","review","shipping","ledger","event","media","chat","admin","batch","session","quota","pricing","promo","device","usage","contract","sms","push","mail","plan","settle","risk","fraud","agent","voice","route","sync","export","import"]
W2=["api","service","worker","core","adapter","engine","portal","sdk","cli","bench","tests","e2e","mock","bridge","hub","job","lens","kit","probe","runner"]
names=set(); P=[]
for tid,label,cnt,(pc,pw,pn) in TAGS:
    for i in range(cnt):
        while True:
            nm=f"{random.choice(W1)}-{random.choice(W2)}"
            if random.random()<0.25: nm+=f"-{random.randint(2,9)}"
            if nm not in names: names.add(nm); break
        org=random.choices([o[0] for o in ORGS],weights=[0.5,0.3,0.2])[0]
        u=random.random()
        st='crit' if u<pc else 'warn' if u<pc+pw else 'none' if u<pc+pw+pn else 'good'
        ncloc=int(math.exp(random.gauss(8.3,1.2))) if st!='none' else None
        n=random.choice([30]*6+[random.randint(1,29)])
        if st=='none': n=0
        if st=='crit':
            cause=random.choices(['gate','cifail','check'],weights=[0.5,0.35,0.15])[0]
        else: cause=None
        if st=='good': rate=random.uniform(0.9,1.0)
        elif st=='warn': rate=random.choice([random.uniform(0.55,0.89), random.uniform(0.9,1.0)])
        elif st=='crit': rate=random.uniform(0.5,0.97)
        else: rate=None
        ok=round(rate*n) if rate is not None else 0
        gate=None if st=='none' else ('ERROR' if cause=='gate' else 'OK')
        vuln=0 if st in('good','none') else (random.randint(1,25) if (st=='warn' and (rate is None or rate>=0.9)) or random.random()<0.35 else 0)
        if st=='warn' and vuln==0 and rate is not None and rate>=0.9: vuln=random.randint(1,12)
        bugs=None if st=='none' else int(random.expovariate(1/8))
        lastfail = (cause=='cifail')
        trend = 'down' if (st in('crit','warn') and random.random()<0.25) or (st=='good' and random.random()<0.04) else ('up' if random.random()<0.08 else 'flat')
        days=int(random.expovariate(1/40))
        hits=(gate=='ERROR')+lastfail+(cause=='check')+(1 if (rate is not None and n>=5 and rate<0.9) else 0)+(1 if vuln>0 else 0)
        risk=hits+(1 if trend=='down' else 0)
        P.append(dict(name=nm,tag=tid,org=org,st=st,n=n,ok=ok,rate=rate,gate=gate,vuln=vuln,bugs=bugs,ncloc=ncloc,lastfail=lastfail,check=cause=='check',trend=trend,days=days,risk=risk))
# weekly history per tag (12 weeks) ending at current
hist={}
for tid,*_ in TAGS:
    cur={k:sum(1 for p in P if p['tag']==tid and p['st']==k) for k in ('crit','warn','none','good')}
    weeks=[]; c=dict(cur)
    for w in range(12):
        weeks.append(dict(c))
        tot=sum(c.values())
        # go back in time: fewer crit in the past for quality-tools (worsening), more for sut (improving)
        drift={'quality-tools':-1,'services':0,'test-suites':-1,'sut-testbeds':1,'ai-devtools':0,'infra':1}[tid]
        dc=max(-c['crit'],drift*random.choice([0,1,1])+random.choice([-1,0,0,1]))
        c['crit']=max(0,c['crit']+dc); c['good']=max(0,c['good']-dc)
        dw=random.choice([-1,0,1]); c['warn']=max(0,c['warn']+dw); c['good']=max(0,c['good']-dw)
    hist[tid]=list(reversed(weeks))
json.dump(dict(tags=[(t[0],t[1]) for t in TAGS],orgs=ORGS,projects=P,hist=hist),open('data/synth.json','w'),ensure_ascii=False)
from collections import Counter
print(len(P),Counter(p['st'] for p in P))
for tid,*_ in TAGS: print(tid,Counter(p['st'] for p in P if p['tag']==tid))
print(Counter(p['risk'] for p in P))
