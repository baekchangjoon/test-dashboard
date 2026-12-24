// 9 응답 점표, 10 직접 채우기
{
const lowx = l => [...low(l.filter(a => a.st !== "x")), ...l.filter(a => a.st === "x")];
/* ---------- 9. 응답 점표: API 한 줄에 응답 하나가 한 칸 ---------- */
App.add({
  id: "cells", name: "응답 점표", best: "무엇이 비었는지 응답 이름까지 바로 읽습니다.", f: "all", more: false,
  reset() { this.f = "all"; this.more = false; },
  head(D) { const l = D.apis.filter(a => a.st !== "x").flatMap(a => a.o), p = k => { const q = l.filter(o => o.k === k); return Math.round(100 * q.filter(o => o.y).length / q.length); }; return [`성공 응답은 ${p("ok")}%, 거절·오류 응답은 ${p("no")}% 확인했습니다`, "한 줄이 API 하나, 네모 하나가 코드에 적힌 응답 하나입니다. 틈 왼쪽이 성공, 오른쪽이 거절·오류입니다. 네모를 누르면 어떤 응답인지 나옵니다."]; },
  tools() { return seg("f", [["all", "전체"], ["ok", "성공이 빔"], ["no", "오류가 빔"]], this.f); },
  on(a, b) { if (a === "f") { this.f = b; this.more = false; } else this.more = true; App.repaint(a !== "f"); },
  draw(el, D) { const l = lowx(D.apis).filter(a => this.f === "all" || a.o.some(o => o.k === this.f && o.y === false)), cut = this.more ? l.length : 24; let i = 0; const sq = o => `<button class="sq ${o.y ? "f" : o.y === null ? "x" : "n"} a" style="--i:${i++}" data-o="${o.a.i}:${o.i}" aria-label="${esc(`${o.l}, ${o.y ? "확인함" : o.y === null ? "측정 안 됨" : "빈칸"}`)}"></button>`;
    el.innerHTML = `<div class="bars">${l.slice(0, cut).map(a => `<div class="row"><button class="lnk nm" data-a="${a.i}">${esc(a.s)}<small>${a.m} ${esc(a.p)}</small></button><div class="sqs"><span>${a.o.filter(o => o.k === "ok").map(sq).join("")}</span><span>${a.o.filter(o => o.k === "no").map(sq).join("")}</span></div><b>${ptxt(a)}</b></div>`).join("")}</div>${l.length > cut ? `<button class="btn" data-do="more" style="margin-top:14px">나머지 ${l.length - cut}개 더 보기</button>` : ""}`; },
  thumb(D) { return low(D.apis.filter(a => a.st !== "x")).slice(0, 7).map((a, j) => [...a.o].sort((x, y) => (x.k === "no") - (y.k === "no")).map((o, i) => `<rect x="${20 + i * 18 + (o.k === "no" ? 8 : 0)}" y="${12 + j * 21}" width="14" height="14" rx="3" class="${o.y ? "fu" : "fn"}"/>`).join("")).join(""); }
});

/* ---------- 10. 직접 채우기: 테스트를 넣어 보며 숫자가 얼마나 오르는지 본다 ---------- */
const plan = (D, how) => { const l = D.apis.filter(a => a.st !== "x"), left = new Map(l.map(a => [a, [...a.o.filter(o => !o.y)].sort((x, y) => (x.k === "no") - (y.k === "no") || x.i - y.i)])), have = new Map(l.map(a => [a, a.h])), out = [];
  if (how === "near") { [...l].sort((a, b) => (a.n - a.h) - (b.n - b.h) || a.i - b.i).forEach(a => out.push(...left.get(a))); return out; }
  if (how === "ok") { const all = low(l).flatMap(a => left.get(a)); return [...all.filter(o => o.k === "ok"), ...all.filter(o => o.k === "no")]; }
  while (true) { let b = null, q = 9; for (const a of l) if (left.get(a).length && have.get(a) / a.n < q - 1e-9) { b = a; q = have.get(a) / a.n; } if (!b) return out; out.push(left.get(b).shift()); have.set(b, have.get(b) + 1); } };
App.add({
  id: "fill", name: "직접 채우기", best: "테스트를 몇 개 더 넣으면 숫자가 얼마나 오르는지 넣어 봅니다.", how: "low", key: false,
  reset(D) { this.how = "low"; this.seq = plan(D, "low"); this.on1 = new Set(); this.set(D.fake ? 40 : 10); },
  set(n) { this.on1 = new Set(this.seq.slice(0, n)); },
  head(D) { const n = D.c.n - D.c.h; return [`빈 응답은 ${n}가지입니다. 하나씩 채워 보세요`, "네모 하나가 응답 하나, 붙어 있는 네모가 같은 API입니다. 주황 네모를 누르거나 막대를 밀면 테스트를 넣었다고 치고 숫자를 다시 셉니다."]; },
  tools() { return seg("how", [["low", "빈 API부터"], ["near", "거의 된 API부터"], ["ok", "성공 응답부터"]], this.how); },
  on(a, b, D) { if (a === "how") { const n = this.on1.size; this.how = b; this.seq = plan(D, b); this.set(n); App.repaint(true); } else if (a === "zero") { this.set(0); App.repaint(true); } },
  onOut(k) { const [a, i] = k.split(":"), o = App.D.apis[a].o[i]; if (o.y !== false) return App.openApi(o.a, o.i); this.on1.has(o) ? this.on1.delete(o) : this.on1.add(o); this.upd(App.D); },
  input(k, v) { this.set(+v); this.upd(App.D); },
  num(D) { const l = D.apis.filter(a => a.st !== "x"), h = a => a.h + a.o.filter(o => this.on1.has(o)).length; return {pct: Math.round(100 * (D.c.h + this.on1.size) / D.c.n), none: l.filter(a => !h(a)).length, full: l.filter(a => h(a) === a.n).length}; },
  upd(D) { const q = this.num(D), b = D.c, S = (k, v, was) => { $("#" + k).textContent = v; $("#" + k + "w").textContent = v === was ? "지금 그대로" : `지금 ${was}`; };
    S("v1", q.pct + "%", b.pct + "%"); S("v2", q.none + "개", b.none + "개"); S("v3", q.full + "개", b.full + "개"); $("#now").style.width = 100 * b.h / b.n + "%"; $("#add").style.width = 100 * this.on1.size / b.n + "%"; $("#cnt").textContent = `${this.on1.size}가지 더 확인하면 ${q.pct}%`; $("#many").value = this.on1.size;
    $$("#stage [data-o]").forEach(x => { const [a, i] = x.dataset.o.split(":"), o = D.apis[a].o[i], on = this.on1.has(o); if (o.y === false) { x.classList.toggle("add", on); x.classList.toggle("n", !on); x.setAttribute("aria-pressed", on); } }); },
  draw(el, D) { const max = D.c.n - D.c.h;
    el.innerHTML = `<div class="tri"><p><b id="v1"></b>전체 커버리지<small id="v1w"></small></p><p><b id="v2"></b>테스트 없는 API<small id="v2w"></small></p><p><b id="v3"></b>모두 확인한 API<small id="v3w"></small></p></div>
<div class="stick"><div class="meter" aria-hidden="true"><i id="now"></i><i id="add"></i></div>
<label class="fld wide"><b id="cnt" aria-live="polite"></b><input type="range" id="many" data-in="many" min="0" max="${max}" value="${this.on1.size}" aria-label="더 확인할 응답 수"></label></div>
<p class="key"><span><i class="f"></i>이미 확인</span><span><i class="add"></i>넣어 본 테스트</span><span><i class="n"></i>빈칸</span></p>
<div class="tank">${D.doms.filter(d => d.c.known).map((d, k) => `<section><h3>${esc(d.d)}</h3><div class="grp">${d.l.filter(a => a.st !== "x").map(a => `<div class="api"><button class="lnk" data-a="${a.i}">${esc(a.s)}</button><span>${a.o.map(o => `<button class="sq ${o.y ? "f" : "n"}" data-o="${a.i}:${o.i}" aria-label="${esc(a.s + ", " + o.l)}"></button>`).join("")}</span></div>`).join("")}</div></section>`).join("")}</div>`; this.upd(D); },
  thumb(D) { const b = D.c, w = 264, x = w * b.h / b.n; return `<text x="150" y="70" class="mid s40">${b.pct}% → ?</text><rect x="18" y="96" width="${w}" height="30" rx="8" class="missT"/><rect x="18" y="96" width="${n1(x + 60)}" height="30" rx="8" class="q2"/><rect x="18" y="96" width="${n1(x)}" height="30" rx="8" class="fu"/><circle cx="${n1(18 + x + 60)}" cy="111" r="17" class="bgf edge2"/>`; }
});
}
