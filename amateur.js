'use strict';
const el=id=>document.getElementById(id);
const fmt=n=>n.toLocaleString('en-GB');
const option=(select,label,value)=>select.add(new Option(label,value));
let snapshots=[];
function setGroups(){
  const d=snapshots[Number(el('dataset').value)];
  el('group').replaceChildren();
  d.groups.forEach((g,i)=>option(el('group'),g.season+' · '+g.division+' · '+fmt(g.games)+' games',String(i)));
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
  el('groupTitle').textContent=g.season+' · '+g.division;
  el('status').textContent=fmt(g.games)+' scored matches · '+fmt(g.teams.length)+' teams · '+(d.dated?g.first+' to '+g.last:'Dates unavailable — strength estimate only');
  const order=el('order').value,q=el('search').value.trim().toLowerCase();
  const h=document.createElement('tr');
  ['Rank','Team','Games','W','D','L','Est. strength',...(d.dated?['Elo','Peak Elo']:[]),'Sample'].forEach(v=>addCell(h,v,'th'));
  el('headers').replaceChildren(h);el('rows').replaceChildren();
  const sorted=[...g.teams].sort((a,b)=>b[order]-a[order]||a.name.localeCompare(b.name));
  let shown=0;
  sorted.forEach((t,i)=>{
    if(!t.name.toLowerCase().includes(q))return;
    const tr=document.createElement('tr');
    [i+1,t.name,t.games,t.wins,t.draws,t.losses,t.strength,...(d.dated?[t.elo,t.peak]:[]),t.games<10?'Provisional':'10+ games'].forEach(v=>addCell(tr,v));
    el('rows').append(tr);shown++;
  });
  el('empty').hidden=shown>0;
}
fetch('data/amateur-ratings.json?v=1').then(r=>{if(!r.ok)throw Error('Archive unavailable');return r.json();}).then(data=>{
  snapshots=[...data.datasets,...(data.pools||[])];
  const total=data.datasets.reduce((a,d)=>a+d.games,0);
  const sal=data.datasets.filter(d=>d.provider==='Southern Amateur League').reduce((a,d)=>a+d.games,0);
  el('total').textContent=fmt(total);el('sal').textContent=fmt(sal);el('arthur').textContent=fmt(total-sal);
  snapshots.forEach((d,i)=>option(el('dataset'),d.label+(i>=data.datasets.length?' (combined view)':''),String(i)));
  data.datasets.forEach(d=>{
    const li=document.createElement('li');li.textContent=d.label+' — '+fmt(d.games)+' rated; '+d.walkovers+' explicit walkovers and '+d.unparsed+' ambiguous score entries excluded. ';
    d.sources.forEach((u,i)=>{const a=document.createElement('a');a.href=u;a.textContent='Source '+(i+1);li.append(a,document.createTextNode(' '));});
    el('sources').append(li);
  });
  for(const id of ['dataset','group','order'])el(id).disabled=false;
  setGroups();
}).catch(()=>{el('status').textContent='The archive could not be loaded. Please refresh and try again.';});
el('dataset').addEventListener('change',setGroups);el('group').addEventListener('change',render);el('order').addEventListener('change',render);el('search').addEventListener('input',render);
