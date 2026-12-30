'use strict';
const providers=['playfootball','london5','vauxhall','powerleague','london-extra'];
const london=/^(Islington|Brixton|Mile End|Archbishops|Whitechapel|Gunnersbury|Old Street|Oval|Elephant & Castle|South Kensington|Bermondsey|Battersea|Kennington|London Bridge|Blackfriars|Euston|Shoreditch|Aldgate|Kentish Town|Waterloo|Marlborough)/;
function groupsFor(data,format,infer){
  const L={},people=[],byKey=new Map(),edges=[];
  function index(key,p){
    if(!byKey.has(key))byKey.set(key,[]);
    byKey.get(key).push(p);
  }
  data.forEach(({leagues,teams},source)=>{
    for(const [id,l] of Object.entries(leagues)){
      if(l.format!==format||(!source&&!london.test(l.name)))continue;
      L[id]={...l,id,offset:0,links:[]};
      for(const t of teams[id]){
        const p={...t,id,source,root:people.length};
        people.push(p);
        if(t.games<5)continue;
        index('name'+t.name.normalize('NFKC').trim().toLowerCase().replace(/\s+/g,' '),p);
        for(const k of t.ids)index(source+'-'+k,p);
        if(source===0&&t.ids.some(k=>[42688,44810,46397].includes(k)))index('jam',p);
      }
    }
  });
  const used=new Set();
  const root=p=>people[p.root]===p?p:p.root===(people[p.root].root)?people[p.root]:root(people[p.root]);
  for(const [key,bucket] of [...byKey].sort(([a],[b])=>Number(a.startsWith('name'))-Number(b.startsWith('name')))){
    const name=key.startsWith('name');
    if(bucket.length<2||name&&!infer)continue;
    bucket.sort((a,b)=>a.first.localeCompare(b.first));
    if(name&&bucket.some((b,i)=>i&&bucket[i-1].last>=b.first))continue;
    for(let i=1;i<bucket.length;i++){
      const a=bucket[i-1],b=bucket[i],days=(Date.parse(b.first)-Date.parse(a.last))/86400000;
      const pair=people.indexOf(a)+'/'+people.indexOf(b);
      if(a.id===b.id||used.has(pair)||!(days>0&&days<=180))continue;
      if(/women|ladies/i.test(L[a.id].name)!==/women|ladies/i.test(L[b.id].name))continue;
      used.add(pair);
      const x=a.matched?.[b.id],y=b.matched?.[a.id];
      const equal=x&&y&&x.w+x.d+x.l===y.w+y.d+y.l;
      const n=equal?x.w+x.d+x.l:Math.min(a.games,b.games);
      const diff=equal?x.strength-y.strength:a.strength-b.strength;
      const weight=Math.min(n/30,1)*(name ? .25 : 1);
      const e={a,b,days,diff,weight,sample:equal?n+' each':a.games+' / '+b.games,kind:name?'Inferred name':key==='jam'?'Confirmed rename':'Team ID'};
      edges.push(e);
      L[a.id].links.push(e);L[b.id].links.push(e);
      root(a).root=root(b).root;
    }
  }
  // Coordinate descent for weighted squared transfer residuals + 0.1 sum(offset²).
  const leagues=Object.values(L);
  for(let k=0;k<300;k++){
    let change=0;
    for(const l of leagues){
      let total=0,w=.1;
      for(const e of l.links){
        total+=e.weight*(e.a.id===l.id?L[e.b.id].offset-e.diff:L[e.a.id].offset+e.diff);
        w+=e.weight;
      }
      change=Math.max(change,Math.abs(l.offset-total/w));l.offset=total/w;
    }
    if(change<.0001)break;
  }
  const groups=[];
  for(const l of leagues){
    if(l.grouped)continue;
    const ids=new Set([l.id]);
    for(const id of ids)for(const e of L[id].links){ids.add(e.a.id);ids.add(e.b.id);}
    const clubs=new Map();
    for(const t of people){
      if(!ids.has(t.id))continue;
      const k=root(t);
      if(!clubs.has(k))clubs.set(k,[]);
      clubs.get(k).push(t);
    }
    const rows=[...clubs.values()].map(list=>{
      const t=list.sort((a,b)=>b.last.localeCompare(a.last))[0];
      return {...t,linkedGames:list.reduce((sum,p)=>sum+p.games,0),names:[...new Set(list.map(p=>p.name))],power:t.strength+L[t.id].offset,league:L[t.id].name};
    }).sort((a,b)=>b.power-a.power||a.name.localeCompare(b.name));
    const levels=[...ids].map(id=>L[id]).sort((a,b)=>b.offset-a.offset);
    levels.forEach(v=>v.grouped=true);
    groups.push({ids,levels,rows,moves:edges.filter(e=>ids.has(e.a.id))});
  }
  return groups.sort((a,b)=>Number(b.ids.has('3786'))-Number(a.ids.has('3786'))||b.ids.size-a.ids.size||b.rows.length-a.rows.length);
}
if(typeof document==='undefined')module.exports=groupsFor;
else if(document.getElementById('currentOnly')){
  const el=id=>document.getElementById(id);
  let groups,data,cutoff;
  const rosters=new Map();
  function current(t){
    if(['3787','3792','4003','2000001'].includes(t.id)||/\(ended\)/i.test(t.league))return false;
    if(rosters.has(t.id))return rosters.get(t.id).has(t.name);
    return Date.parse(t.last)>=cutoff;
  }
  function row(id,values,head=false){
    const tr=el(id).insertRow();
    values.forEach(v=>{
      const cell=document.createElement(head?'th':'td');
      cell.append(v);tr.append(cell);
    });
  }
  function link(id,label,team){
    const a=document.createElement('a');a.href='compare.html?league='+id+(team?'&team='+encodeURIComponent(team):'');a.textContent=label;return a;
  }
  const signed=x=>(Math.round(x)>0?'+':'')+Math.round(x);
  function rebuild(){
    const prev=groups?.[el('group').value];
    const requested=new URLSearchParams(location.search).get('league');
    const old=(!prev||prev.ids.has(requested))?requested:prev.ids.has('3786')?'3786':prev.levels[0]?.id;
    groups=groupsFor(data,+el('format').value,el('mode').value==='all');
    el('group').replaceChildren();
    groups.forEach((g,i)=>{
      const names=g.levels.map(l=>l.name);
      el('group').add(new Option((names.length===1?'Local · ':names.length+' leagues · ')+names.slice(0,2).join(' / ')+(names.length>2?' and '+(names.length-2)+' more':''),i));
      if(g.ids.has(old))el('group').value=i;
    });
    show();
  }
  function show(){
    const {levels,moves,rows}=groups[el('group').value];
    const names=Object.fromEntries(levels.map(l=>[l.id,l.name]));
    el('title').textContent=levels.length===1?levels[0].name:levels.length+' connected leagues · '+el('format').value+'-a-side';
    el('status').textContent=rows.length+' teams · '+moves.length+(moves.length===1?' move · ':' moves · ')+moves.filter(e=>e.kind==='Inferred name').length+' inferred by name'+(moves.length===1?' · Provisional comparison based on one team':!moves.length?' · Local only':'');
    el('count').textContent='View moves ('+moves.length+')';
    for(const id of ['levels','moves'])el(id).replaceChildren();
    row('levels',['League','Adjustment','Moves','Evidence'],true);
    levels.forEach(l=>row('levels',[link(l.id,l.name),signed(l.offset),l.links.length,!l.links.length?'Local':l.links.length===1?'One move':l.links.every(e=>e.kind==='Inferred name')?'Names only':'Multiple moves']));
    row('moves',['Team','From','To','Games','Gap','Implied change','Evidence'],true);
    for(const e of moves)row('moves',[[...new Set([e.a.name,e.b.name])].join(' → '),names[e.a.id],names[e.b.id],e.sample,e.days+' days',signed(e.diff),e.kind]);
    filter();
  }
  function filter(){
    const q=el('find').value.trim().toLowerCase();
    el('teams').replaceChildren();
    row('teams',['Rank','Team','Power','Local strength','League','League games','All linked games','Last played'],true);
    const all=groups[el('group').value].rows;
    const only=el('currentOnly').checked;
    const pool=only?all.filter(current):all;
    pool.forEach((t,i)=>{
      if(!t.names.some(n=>n.toLowerCase().includes(q)))return;
      row('teams',[i+1,link(t.id,t.names.join(' / '),t.name),Math.round(t.power),t.strength,t.league,t.games+(t.games<10?' · provisional':''),t.linkedGames,t.last]);
    });
    const visible=el('teams').rows.length-1;
    el('shown').textContent='Showing '+visible+' of '+pool.length+(only?' current teams.':' teams including former members.');
    el('empty').hidden=visible>0;
    el('empty').textContent=pool.length?'No teams match this search.':'No current teams in this group. Untick “Current teams only” to see historical teams.';
  }
  async function roster(id,name){
    try{
      const res=await fetch('data/'+name+'-ratings.json?v=exclude8v1');
      if(!res.ok)return;
      const d=await res.json();
      rosters.set(id,new Set(d.teams.filter(t=>t.active).map(t=>t.name)));
    }catch{ /* Use the activity window if a local team list is unavailable. */ }
  }
  Promise.all([roster('3786','oval'),roster('4004','marlborough'),
    Promise.all(providers.map(p=>fetch('data/'+p+'/comparison.json?v=pf20261230b10').then(r=>r.json()))) ]).then(([,,d])=>{
    data=d;
    const requested=new URLSearchParams(location.search).get('league');
    const format=d.find(p=>p.leagues[requested])?.leagues[requested]?.format;
    if([5,6,7,9,11].includes(format))el('format').value=String(format);
    const latest=Math.max(...d.map(p=>Date.parse(p.status.date)||0));
    cutoff=latest-28*86400000;
    rebuild();
    el('currentOnly').onchange=filter;
    el('find').oninput=filter;el('group').onchange=show;
    el('format').onchange=el('mode').onchange=rebuild;
  }).catch(e=>{console.error(e);el('title').textContent='Could not load results. Please refresh.';});
}
