const assert=require('node:assert/strict');
const {combine,sortRecords,decode}=require('../records.js');
const ratings=require('../record-ratings.js');
const groupsFor=require('../power.js');
const feeds=['playfootball','london5','vauxhall','powerleague','london-extra'].map(n=>require('../data/'+n+'/comparison.json'));
const rows=[...decode(require('../data/club-records.json')),...feeds[3].records,...feeds[4].records];
ratings.attach(rows,feeds,...['clapham-ratings','arthurian','amateur-ratings','west-jam'].map(n=>require('../data/'+n+'.json')),groupsFor);
const jam=rows.filter(r=>r.provider==='PlayFootball'?r.clubId==='44810':r.id==='west jam'||r.provider==='Powerleague'&&r.id==='3102005');
const [all]=combine(jam);
const west=require('../data/west-jam.json');
assert.equal(all.p,west.games.length);
const vaux=west.games.filter(g=>g[1]==='3000009');
assert.equal(vaux.length,9);
const [five]=combine(jam.filter(r=>r.provider==='Powerleague'));
assert.deepEqual([five.p,five.w,five.d,five.l,five.gf,five.ga],[9,6,2,1,60,35]);
assert(west.skipped.some(g=>g[0]==='2022-01-13'&&g[1]==='Black Magic'));
const formats=[5,6,7].map(f=>combine(jam.filter(r=>r.format===f))[0]);
assert.equal(all.p,formats.reduce((s,r)=>s+r.p,0));
assert.equal(all.peak,Math.max(...formats.map(r=>r.peak)));
assert.equal(combine(jam,'team').length,4);
for(const metric of ['elo','strength','power']){
  assert.equal(all[metric+'Games'],all.p);
  const average=formats.reduce((sum,t)=>sum+t[metric]*t.p,0)/all.p;
  assert(Math.abs(all[metric]-average)<=1);
  assert.equal(sortRecords([{[metric]:null},all],metric,1)[0],all);
}
const [oval]=combine(jam.filter(r=>r.division==="Oval Wednesday 7's"));
const team=feeds[0].teams[3786].find(t=>t.club===44810);
assert.equal(oval.elo,team.elo);
assert.equal(oval.strength,team.strength);
assert.equal(oval.peakDate,team.date);
const group=groupsFor(feeds,7,true).find(g=>g.ids.has('3786'));
assert.equal(oval.power,Math.round(team.strength+group.levels.find(l=>l.id==='3786').offset));
for(const t of combine(rows)){
  for(const metric of ['elo','power','strength']){
    assert(t[metric+'Games']<=t.p);
    assert.equal(t[metric]===null,t[metric+'Games']===0);
  }
}
console.log('Club rating and format checks passed');
const scores=require('../data/london-extra/fixtures.json');
const city=feeds[4];
let games=0;
for(const [id,l] of Object.entries(city.leagues)){
  const records=city.records.filter(r=>r.division===l.name&&r.provider===l.provider);
  assert.equal(records.reduce((n,r)=>n+r.p,0),2*l.games);
  assert.equal(records.reduce((n,r)=>n+r.gf-r.ga,0),0);
  assert.equal(scores[id].matches.length,l.games);
  for(const r of records){
    assert.equal(r.p,r.w+r.d+r.l);
    assert.equal(r.rating.games,r.p);
    if(l.format)assert(Number.isFinite(r.rating.power));else assert.equal(r.rating.power,null);
  }
  games+=l.games;
}
assert.equal(games,city.status.rated);
console.log('London results and ratings passed',games);
const vx=feeds[2];
assert.equal(vx.scheduled.length,4);
assert(vx.scheduled.every(([date,h,a])=>[h,a].includes('West Jam')&&!vx.jam.some(g=>g[0]===date)));
assert.equal(vx.jam.length,5);
const vauxRows=rows.filter(r=>r.provider==='PlayFiveASide'&&r.division==='Vauxhall Thursday 6-a-side');
assert.equal(vauxRows.reduce((n,r)=>n+r.p,0),vx.status.rated*2);
for(const r of vauxRows)assert.equal(r.rating.covered,r.rating.games);
