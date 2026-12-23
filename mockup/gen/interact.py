import html
e=html.escape
CSS='''.viz{position:relative}
.viz [data-k]{transition:opacity .2s}
.viz.hov [data-k]:not(.hl){opacity:.25}
.viz.filt [data-k]:not(.fl){opacity:.07}
.viz.filt.hov [data-k].fl:not(.hl){opacity:.45}
.viz rect.hl,.viz circle.hl,.viz path.hl{stroke:#131a24;stroke-width:1.8}
.viz.dk rect.hl,.viz.dk circle.hl,.viz.dk path.hl{stroke:#ffffff}
[data-ft],[data-open],[data-scrollto],[data-clearfilter],[data-toggle]{cursor:pointer}
.viz:not(.t-est) .only-est{display:none}.viz.t-est .no-est{display:none}
.tgl{font:600 12.5px system-ui;border:1px solid #8490a0;background:#ffffff;color:#465263;border-radius:999px;padding:4px 12px}.tgl[aria-pressed="true"]{background:#465263;color:#ffffff}
.tipbox{position:absolute;left:0;top:0;display:none;pointer-events:none;z-index:9;max-width:300px;background:#131a24;color:#ffffff;font-size:12px;line-height:1.45;padding:7px 10px;border-radius:8px;box-shadow:0 6px 20px rgba(0,0,0,.25);white-space:pre-line}
.fbadge{font:600 12px system-ui;color:#ffffff;background:#2a78d6;border:0;border-radius:999px;padding:4px 10px}
@keyframes pop{from{opacity:0;transform:scale(.35)}}
@keyframes edge{0%,100%{stroke-opacity:.2}50%{stroke-opacity:.85}}
@keyframes fop{0%,100%{opacity:1}50%{opacity:.6}}
@keyframes rin{from{opacity:0;transform:translateX(-14px)}}
@keyframes fin{from{opacity:0}}
@keyframes ring{0%,100%{box-shadow:0 0 0 0 rgba(207,61,61,0)}50%{box-shadow:0 0 0 2px rgba(207,61,61,.4)}}
.rin{animation:rin .5s cubic-bezier(.2,.8,.2,1) backwards}
.fin{animation:fin .6s ease-out backwards}
.ringb{animation:ring 2.6s ease-in-out infinite}
.pop{animation:pop .5s cubic-bezier(.2,.8,.2,1) backwards}
.rbg{fill:transparent}
.viz g.hl .rbg{fill:#e8f1fc}
.viz.soft.hov [data-k]:not(.hl){opacity:.5}
.viz.soft.filt [data-k]:not(.fl){opacity:.12}
.k-crit{fill:#fbe3e3}.k-warn{fill:#fbefd3}.k-good{fill:#dcf1e6}.k-none{fill:#ffffff;stroke:#c3cad4;stroke-dasharray:3 2;stroke-width:1.2}.k-hatch{fill:url(#hatch)}
.k-seq0{fill:#eef2f7}.k-seq1{fill:#d6e4f5}.k-seq2{fill:#a9c7ec}.k-seq3{fill:#5f95d8}.k-seq4{fill:#2a63b0}
.tk{text-anchor:middle;font:600 12px ui-monospace,Menlo,monospace}
.t-crit{fill:#9f2323}.t-warn{fill:#6e4a00}.t-good{fill:#0d5c3a}.t-none{fill:#6b7686}.t-hatch{fill:#465263}.t-seq0{fill:#465263}.t-seq1{fill:#1f3f66}.t-seq2{fill:#16325a}.t-seq3,.t-seq4{fill:#ffffff}
.tp{text-anchor:middle;font-size:12px;fill:#a3acb9}
.tn{font-size:12.5px;font-weight:600;fill:#131a24}
.ts{text-anchor:middle;font-size:11px;font-weight:600}
@keyframes grow{from{transform:scaleY(0)}}
@keyframes breathe{0%,100%{fill-opacity:.3}50%{fill-opacity:.6}}
@keyframes dp{50%{transform:scale(1.7)}}
.dotp{transform-box:fill-box;transform-origin:center;animation:dp 1.2s ease-in-out 1.2s 2 backwards}
.wk.hl{fill-opacity:.14;stroke:none}
@keyframes spin{to{stroke-dashoffset:-28}}
@keyframes sweep{to{transform:rotate(360deg)}}
.ent{transform-box:fill-box;transform-origin:center;animation:pop .55s cubic-bezier(.2,.8,.2,1) backwards}
.blink{stroke:#5c1010;stroke-width:1.5;animation:edge 2.6s ease-in-out infinite}
.dk .blink{stroke:#ffd0d0}
.ent.blink{animation:pop .55s cubic-bezier(.2,.8,.2,1) backwards,edge 2.6s ease-in-out .9s infinite}
.blinkf{animation:fop 2.6s ease-in-out infinite}
.grow{transform-box:fill-box;transform-origin:50% 100%;animation:grow 1s cubic-bezier(.2,.8,.2,1) backwards}
.breathe{animation:none}
.pulse{animation:spin 8s linear infinite}
.sweep{transform-box:fill-box;transform-origin:center;animation:sweep 12s linear infinite}
@media (prefers-reduced-motion:reduce){.ent,.blink,.ent.blink,.blinkf,.grow,.breathe,.pulse,.sweep,.dotp,.rin,.fin,.ringb,.pop{animation:none!important}.viz [data-k]{transition:none}}'''
JS='''class Component extends DCLogic {
renderVals() {
return { setRoot: this.sr || (this.sr = (el) => { this.root = el; }) };
}
componentDidMount() {
const root = this.root;
if (!root) return;
const tip = root.querySelector('[data-tipbox]');
const badge = root.querySelector('[data-clearfilter]');
const reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
let cur = null; let pinned = false; let pinnedEl = null; let filt = null; let ptype = 'mouse';
const sel = (k) => '[data-k~="' + k.replace(/"/g, '') + '"]';
const hl = (key) => {
if (key === cur) return;
root.querySelectorAll('.hl').forEach((n) => n.classList.remove('hl'));
cur = key;
if (key) { root.querySelectorAll(sel(key)).forEach((n) => n.classList.add('hl')); root.classList.add('hov'); }
else root.classList.remove('hov');
};
const show = (t, x, y) => {
if (!tip) return;
const r = root.getBoundingClientRect();
tip.textContent = t; tip.style.display = 'block';
let left = x - r.left + 14; const top = y - r.top + 16;
if (left + tip.offsetWidth > r.width - 8) left = Math.max(4, x - r.left - tip.offsetWidth - 14);
tip.style.transform = 'translate(' + left + 'px,' + top + 'px)';
};
const hide = () => { if (tip) tip.style.display = 'none'; };
const keyOf = (t) => t.getAttribute('data-hk') || (t.getAttribute('data-k') || '').split(' ')[0];
const filters = {}; const labels = {};
const setFilter = (key, label) => {
root.querySelectorAll('.fl').forEach((n) => n.classList.remove('fl'));
if (key === null) { Object.keys(filters).forEach((ns) => { delete filters[ns]; }); }
else { const ns = key.split(':')[0]; if (filters[ns] === key) delete filters[ns]; else { filters[ns] = key; labels[key] = label || key; } }
const keys = Object.values(filters);
filt = keys.length ? keys.join(' ') : null;
if (keys.length) {
root.querySelectorAll('[data-k]').forEach((n) => { const ks = (n.getAttribute('data-k') || '').split(' '); if (keys.every((k) => ks.indexOf(k) >= 0)) n.classList.add('fl'); });
root.classList.add('filt');
} else root.classList.remove('filt');
root.querySelectorAll('[data-ft]').forEach((n) => n.setAttribute('aria-pressed', keys.indexOf(n.getAttribute('data-ft')) >= 0 ? 'true' : 'false'));
if (badge) { badge.style.display = keys.length ? 'inline-block' : 'none'; badge.textContent = keys.length ? ('거르는 중: ' + keys.map((k) => labels[k]).join(' + ') + '  ✕') : ''; }
};
this.onMove = (e) => {
if (pinned && e.pointerType !== 'mouse') return;
const t = e.target.closest ? e.target.closest('[data-tip],[data-hk]') : null;
if (!t) { if (!pinned) { hl(null); hide(); } return; }
pinned = false;
hl(keyOf(t));
const tx = t.getAttribute('data-tip');
if (tx) show(tx, e.clientX, e.clientY); else hide();
};
this.onDown = (e) => { ptype = e.pointerType || 'mouse'; };
this.onLeave = () => { if (!pinned) { hl(null); hide(); } };
this.onClick = (e) => {
const sg = e.target.closest('[data-seg]');
if (sg) { const cls = sg.getAttribute('data-seg'); const on = sg.getAttribute('data-val') === '1'; root.classList.toggle(cls, on); root.querySelectorAll('[data-seg="' + cls + '"]').forEach((b) => b.setAttribute('aria-pressed', ((b.getAttribute('data-val') === '1') === on) ? 'true' : 'false')); return; }
const lk = e.target.closest('a[href][data-tip],[data-go][data-tip]');
if (lk && ptype !== 'mouse' && pinnedEl !== lk) { e.preventDefault(); pinned = true; pinnedEl = lk; hl(keyOf(lk)); show(lk.getAttribute('data-tip'), e.clientX, e.clientY); return; }
const gb = e.target.closest('[data-back]');
if (gb && this.back) { e.preventDefault(); this.back(); return; }
const gg = e.target.closest('[data-go]');
if (gg && this.go) { e.preventDefault(); pinned = false; pinnedEl = null; hl(null); hide(); this.go(gg.getAttribute('data-go')); return; }
const g = e.target.closest('[data-toggle]');
if (g) { const on = root.classList.toggle(g.getAttribute('data-toggle')); g.setAttribute('aria-pressed', on ? 'true' : 'false'); g.textContent = on ? g.getAttribute('data-on') : g.getAttribute('data-off'); return; }
const c = e.target.closest('[data-clearfilter]');
if (c) { setFilter(null, ''); return; }
const f = e.target.closest('[data-ft]');
if (f) { setFilter(f.getAttribute('data-ft'), f.getAttribute('data-ftlabel')); }
const s = e.target.closest('[data-scrollto]');
if (s) { const box = root.querySelector('[data-scrollbox]'); if (box) { const u = +box.getAttribute('data-units') || 0; const k = (u && box.scrollHeight) ? box.scrollHeight / u : 1; box.scrollTo({ top: +s.getAttribute('data-scrollto') * k, behavior: reduce ? 'auto' : 'smooth' }); } }
const o = e.target.closest('[data-open]');
if (o) { const d = root.querySelector('#' + o.getAttribute('data-open')); if (d) { d.open = true; d.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' }); } }
const t = e.target.closest('[data-tip]');
if (t && ptype !== 'mouse') { pinned = true; hl(keyOf(t)); show(t.getAttribute('data-tip'), e.clientX, e.clientY); }
else if (!t && !f && ptype !== 'mouse') { pinned = false; pinnedEl = null; hl(null); hide(); }
};
root.addEventListener('pointermove', this.onMove);
root.addEventListener('pointerleave', this.onLeave);
root.addEventListener('click', this.onClick);
root.addEventListener('pointerdown', this.onDown);
const box = root.querySelector('[data-scrollbox]');
const view = root.querySelector('[data-mmview]');
if (box && view) {
const ratio = +view.getAttribute('data-ratio');
this.onScroll = () => { const u = +box.getAttribute('data-units') || 0; const k = (u && box.scrollHeight) ? u / box.scrollHeight : 1; view.setAttribute('y', String(box.scrollTop * k * ratio)); view.setAttribute('height', String(box.clientHeight * k * ratio)); };
this.onScroll();
box.addEventListener('scroll', this.onScroll);
this.box = box;
}
const scroller = root.closest('[data-scroller]');
this.scroller = scroller;
this.onWheel = (e) => {
if (e.ctrlKey || e.metaKey) return;
const ax = Math.abs(e.deltaX), ay = Math.abs(e.deltaY);
if (scroller && e.defaultPrevented && ay > ax) { scroller.scrollTop += e.deltaMode === 1 ? e.deltaY * 16 : e.deltaY; }
if (this.back && ax > ay * 1.5) {
const now = e.timeStamp;
if (!this.swAt || now - this.swAt > 400) { this.swX = 0; }
this.swAt = now; this.swX += e.deltaX;
if (this.swX < -160 && (!this.swDone || now - this.swDone > 900) && this.cur && this.cur !== 'home') { this.swDone = now; this.swX = 0; this.back(); }
}
};
root.addEventListener('wheel', this.onWheel, { passive: true });
const views = root.querySelectorAll('[data-view]');
if (views.length) {
const pos = {}; const stack = []; let hashMode = true;
const parse = (h) => { const r = decodeURIComponent((h || '').replace(/^#[/]?/, '')); return r || 'home'; };
const fill = (name) => {
const src = root.querySelector('[data-pj^="' + name.replace(/"/g, '') + '|"]');
if (!src) return;
const f = src.getAttribute('data-pj').split('|');
const set = (k, v) => root.querySelectorAll('[data-f="' + k + '"]').forEach((n) => { n.textContent = v; });
set('name', f[0]); set('stl', f[1]); set('head', f[2]); set('lede', f[3]); set('rate', f[4]); set('rsub', f[5]); set('gate', f[6]); set('cov', f[7]); set('vuln', f[8]); set('bugs', f[9]);
root.querySelectorAll('[data-fst]').forEach((n) => { n.className = 'st s-' + f[11]; });
root.querySelectorAll('[data-fgate]').forEach((n) => { n.className = 'card kpi ' + (f[6] === '실패' ? 's-crit' : f[6] === '통과' ? 's-good' : ''); });
root.querySelectorAll('[data-fvuln]').forEach((n) => { n.className = 'card kpi ' + (f[8] === '—' ? '' : (+f[8] > 0 ? 's-warn' : 's-good')); });
const hs = f[10];
root.querySelectorAll('[data-h]').forEach((n) => { const k = +n.getAttribute('data-h'); n.style.display = k < hs.length ? '' : 'none'; n.className = hs[k] === '0' ? 'f' : ''; });
root.querySelectorAll('[data-fhist]').forEach((n) => { n.style.display = hs.length ? '' : 'none'; });
};
const show = (route) => {
if (this.cur && scroller) pos[this.cur] = scroller.scrollTop;
const parts = route.split('/'); const v = parts[0]; const arg = parts.slice(1).join('/');
let el = root.querySelector('[data-view="' + route.replace(/"/g, '') + '"]') || root.querySelector('[data-view="' + v + '"]') || root.querySelector('[data-view="home"]');
views.forEach((n) => { n.style.display = n === el ? 'flex' : 'none'; });
const actual = el.getAttribute('data-view');
if (actual === 'proj') fill(arg);
root.querySelectorAll('[data-seg-route]').forEach((b) => b.setAttribute('aria-pressed', b.getAttribute('data-seg-route') === actual ? 'true' : 'false'));
this.cur = actual === 'proj' ? route : actual;
hl(null); hide(); pinned = false; pinnedEl = null;
if (scroller) scroller.scrollTop = pos[this.cur] || 0;
};
this.go = (route) => {
const target = route === 'home' ? '#/' : '#/' + route;
let ok = false;
if (hashMode) { try { location.hash = target; ok = parse(location.hash) === route; } catch (err) { ok = false; } }
if (!ok) { hashMode = false; stack.push(this.cur || 'home'); show(route); }
};
this.back = () => {
if (!hashMode) { if (stack.length) show(stack.pop()); return; }
if (this.cur && this.cur !== 'home') { try { history.back(); } catch (err) { show('home'); } }
};
this.onHash = () => { if (hashMode) show(parse(location.hash)); };
window.addEventListener('hashchange', this.onHash);
this.onAux = (e) => { if (!hashMode && e.button === 3) { e.preventDefault(); this.back(); } };
window.addEventListener('mouseup', this.onAux);
this.onKey = (e) => { if (e.altKey && e.key === 'ArrowLeft' && !hashMode) { this.back(); } if (e.key === 'Enter' && e.target.closest && e.target.closest('[data-go]')) { this.go(e.target.closest('[data-go]').getAttribute('data-go')); } };
root.addEventListener('keydown', this.onKey);
show(parse(location.hash));
}
if (!reduce) {
const nums = root.querySelectorAll('[data-count]');
const t0 = performance.now();
const step = (t) => {
const k = Math.min(1, (t - t0) / 1100); const ease = 1 - Math.pow(1 - k, 3);
nums.forEach((el) => { el.textContent = Math.round(+el.getAttribute('data-count') * ease).toLocaleString(); });
if (k < 1) this.raf = requestAnimationFrame(step);
};
if (nums.length) this.raf = requestAnimationFrame(step);
}
}
componentWillUnmount() {
const root = this.root;
if (this.raf) cancelAnimationFrame(this.raf);
if (root) { root.removeEventListener('pointermove', this.onMove); root.removeEventListener('pointerleave', this.onLeave); root.removeEventListener('click', this.onClick); root.removeEventListener('pointerdown', this.onDown); }
if (this.box) this.box.removeEventListener('scroll', this.onScroll);
if (root) root.removeEventListener('wheel', this.onWheel);
if (this.onHash) { window.removeEventListener('hashchange', this.onHash); window.removeEventListener('mouseup', this.onAux); root.removeEventListener('keydown', this.onKey); }
}
}'''
def DL(idx, blink=False):
    return f'animation-delay: {idx*1.6:.1f}ms' + (', 900ms' if blink else '')
_i=[0]
def reset(): _i[0]=0
def KA(p, tip, extra_k='', cls='', idx=None, blink=True, hk=None):
    if idx is None:
        _i[0]+=1; idx=_i[0]
    k=f"p:{p['name']} tag:{p['tag']} st:{p['st']} org:{p['org']}" + (' '+extra_k if extra_k else '')
    c='ent'+(' blink' if (blink and p['st']=='crit') else '')+(' '+cls if cls else '')
    h=f' data-hk="{hk}"' if hk else ''
    return f' class="{c}" style="{DL(idx, "blink" in c)}" data-k="{e(k)}"{h} data-tip="{e(tip)}"'
