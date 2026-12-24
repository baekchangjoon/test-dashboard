"""스프링 컨트롤러 코드에서 주소 목록을 읽는다."""
import re,glob,os,sys,json
def endpoints(R,repo):
    out=[]
    for f in sorted(glob.glob(R+repo+'/**/src/main/java/**/*.java',recursive=True)):
        s=open(f,errors='ignore').read()
        if 'RouterFunctions.route()' in s:   # 함수형 라우터(WebFlux 등)
            c=re.search(r'\bclass\s+(\w+)',s); c=c.group(1) if c else '?'
            for m in re.finditer(r'\.(GET|POST|PUT|DELETE|PATCH)\(\s*"([^"]+)"\s*,\s*(?:\w+::)?(\w+)',s):
                out.append(dict(m=m.group(1),p=m.group(2),h=c+'#'+m.group(3),f=os.path.relpath(f,R+repo),l=s[:m.start()].count('\n')+1))
            continue
        if not re.search(r'@(Rest)?Controller\b',s): continue
        if '@RestController' not in s and '@ResponseBody' not in s: continue
        ci=re.search(r'\bclass\s+(\w+)',s); 
        head=s[:ci.start()] if ci else ''
        m=re.search(r'@RequestMapping\(\s*(?:value\s*=\s*|path\s*=\s*)?\{?\s*"([^"]*)"',head); base=m.group(1) if m else ''
        body=s[ci.start():] if ci else s; off=ci.start() if ci else 0
        for m in re.finditer(r'@(Get|Post|Put|Delete|Patch)Mapping(\(([^)]*)\))?',body):
            a=m.group(3) or ''; p=re.search(r'"([^"]*)"',a); p=p.group(1) if p and not re.match(r'\s*(produces|consumes)',a) else ''
            path=(base.rstrip('/')+'/'+p.lstrip('/')).rstrip('/') if p else base
            h=re.search(r'(?:public\s+)?[\w<>\[\],.? ]+\s+(\w+)\s*\(',body[m.end():]); 
            out.append(dict(m=m.group(1).upper(),p=re.sub(r':[^}]*}','}',path) or '/',h=ci.group(1)+'#'+(h.group(1) if h else '?'),f=os.path.relpath(f,R+repo),l=s[:off+m.start()].count('\n')+1))
    return out
