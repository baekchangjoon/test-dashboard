const fs=require('fs');
const src=fs.readFileSync('vendor/d3-hierarchy.min.js','utf8');
const m={exports:{}};(new Function('module','exports','define',src))(m,m.exports,undefined);const d3=m.exports;
const S=JSON.parse(fs.readFileSync('data/synth.json','utf8'));
const V=JSON.parse(fs.readFileSync('data/vdata.json','utf8'));
const OUT={};
for (const t of S.tags.map(x=>x[0])) {
const vs=S.projects.filter(p=>p.tag===t), us=V.U.filter(p=>p.tag===t);
const all=vs.concat(us).map(p=>p.ncloc).filter(x=>x).sort((a,b)=>a-b); const md=all[Math.floor(all.length/2)];
const out={md};
for (const est of [false,true]) {
  if (est && !V.EST[t]) continue;
  const kids=[{name:'v',children:vs.map(p=>({name:p.name,value:p.ncloc||md}))},{name:'u',children:us.map(p=>({name:p.name,value:p.ncloc||md}))}];
  if (est) kids.push({name:'e',children:[{name:'est',value:(V.EST[t]-vs.length-us.length)*md}]});
  const h=d3.hierarchy({name:'r',children:kids}).sum(d=>d.value||0).sort((a,b)=>a.depth===1?({v:0,u:1,e:2})[a.data.name]-({v:0,u:1,e:2})[b.data.name]:b.value-a.value);
  d3.treemap().size([1000,620]).paddingOuter(0).paddingInner(d=>d.depth===0?8:2).tile((n,a,b,c,d)=>(n.depth===0?d3.treemapSliceDice:d3.treemapSquarify)(n,a,b,c,d))(h);
  out[est?'est':'base']=h.descendants().filter(n=>n.depth>=1).map(n=>({name:n.data.name,depth:n.depth,x0:n.x0,y0:n.y0,x1:n.x1,y1:n.y1}));
}
OUT[t]=out;
}
fs.writeFileSync('data/plyt.json',JSON.stringify(OUT));console.log(Object.keys(OUT));
