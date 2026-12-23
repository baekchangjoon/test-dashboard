const fs=require('fs');
const src=fs.readFileSync('vendor/d3-hierarchy.min.js','utf8');
const m={exports:{}};(new Function('module','exports','define',src))(m,m.exports,undefined);const d3=m.exports;
const S=JSON.parse(fs.readFileSync('data/synth.json','utf8'));
const V=JSON.parse(fs.readFileSync('data/vdata.json','utf8'));
const tags=S.tags.map(t=>t[0]);
const med=(a)=>{a=a.slice().sort((x,y)=>x-y);return a.length?a[Math.floor(a.length/2)]:5000;};
const out={};
for (const withEst of [false,true]) {
  const root={name:'root',children:tags.map(t=>{
    const vs=S.projects.filter(p=>p.tag===t), us=V.U.filter(p=>p.tag===t);
    const md=med(vs.concat(us).map(p=>p.ncloc).filter(x=>x));
    const kids=[{name:'v:'+t,children:vs.map(p=>({name:p.name,value:p.ncloc||md}))},{name:'u:'+t,children:us.map(p=>({name:p.name,value:p.ncloc||md}))}];
    const known=vs.length+us.length;
    if (withEst && V.EST[t]) kids.push({name:'e:'+t,children:[{name:'est:'+t,value:(V.EST[t]-known)*md}]});
    return {name:t,children:kids};
  })};
  const h=d3.hierarchy(root).sum(d=>d.value||0).sort((a,b)=>{ // keep group order v,u,e; inside by size
    if (a.depth===2) return ({v:0,u:1,e:2})[a.data.name[0]]-({v:0,u:1,e:2})[b.data.name[0]];
    return b.value-a.value;});
  d3.treemap().size([880,640]).paddingOuter(3).paddingTop(d=>d.depth===1?34:(d.depth===2?2:2)).paddingInner(d=>d.depth===1?4:1).tile((n,a,b,c,d)=>(n.depth===1?d3.treemapBinary:d3.treemapSquarify)(n,a,b,c,d))(h);
  out[withEst?'est':'base']=h.descendants().map(n=>({name:n.data.name,depth:n.depth,x0:+n.x0.toFixed(1),y0:+n.y0.toFixed(1),x1:+n.x1.toFixed(1),y1:+n.y1.toFixed(1),value:n.value}));
}
fs.writeFileSync('data/vlayout.json',JSON.stringify(out));
console.log(out.base.length,out.est.length);
