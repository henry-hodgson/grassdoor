/* Match archive records to a rating once, even when a team has several season rows. */
(function(){
  'use strict';
  const metrics=['elo','strength','power'];
  const key=(...parts)=>JSON.stringify(parts);
  const norm=s=>s.trim().normalize('NFKC').toLowerCase();
  const providers=['PlayFootball','London 5-a-side','PlayFiveASide','Powerleague','Leisure Leagues'];
  function attach(rows,feeds,cj,arthur,amateur,west,groupsFor){
    const idx=new Map(), offsets=new Map(), byGames=new Map();
    const leagues=feeds.map(d=>d||{leagues:{},teams:{}});
    for(const f of [5,6,7,9,11]){
      for(const g of groupsFor(leagues,f,true))for(const l of g.levels)offsets.set(l.id,l.offset);
    }
    for(const [j,d] of leagues.entries()){
      for(const [league,teams] of Object.entries(d.teams)){
        const div=d.leagues[league].name;
        for(const t of teams){
          const rating={...t,power:offsets.has(league)?t.strength+offsets.get(league):null,covered:0};
          if(j===2)idx.set(key(providers[j],norm(t.name)),rating);
          else for(const id of [...t.ids,t.ids.slice().sort((a,b)=>a-b).join(',')]){
            const ref=key(d.leagues[league].provider||providers[j],div,String(id));
            idx.set(ref,rating);
            const exact=key(ref,t.games);
            if(!byGames.has(exact))byGames.set(exact,new Set());
            byGames.get(exact).add(rating);
          }
        }
      }
    }
    for(const t of cj?.teams||[])idx.set(key('Football567',t.id),{...t,games:t.matches,date:t.peakDate,covered:0});
    for(const t of arthur?.teams||[]){
      idx.set(key('Arthurian League',norm(t.name)),{...t,power:t.strength,strength:null,covered:0,whole:true});
    }
    for(const d of amateur?.datasets||[]){
      if(d.provider==='Arthurian League'&&!/cup/i.test(d.label))continue;
      for(const g of d.groups)for(const t of g.teams){
        idx.set(key(d.provider,g.division,g.season,norm(t.name)),{...t,covered:0,whole:true});
      }
    }
    for(const r of rows){
      let rating;
      if(r.provider==='Arthurian League'&&r.kind==='League'||r.provider==='PlayFiveASide'&&r.division==='Vauxhall Thursday 6-a-side'){
        rating=idx.get(key(r.provider,norm(r.team)));
      }else if(r.provider==='Football567'){
        rating=idx.get(key(r.provider,r.id));
      }else if(r.provider==='Rocks Lane'&&r.id==='west jam'){
        const games=(west?.games||[]).filter(g=>west.leagues[g[1]]===r.division+' · S'+r.season.split(' ').pop());
        if(games.length===r.p)r.rocks=games;
      }else if(providers.includes(r.provider)){
        const ref=key(r.provider,r.division,r.id);
        const hits=byGames.get(key(ref,r.p));
        rating=hits?(hits.size===1?[...hits][0]:null):idx.get(ref);
        if(r.provider==='PlayFootball'&&r.id==='44810'){
          rating=['42688','44810','46397'].map(id=>idx.get(key(r.provider,r.division,id))).find(Boolean);
        }
      }else rating=idx.get(key(r.provider,r.division,r.season,norm(r.team)));
      if(rating){
        rating.covered+=r.p;
        r.rating=rating;
      }
    }
  }

  // Only West Jam's fixtures survived in this extract. Opponent histories are partial.
  function replay(games){
    const elo=new Map(),prior=new Map(),sample=[];
    let peak=1500,date=null;
    for(const [day,,home,x,y,away] of games.slice().sort((a,b)=>a[0].localeCompare(b[0]))){
      const opp=home==='West Jam'?away:home;
      const score=(1+Math.sign(x-y)*(home==='West Jam'?1:-1))/2;
      const a=elo.get('West Jam')??1500,b=elo.get(opp)??1500;
      const delta=32*(score-1/(1+10**((b-a)/400)));
      sample.push([score,b,(prior.get(opp)||0)<10 ? .5 : 1]);
      prior.set(opp,(prior.get(opp)||0)+1);
      elo.set('West Jam',a+delta);elo.set(opp,b-delta);
      if(a+delta>peak){peak=a+delta;date=day;}
    }
    let lo=0,hi=4000;
    for(let i=0;i<32;i++){
      const m=(lo+hi)/2;
      const err=sample.reduce((s,[score,b,w])=>s+w*(score-1/(1+10**((b-m)/400))),0);
      if(err>(m-1500)*400/Math.LN10/40000)lo=m;else hi=m;
    }
    const strength=Math.round((lo+hi)/2);
    return {elo:Math.round(elo.get('West Jam')),strength,power:strength,peak:Math.round(peak),date,games:games.length,covered:games.length};
  }
  function aggregate(t){
    if(t.rocks.length)t.snapshots.set(replay(t.rocks),t.rocks.length);
    const sums={elo:0,strength:0,power:0};
    const counts={elo:0,strength:0,power:0};
    let peak=null,peakDate=null;
    for(const [r,played] of t.snapshots){
      // Never assign a full-league rating to a filtered subset of its seasons.
      if(played!==r.covered||r.games>played||(!r.whole&&r.games!==played))continue;
      for(const k of metrics){
        const n=k==='elo'?(r.dated??r.games):r.games;
        if(Number.isFinite(r[k])&&n>0){sums[k]+=n*r[k];counts[k]+=n;}
      }
      if(Number.isFinite(r.peak)&&(peak===null||r.peak>peak||r.peak===peak&&r.date&&(!peakDate||r.date<peakDate))){
        peak=r.peak;peakDate=r.date||null;
      }
    }
    for(const k of metrics){
      t[k]=counts[k]?Math.round(sums[k]/counts[k]):null;
      t[k+'Games']=counts[k];
    }
    t.peak=peak===null?null:Math.round(peak);
    t.peakDate=peakDate;
    t.provisional=!!t.rocks.length;
    delete t.snapshots;delete t.rocks;
    return t;
  }
  const api={attach,aggregate};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  else window.recordRatings=api;
})();
