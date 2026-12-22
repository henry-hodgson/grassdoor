'use strict';
const el=id=>document.getElementById(id);
const fmt=n=>n.toLocaleString('en-GB');
const option=(select,label,value)=>select.add(new Option(label,value));
let snapshots=[];
const params=new URLSearchParams(location.search);
const archiveKey=d=>d.label.startsWith('Arthurian recent league')?'arthurian-recent':d.label.startsWith('Arthurian recent cups')?'arthurian-other-cups':d.label.startsWith('Arthurian recent connected')?'arthurian-recent-combined':d.label.startsWith('Arthurian 2022/23 ·')?'arthurian-combined':d.label.startsWith('Arthurian')?'arthurian':d.label.startsWith('Arthur Dunn')?'arthurian-cup':d.label.startsWith('SAL 2024/25')?'sal-2024':d.label.includes('open-age')?'sal-combined':'sal';
const groupOrder=g=>{const order=['Premier Division','Senior Division 1','Division One','Division Two','Division Three','Division Four','Division Five'];const i=order.indexOf(g.division);return i<0?100:i;};
function selectedArchive(){return archiveKey(snapshots[Number(el('dataset').value)]);}
function updateNav(){
  const key=selectedArchive();
  document.querySelectorAll('[data-archive]').forEach(a=>{
    const active=a.dataset.archive===key||(a.dataset.archive==='sal'&&key.startsWith('sal'));
    if(active)a.setAttribute('aria-current','true');else a.removeAttribute('aria-current');
  });
}
function selectInitial(){
  const key=params.get('league')||'arthurian-recent';
  const index=snapshots.findIndex(d=>archiveKey(d)===key);
  el('dataset').value=String(index>=0?index:0);
}

function setGroups(){
  const d=snapshots[Number(el('dataset').value)];
  el('group').replaceChildren();
  el('group').parentElement.firstChild.textContent=d.all?'Last division':'Season and division';
  el('order').replaceChildren();
  option(el('order'),d.all?'Power rating':'Estimated rating','strength');
  option(el('order'),'Recorded Elo','elo');
  if(d.all){
    option(el('order'),'Peak Elo','peak');
    option(el('group'),'All divisions','');
    [...new Set(d.coverage.slice().sort((a,b)=>a.tier-b.tier).map(c=>c.division))].forEach(v=>option(el('group'),v,v));
    updateNav();render();return;
  }
  const indices=d.groups.map((g,i)=>({g,i})).sort((a,b)=>b.g.season.localeCompare(a.g.season)||groupOrder(a.g)-groupOrder(b.g)||a.g.division.localeCompare(b.g.division,'en-GB',{numeric:true}));
  indices.forEach(({g,i})=>option(el('group'),g.season+' · '+g.division+' · '+fmt(g.games)+' games',String(i)));
  el('order').value=d.dated?'elo':'strength';
  updateNav();
  el('order').querySelector('[value="elo"]').disabled=!d.dated;
  if(!d.dated)el('order').value='strength';
  render();
}
function addCell(row,value,tag='td'){
  const c=document.createElement(tag);c.textContent=value;row.append(c);
}
function render(){
  const d=snapshots[Number(el('dataset').value)]; if(d.all)return unified(d);const g=d.groups[Number(el('group').value)];
  if(!g)return;
  el('groupTitle').textContent=d.label.split(' score grids')[0].split(' dated results')[0]+' — '+g.season+' · '+g.division;
  el('status').textContent=fmt(g.games)+' scored matches · '+fmt(g.teams.length)+' teams · '+(d.dated?g.first+' to '+g.last:'Match dates unavailable — estimated Elo-scale rating');
  const order=el('order').value,q=el('search').value.trim().toLowerCase();
  el('ratingNote').textContent=(d.partial?'Partial, club-centred coverage: these ratings reflect recorded matches only, not a complete league table. ':'')+(d.dated?'Recorded Elo is replayed in match-date order within this group (starts at 1,500). The estimated rating is an independent opponent-adjusted model.':'Estimated rating uses an opponent-adjusted model on the 1,500 Elo scale. Match dates are missing, so chronological Elo and peak Elo cannot be calculated reliably.');
  const metrics=d.dated?(order==='elo'?['elo','peak','strength']:['strength','elo','peak']):['strength'];
  const labels={strength:'Estimated rating (Elo scale)',elo:'Recorded Elo',peak:'Peak Elo'};
  
  const h=document.createElement('tr');
  ['Rank','Team',...metrics.map(m=>labels[m]),'Games','W','D','L','Sample'].forEach(v=>addCell(h,v,'th'));
  el('headers').replaceChildren(h);el('rows').replaceChildren();
  const sorted=[...g.teams].sort((a,b)=>b[order]-a[order]||a.name.localeCompare(b.name));
  let shown=0;
  sorted.forEach((t,i)=>{
    if(!t.name.toLowerCase().includes(q))return;
    const tr=document.createElement('tr');
    [i+1,t.name,...metrics.map(m=>t[m]),t.games,t.wins,t.draws,t.losses,t.games<10?'Provisional':'10+ games'].forEach(v=>addCell(tr,v));
    el('rows').append(tr);shown++;
  });
  el('empty').hidden=shown>0;
}
Promise.all(['amateur-ratings','arthurian'].map(n=>fetch('data/'+n+'.json?v=unified1').then(r=>r.json()))).then(([data,league])=>{
  league.label='Arthurian League · All seasons';
  league.all=true;
  audit(league);
  data.datasets=data.datasets.filter(d=>!['arthurian','arthurian-recent'].includes(archiveKey(d)));
  data.pools=data.pools.filter(d=>archiveKey(d).startsWith('sal'));
  snapshots=[league,...data.datasets,...(data.pools||[])];
  const total=data.datasets.reduce((a,d)=>a+d.games,league.teams.reduce((s,t)=>s+t.games,0)/2);
  const sal=data.datasets.filter(d=>d.provider==='Southern Amateur League').reduce((a,d)=>a+d.games,0);
  el('total').textContent=fmt(total);el('sal').textContent=fmt(sal);el('arthur').textContent=fmt(total-sal);
  snapshots.forEach((d,i)=>option(el('dataset'),d.label,String(i)));
  data.datasets.forEach(d=>{
    const li=document.createElement('li');li.textContent=d.label+' — '+fmt(d.games)+' rated; '+(d.partial?'partial sample (not full season coverage). ':d.walkovers+' explicit walkovers and '+d.unparsed+' ambiguous score entries excluded. ');
    d.sources.forEach((u,i)=>{const a=document.createElement('a');a.href=u;a.textContent='Source '+(i+1);li.append(a,document.createTextNode(' '));});
    el('sources').append(li);
  });
  for(const id of ['dataset','group','order'])el(id).disabled=false;
  selectInitial();setGroups();
}).catch(err=>{console.error(err);el('status').textContent='The archive could not be loaded. Please refresh and try again.';});
el('dataset').addEventListener('change',setGroups);el('group').addEventListener('change',render);el('order').addEventListener('change',render);el('search').addEventListener('input',render);


function season(y){return y+'/'+String(y+1).slice(-2);}
function audit(d){
  const rows=d.coverage.slice();
  for(let y=2020;y<=2026;y++){
    ['Premier Division','Division One','Division Two','Division Three','Division Four','Division Five'].forEach((division,tier)=>{
      if(!rows.some(r=>r.season===season(y)&&r.tier===tier))rows.push({division,tier,season:season(y),games:0,dated:0,basis:'Missing'});
    });
  }
  const table=el('auditTable');
  const head=table.insertRow();
  ['Season','Division','Recorded','Table total','Dated','8–0 omitted','Source'].forEach(s=>addCell(head,s,'th'));
  rows.sort((a,b)=>b.season.localeCompare(a.season)||a.tier-b.tier).forEach(r=>{
    const tr=table.insertRow();
    [r.season,r.division,r.games,r.expected??'—',r.dated,r.dated?r.excluded:'—'].forEach(v=>addCell(tr,v));
    if(!r.source)return addCell(tr,r.basis);
    const a=document.createElement('a');a.href=r.source;a.textContent=r.basis;tr.insertCell().append(a);
  });
}
function unified(d){
  const field=el('order').value,division=el('group').value,q=el('search').value.trim().toLowerCase();
  const sorted=d.teams.slice().sort((a,b)=>(b[field]??-1)-(a[field]??-1)||a.name.localeCompare(b.name));
  el('groupTitle').textContent=d.label;
  el('status').textContent=sorted.length+' teams · '+fmt(sorted.reduce((s,t)=>s+t.dated,0)/2)+' dated results rated through '+d.last+' · 2020/21 to 2026/27';
  el('ratingNote').textContent='Power uses win, draw and loss records, including undated standings. Older seasons lose half their weight every two seasons. The estimated gap of '+d.gap+' points per division comes from '+d.moves+' promotions and relegations. Elo starts at the first recorded division’s level and carries across seasons using dated scores only. Expand a team for its record. Filters keep the overall rank.';
  const head=document.createElement('tr');
  const fields=[field,...['strength','elo','peak'].filter(k=>k!==field)];
  const label={strength:'Power',elo:'Elo',peak:'Peak Elo'};
  ['Rank','Team',...fields.map(k=>label[k]),'Peak date','Last division','Last season','Games','W','D','L','Dated games'].forEach(s=>addCell(head,s,'th'));
  el('headers').replaceChildren(head);el('rows').replaceChildren();
  sorted.forEach((t,i)=>{
    if(division&&t.division!==division||!t.name.toLowerCase().includes(q))return;
    const tr=el('rows').insertRow();
    addCell(tr,t[field]==null?'—':i+1);
    const details=document.createElement('details'),summary=document.createElement('summary');
    summary.textContent=t.name+(t.games<10?' · provisional':'');details.append(summary);
    t.history.slice().reverse().forEach(([y,div,p,w,d,l,gf,ga])=>{
      const line=document.createElement('p');line.textContent=season(y)+' · '+div+' · '+w+'W '+d+'D '+l+'L · Goals '+gf+'–'+ga;details.append(line);
    });
    tr.insertCell().append(details);
    [...fields.map(k=>t[k]??'—'),t.date??'—',t.division,season(t.season),t.games,t.wins,t.draws,t.losses,t.dated].forEach(v=>addCell(tr,v));
  });
  el('empty').hidden=!!el('rows').children.length;
}
