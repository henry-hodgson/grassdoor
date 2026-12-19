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
  const d=snapshots[Number(el('dataset').value)],g=d.groups[Number(el('group').value)];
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
fetch('data/amateur-ratings.json?v=recent20261219').then(r=>{if(!r.ok)throw Error('Archive unavailable');return r.json();}).then(data=>{
  snapshots=[...data.datasets,...(data.pools||[])];
  const total=data.datasets.reduce((a,d)=>a+d.games,0);
  const sal=data.datasets.filter(d=>d.provider==='Southern Amateur League').reduce((a,d)=>a+d.games,0);
  el('total').textContent=fmt(total);el('sal').textContent=fmt(sal);el('arthur').textContent=fmt(total-sal);
  snapshots.forEach((d,i)=>option(el('dataset'),(archiveKey(d)==='arthurian'?'Arthurian League 2022/23 — estimated Elo-scale ratings':archiveKey(d)==='arthurian-cup'?'Arthur Dunn Cup 2020/21–2026/27 — recorded Elo':d.label)+(i>=data.datasets.length?' (combined view)':''),String(i)));
  data.datasets.forEach(d=>{
    const li=document.createElement('li');li.textContent=d.label+' — '+fmt(d.games)+' rated; '+(d.partial?'partial sample (not full season coverage). ':d.walkovers+' explicit walkovers and '+d.unparsed+' ambiguous score entries excluded. ');
    d.sources.forEach((u,i)=>{const a=document.createElement('a');a.href=u;a.textContent='Source '+(i+1);li.append(a,document.createTextNode(' '));});
    el('sources').append(li);
  });
  for(const id of ['dataset','group','order'])el(id).disabled=false;
  selectInitial();setGroups();
}).catch(()=>{el('status').textContent='The archive could not be loaded. Please refresh and try again.';});
el('dataset').addEventListener('change',setGroups);el('group').addEventListener('change',render);el('order').addEventListener('change',render);el('search').addEventListener('input',render);

