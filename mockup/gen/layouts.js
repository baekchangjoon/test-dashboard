const fs=require('fs');
const src=fs.readFileSync('vendor/d3-hierarchy.min.js','utf8');
const m={exports:{}};(new Function('module','exports','define',src))(m,m.exports,undefined);const d3=m.exports;
const S=JSON.parse(fs.readFileSync('data/synth.json','utf8'));
const W={crit:9,warn:3,none:1,good:1};
const tags=S.tags.map(t=>t[0]);
// pack
let root={name:'root',children:tags.map(t=>({name:t,children:S.projects.filter(p=>p.tag===t).map(p=>({name:p.name,value:W[p.st]}))}))};
let h=d3.hierarchy(root).sum(d=>d.value||0).sort((a,b)=>b.value-a.value);
d3.pack().size([860,780]).padding(d=>d.depth===0?14:2)(h);
const pack=h.descendants().map(n=>({name:n.data.name,depth:n.depth,x:+n.x.toFixed(1),y:+n.y.toFixed(1),r:+n.r.toFixed(2)}));
// treemap
root={name:'root',children:tags.map(t=>({name:t,children:S.projects.filter(p=>p.tag===t).map(p=>({name:p.name,value:p.ncloc||2000}))}))};
h=d3.hierarchy(root).sum(d=>d.value||0).sort((a,b)=>b.value-a.value);
d3.treemap().size([880,640]).paddingOuter(3).paddingTop(d=>d.depth===1?20:3).paddingInner(1).tile(d3.treemapSquarify)(h);
const tree=h.descendants().map(n=>({name:n.data.name,depth:n.depth,x0:+n.x0.toFixed(1),y0:+n.y0.toFixed(1),x1:+n.x1.toFixed(1),y1:+n.y1.toFixed(1)}));
// partition org->tag->status
const orgs=S.orgs.map(o=>o[0]);
root={name:'root',children:orgs.map(o=>({name:o,children:tags.map(t=>({name:t,children:['crit','warn','none','good'].map(s=>({name:s,value:S.projects.filter(p=>p.org===o&&p.tag===t&&p.st===s).length})).filter(c=>c.value>0)})).filter(c=>c.children.length)}))};
h=d3.hierarchy(root).sum(d=>d.value||0);
d3.partition().size([2*Math.PI,4])(h);
const part=h.descendants().map(n=>({name:n.data.name,depth:n.depth,x0:n.x0,x1:n.x1,value:n.value,path:n.ancestors().map(a=>a.data.name).reverse().slice(1)}));
fs.writeFileSync('data/layouts.json',JSON.stringify({pack,tree,part}));
console.log(pack.length,tree.length,part.length);
