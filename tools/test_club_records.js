const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {decode,combine,sortRecords}=require('../records.js');
const rows=decode(JSON.parse(fs.readFileSync(path.join(__dirname,'../data/club-records.json'),'utf8')));
assert(rows.length>3000);
for(const r of rows) {
  assert(r.p>=0&&Number.isInteger(r.p));
  if(r.w!==null)assert.equal(r.p,r.w+r.d+r.l);
  assert.equal(r.gf===null,r.ga===null);
  if(r.gf!==null)assert(r.gf>=0&&r.ga>=0);
  assert(r.source.startsWith('https://'));
}
for(const view of ['club','team']) {
  const groups=combine(rows,view);
  assert.equal(groups.reduce((s,t)=>s+t.p,0),rows.reduce((s,r)=>s+r.p,0));
  for(const g of groups)if(g.w!==null)assert.equal(g.p,g.w+g.d+g.l);
  const west=groups.find(r=>r.name==='AFC Jest Wam / West Jam');
  assert.deepEqual([west.p,west.w,west.d,west.l,west.gf],[126,71,15,40,null]);
  const sorted=sortRecords(groups,'gf',-1);
  assert(sorted[0].gf!==null&&sorted.at(-1).gf===null);
}
const a=rows.find(r=>r.gf!==null&&r.p>0);
const b={...a,gf:null,ga:null,w:null,d:null,l:null};
const [combined]=combine([a,b]);
assert.equal(combined.p,2*a.p);assert.equal(combined.w,null);assert.equal(combined.gf,null);
assert.equal(combined.goalP,a.p);assert.equal(combined.outcomeP,a.p);
assert.equal(combine([a,{...a,provider:'Other provider'}]).length,2);
assert.equal(combine([a,{...a,format:5}]).length,2);
console.log('Club records aggregation tests passed.');
