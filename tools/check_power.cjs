// Hold out every move of one linked club at once. This tests the league
// adjustment, keeping the local game histories and match windows fixed.
const groupsFor = require('../power.js');
const feeds = ['playfootball','london5','vauxhall','powerleague','london-extra']
  .map(name=>require('../data/'+name+'/comparison.json'));

function predict(group, held) {
  const club = new Set([held.a,held.b]);
  for (const team of club) {
    for (const e of group.moves) if (team===e.a || team===e.b) {
      club.add(e.a);
      club.add(e.b);
    }
  }
  const remaining = group.moves.filter(e=>!club.has(e.a) && !club.has(e.b));
  const ids = new Set([held.a.id]);
  for (const id of ids) {
    for (const e of remaining) if (id===e.a.id || id===e.b.id) {
      ids.add(e.a.id);
      ids.add(e.b.id);
    }
  }
  if (!ids.has(held.b.id)) return null;
  const offsets = Object.fromEntries([...ids].map(i=>[i,0]));
  const links = new Map([...ids].map(id=>[id,remaining.filter(e=>e.a.id===id||e.b.id===id)]));
  for (let step=0;step<300;step++) {
    let change=0;
    for (const id of ids) {
      let sum=0, weight=0.1;
      for (const e of links.get(id)) {
        sum+=e.weight*(e.a.id===id ? offsets[e.b.id]-e.diff : offsets[e.a.id]+e.diff);
        weight+=e.weight;
      }
      change=Math.max(change,Math.abs(offsets[id]-sum/weight));
      offsets[id]=sum/weight;
    }
    if (change<0.0001) break;
  }
  return offsets[held.b.id]-offsets[held.a.id];
}

for (const infer of [true,false]) {
  const all=[];
  for (const size of [5,6,7]) {
    const sample=[];
    for (const group of groupsFor(feeds,size,infer)) {
      for (const move of group.moves) {
        const estimate=predict(group,move);
        if (estimate===null) continue;
        sample.push([Math.abs(move.diff),Math.abs(move.diff-estimate)]);
      }
    }
    all.push(...sample);
    report(size,sample);
  }
  report(infer?'With name matches':'Verified links only',all);
}
function report(label,sample) {
  const mae=i=>sample.length ? (sample.reduce((s,row)=>s+row[i],0)/sample.length).toFixed(2) : null;
  console.log({label,moves:sample.length,baselineMAE:mae(0),adjustedMAE:mae(1)});
}
