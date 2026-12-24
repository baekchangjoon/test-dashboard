"""Static preview without a browser: SVGs through resvg (node), the rest through WeasyPrint. Usage: shoot.py <snapdir> <outdir> <theme> name..."""
import re, sys, subprocess, pathlib, json
import weasyprint, fitz
snap, out, theme, *names = sys.argv[1:]
out = pathlib.Path(out).resolve(); out.mkdir(exist_ok=True)
FD = "/home/user/tools/node_modules/pretendard/dist/public/static"
NODE = r"""const {Resvg}=require('/home/user/tools/node_modules/@resvg/resvg-js'),fs=require('fs');const l=JSON.parse(fs.readFileSync(0));for(const [f,s] of l){fs.writeFileSync(f,new Resvg(s,{font:{fontDirs:['%s'],loadSystemFonts:false,defaultFontFamily:'Pretendard'},fitTo:{mode:'zoom',value:2}}).render().asPng())}""" % FD
def theme_css(c):
    i = 0 if theme == "light" else 1
    c = re.sub(r"light-dark\((#\w+),(#\w+)\)", lambda m: m[i + 1], c)
    v = dict(re.findall(r"(--\w+):(#\w+)", c))
    return re.sub(r"var\((--\w+)(?:,[^)]*)?\)", lambda m: v.get(m[1], m[0]), c)
if len(names) > 1:
    ps = [subprocess.Popen([sys.executable, "-W", "ignore", __file__, snap, str(out / n), theme, n], stderr=subprocess.DEVNULL) for n in names]
    [p.wait() for p in ps]
    for n in names: (out / n / f"{n}-{theme}.png").rename(out / f"{n}-{theme}.png"); [f.unlink() for f in (out / n).glob("*")]; (out / n).rmdir()
    sys.exit()
for n in names:
    h = pathlib.Path(snap, n + ".html").read_text(); vw = int(n.rsplit("-", 1)[1])
    h = re.sub(r"<script.*?</script>", "", h, flags=re.S)
    root = theme_css(re.search(r'<style id="css">(.*?)</style>', h, re.S)[1] + "/*SPLIT*/" + re.search(r'<style id="svgcss">(.*?)</style>', h, re.S)[1])
    vars_ = dict(re.findall(r"(--\w+):(#\w+)", root)); rep = lambda s: re.sub(r"var\((--\w+)\)", lambda m: vars_.get(m[1], m[0]), s)
    css, scss = root.split("/*SPLIT*/"); scss = scss.replace('"Pretendard Variable",Pretendard,system-ui,sans-serif', "Pretendard").replace("px", "")
    jobs = []
    def sv(m):
        s = m[0]; f = str(out / f"_{n}_{len(jobs)}.png"); s = rep(re.sub(r"(aria-\w+|data-\w+|role|tabindex)=\"[^\"]*\"", "", s)).replace("px", "")
        vb = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', s)
        if "xmlns" not in s: s = s.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
        if ' width="' not in s.split(">")[0]: s = s.replace("<svg", f'<svg width="{vb[1]}" height="{vb[2]}"', 1); st = "width:100%;display:block;background:" + vars_["--card"]
        else: st = f"width:{vb[1]}px;height:{vb[2]}px;display:block"
        jobs.append([f, s.replace(">", f"><style>{scss}</style>", 1)]); return f'<img src="file://{f}" style="{st}">'
    h = re.sub(r"<svg.*?</svg>", sv, h, flags=re.S)
    subprocess.run(["node", "-e", NODE], input=json.dumps(jobs), text=True, check=True)
    h = re.sub(r"<style.*?</style>", "", h, flags=re.S)
    cols = lambda m: "repeat(%d,minmax(0,1fr))" % max(1, int((min(1148, vw - 32) / (2 if "many" in h and vw > 899 else 1) + 8) // (int(m[1]) + 8)))
    css = re.sub(r"repeat\(auto-fill,minmax\((?:min\(100%,)?(\d+)px\)?,1fr\)\)", cols, css)
    face = "".join(f'@font-face{{font-family:Pretendard;font-weight:{w};src:url(file://{FD}/Pretendard-{x}.otf)}}' for w, x in [(400, "Regular"), (600, "SemiBold"), (700, "Bold"), (800, "ExtraBold")])
    css = css.replace('"Pretendard Variable",', "").replace("position:sticky", "position:static")
    pathlib.Path(out, "_t.html").write_text(h.replace("</head>", f"<style>{face}{css}@page{{size:{vw}px 3600px;margin:0;background:{vars_['--bg']}}}#sheet,#tip{{display:none}}*{{animation:none!important}}</style></head>"))
    pdf = weasyprint.HTML(filename=str(out / "_t.html")).write_pdf()
    p = fitz.open("pdf", pdf)[0]; pix = p.get_pixmap(matrix=fitz.Matrix(96 / 72 * .5 * (2 if vw < 500 else 1.4), 96 / 72 * .5 * (2 if vw < 500 else 1.4)))
    pix.save(str(out / f"{n}-{theme}.png"))
for f in out.glob("_*"): f.unlink()
