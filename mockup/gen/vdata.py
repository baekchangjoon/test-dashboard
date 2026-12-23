import json, random, hashlib
S=json.load(open('data/synth.json')); P=S['projects']
rnd=random.Random(20261223)
tags=[t[0] for t in S['tags']]
# known-but-unverified per tag, estimate of whole (None = no source)
UNV={'quality-tools':18,'services':46,'test-suites':14,'sut-testbeds':32,'ai-devtools':24,'infra':36}
EST={'quality-tools':None,'services':190,'test-suites':None,'sut-testbeds':None,'ai-devtools':None,'infra':95}
REASONS=[('plan','검증 예정'),('excl','대상 아님(라이브러리·문서)'),('none','사유 미기재')]
names=set(p['name'] for p in P)
pre={'quality-tools':['lint','rule','scan','gate'],'services':['billing','order','auth','cust','noti','plan','rate'],'test-suites':['e2e','perf','smoke'],'sut-testbeds':['mock','stub','sample'],'ai-devtools':['copilot','agent','prompt'],'infra':['deploy','k8s','net','obs']}
suf=['svc','core','api','batch','web','lib','tool','legacy','v2','ops']
U=[]
for t in tags:
    for i in range(UNV[t]):
        while True:
            n=f"{rnd.choice(pre[t])}-{rnd.choice(suf)}-{rnd.randint(2,99)}"
            if n not in names: names.add(n); break
        r=rnd.random()
        reason=REASONS[0] if r<0.35 else REASONS[1] if r<0.6 else REASONS[2]
        size=None if rnd.random()<0.35 else int(10**rnd.uniform(2.6,4.5))
        U.append({'name':n,'tag':t,'org':rnd.choice(['org-a','org-b','org-c']),'st':'unv','ncloc':size,'reason':reason[0],'reasonl':reason[1]})
json.dump({'U':U,'EST':EST,'UNV':UNV},open('data/vdata.json','w'),ensure_ascii=False)
for t in tags:
    v=sum(1 for p in P if p['tag']==t); u=UNV[t]
    print(t,'검증',v,'미대상',u,'파악',v+u,'추정',EST[t], 'size unknown',sum(1 for x in U if x['tag']==t and x['ncloc'] is None))
print('verified ncloc None', sum(1 for p in P if not p.get('ncloc')))
