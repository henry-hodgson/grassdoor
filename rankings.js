// Static derived-rating snapshot; no API keys, scraping or user data.
const $=id=>document.getElementById(id);
const fmt=n=>Math.round(n).toLocaleString('en-GB');
const date=s=>new Date(s+'T00:00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});
const node=(tag,text,cls)=>{const el=document.createElement(tag);if(text!==undefined)el.textContent=text;if(cls)el.className=cls;return el;};
const leagues={
 elephant:{name:'Elephant & Castle Thursday',version:'exclude8v1',coverage:'This seven-a-side league has ended. The archive includes partial seasons. Last Elo uses each team’s final recorded match.'},
 oval:{name:'Oval Wednesday',version:'exclude8v1',coverage:'The archive starts with a partial Premier League season in December 2020 and covers both divisions from 2021.'},
 marlborough:{name:'Marlborough Sports Garden Monday',version:'exclude8v1',coverage:'Includes the former Monday early league through October 2026. Teams are listed by their last division.'},
 clapham:{name:'Clapham Junction Tuesday',version:'exclude8v1',coverage:'Includes five results from the new season. Spring 2026 has 95 recorded games. Earlier seasons before August 2024 are excluded because their records are incomplete.'}
};
const requested=$('rankRows')&&new URLSearchParams(location.search).get('league');
const leagueId=Object.hasOwn(leagues,requested)?requested:'oval';
const config=leagues[leagueId];
const leagueQuery=leagueId==='oval'?'':'league='+leagueId+'&';
const profileLink=(id,key)=>'rankings.html?'+leagueQuery+'team='+encodeURIComponent(id)+(key==='peak'?'&mode=peak':leagueId==='elephant'?'&mode=last':'')+'#teamProfile';
const sort=(list,key)=>[...list].sort((a,b)=>b[key]-a[key]||a.name.localeCompare(b.name));
const norm=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
function rank(list,key,id){const t=list.find(t=>t.id===id);return t?1+list.filter(x=>x[key]>t[key]).length:null;}
function metric(label,value,cls){const d=node('div',undefined,cls);d.append(node('strong',value),node('span',label));return d;}
function valid(d){return d&&Array.isArray(d.teams)&&d.teams.length>0&&d.teams.every(t=>typeof t.id==='string'&&typeof t.name==='string'&&Number.isFinite(t.elo)&&Number.isFinite(t.peak)&&Number.isInteger(t.matches)&&t.peak>=t.elo&&Array.isArray(t.history)&&t.history.length>0&&t.history.every(p=>Number.isFinite(p.rating)&&/^\d{4}-\d{2}$/.test(p.month)))&&new Set(d.teams.map(t=>t.id)).size===d.teams.length&&d.teams.reduce((s,t)=>s+t.matches,0)===2*d.ratedMatches;}
function chart(history){
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 350 160');svg.setAttribute('class','rank-chart');svg.setAttribute('role','img');svg.setAttribute('aria-label','Monthly last recorded Elo rating, exact values in the table below');
 const add=(tag,attrs,text)=>{const el=document.createElementNS(svg.namespaceURI,tag);Object.entries(attrs).forEach(([k,v])=>el.setAttribute(k,v));if(text!==undefined)el.textContent=text;svg.append(el);return el;};
 const vals=history.map(p=>p.rating),lo=Math.floor((Math.min(...vals,1500)-20)/50)*50,hi=Math.ceil((Math.max(...vals,1500)+20)/50)*50;
 const months=history.map(p=>Number(p.month.slice(0,4))*12+Number(p.month.slice(5)));
 const span=months.at(-1)-months[0];
 const x=i=>span?45+(months[i]-months[0])*278/span:184, y=v=>125-(v-lo)/(hi-lo)*106;
 for(const v of [lo,1500,hi].filter((v,i,a)=>a.indexOf(v)===i)){add('line',{x1:45,y1:y(v),x2:333,y2:y(v),stroke:'#dfe7dc','stroke-dasharray':v===1500?'4 4':'0'});add('text',{x:2,y:y(v)+4,fill:'#667269','font-size':10},String(v));}
 add('polyline',{points:vals.map((v,i)=>x(i)+','+y(v)).join(' '),fill:'none',stroke:'#137a3d','stroke-width':3,'stroke-linejoin':'round'});
 vals.forEach((v,i)=>add('circle',{cx:x(i),cy:y(v),r:3,fill:'#137a3d'}));
 let lastLabel=-Infinity;
 history.forEach((p,i)=>{
  if(i!==history.length-1&&(x(i)-lastLabel<65||x(history.length-1)-x(i)<65))return;
  lastLabel=x(i);
  const label=new Date(p.month+'-01T00:00:00Z').toLocaleDateString('en-GB',{month:'short',year:'numeric',timeZone:'UTC'});
  add('text',{x:x(i),y:145,'text-anchor':'middle',fill:'#667269','font-size':10},label);
 });
 return svg;
}
function home(d){const h=$('homeRankings');if(!h)return;h.replaceChildren();sort(d.teams.filter(t=>t.active),'elo').slice(0,3).forEach((t,i)=>{const a=node('a',undefined,'card');a.href=profileLink(t.id);a.append(node('p','#'+(i+1)+' · '+t.division,'eyebrow'),node('h3',t.name),node('strong',fmt(t.elo)),node('span','Current Elo','muted'));h.append(a);});$('homeRankCoverage').textContent=date(d.from)+' – '+date(d.through)+' · '+fmt(d.ratedMatches)+' rated matches · 8–0 results excluded · Partial coverage in 2020.';}
async function addStrength(d){
  const ids={oval:[3786],elephant:[3792],marlborough:[4003,4004]}[leagueId]
  if(!ids){$('strengthHeading').hidden=true;return}
  try{
    const res=await fetch('data/playfootball/comparison.json?v=strength1')
    if(!res.ok)return
    const {teams}=await res.json()
    const records=ids.flatMap(i=>teams[i])
    for(const t of d.teams){
      const row=records.find(r=>t.providerId?r.ids.includes(Number(t.providerId)):r.name===t.name)
      const estimate=leagueId==='marlborough'?row?.combinedMonday:row
      if(estimate?.games===t.matches && Number.isFinite(estimate.strength)){
        t.strength=estimate.strength
        t.confidence=estimate.confidence
      }
    }
  }catch(e){console.warn('Strength data unavailable',e)}
}
function page(d){
 if(!$('rankRows'))return;
 const league=config.name;
 document.title=league+' team rankings | Grassfloor';
 $('leagueName').textContent=league;
 $('tableLeague').textContent=league;
 $(leagueId+'Link').setAttribute('aria-current','page');
 for(const id of Object.keys(leagues))$(id+'Source').hidden=id!==leagueId;
 if(leagueId==='clapham'||d.archived){
  $('divisionFilter').closest('label').hidden=true;
  $('teamSearch').closest('label').style.gridColumn='1 / -1';
 }
 if(leagueId==='marlborough'){
  $('divisionFilter').replaceChildren(new Option('All divisions',''),new Option('Premier League','Premier League'),new Option('Early league (ended)','Early league'));
 }
 $('divisionFilter').value='';
 $('teamSearch').value='';
 $('includeInactive').checked=false;
 const active=d.teams.filter(t=>t.active);
 if(d.archived)$('currentTab').textContent='Last Elo';
 $('rankStats').replaceChildren(metric(d.archived?'Teams in archive':'Active teams',String(d.archived?d.teams.length:active.length),'card rank-stat'),metric('Rated matches',fmt(d.ratedMatches),'card rank-stat'),metric('Recorded seasons',String(d.seasons),'card rank-stat'));
 $('rankCoverage').textContent=date(d.from)+' – '+date(d.through)+'. '+d.teams.length+' teams. '+config.coverage+' '+d.excludedEightNil+(d.excludedEightNil===1?' result':' results')+' excluded under the 8–0 rule. Ratings are independent estimates.';
 const params=new URLSearchParams(location.search);
 let key='elo',selected=params.get('team');if(!d.teams.some(t=>t.id===selected))selected=null;
 function showProfile(){
  const t=d.teams.find(t=>t.id===selected);if(!t)return;
  const card=node('div',undefined,'card'),heading=node('h2',t.name);heading.id='profileTitle';card.append(node('p',d.archived?'League ended · '+t.division:t.active?t.division:'Left the league · '+t.division,'eyebrow'),heading);
  if(t.aliases?.length)card.append(node('p','Formerly '+t.aliases.join(', '),'muted'));
  if((leagueId==='elephant'&&t.id==='west-jam-fc')||(leagueId==='oval'&&t.id==='afc-jest-wam')){
   const link=node('a',d.archived?'AFC Jest Wam at Oval Wednesday →':'West Jam FC at Elephant & Castle Thursday →','text-link');
   link.href=d.archived?'rankings.html?team=afc-jest-wam#teamProfile':'rankings.html?league=elephant&team=west-jam-fc&mode=peak#teamProfile';
   card.append(link,node('p','Each league has its own Elo history.','muted'));
   if(d.archived)card.append(node('p','The final five results from 25 July to 29 August 2024 were recorded as 8–0 losses. All ten 8–0 or 0–8 results and two games against vacant slots are excluded from this team’s ratings.','muted'));
  }
  const m=node('div',undefined,'rank-profile-metrics');m.append(metric(d.archived?'Last Elo rank':'Current rank',d.archived?'#'+rank(d.teams,'elo',t.id):''+(t.active?'#'+rank(active,'elo',t.id):'—')),metric('Last Elo',fmt(t.elo)),metric('Recorded peak',fmt(t.peak)),metric('Peak rank','#'+rank(d.teams,'peak',t.id)),metric('Rated games',String(t.matches)),metric('Change from 1500',(t.elo>=1500?'+':'')+fmt(t.elo-1500)));if(t.strength)m.append(metric('Est. strength',fmt(t.strength)),metric('Confidence',t.confidence));card.append(m,node('p',t.peakDate?'Peak reached on '+date(t.peakDate):'Peak at entry on '+date(t.firstRated),'muted'),node('p','Last rated: '+date(t.lastRated)+(t.matches<10?' · Provisional':''),'muted'),node('h3','Rating history'),node('p','Last rated match in each recorded month; not the monthly peak.','muted'),chart(t.history));
  const details=node('details',undefined,'rank-history');details.append(node('summary','View monthly ratings'));const table=node('table',undefined,'rank-table');const body=node('tbody');t.history.forEach(p=>{const tr=node('tr');const th=node('th',p.month);th.scope='row';tr.append(th,node('td',fmt(p.rating)));body.append(tr);});table.append(body);details.append(table);card.append(details,node('p','Ratings carry across seasons and divisions.','muted'));$('teamProfile').replaceChildren(card);
 }
 function render(){
  const base=d.archived||key==='peak'||$('includeInactive').checked?d.teams:active,all=sort(base,key),q=norm($('teamSearch').value.trim()),div=$('divisionFilter').value;
  const filtered=all.filter(t=>(!div||t.division===div)&&norm([t.name,...(t.aliases||[]),...(leagueId==='elephant'&&t.id==='west-jam-fc'?['AFC Jest Wam']:leagueId==='oval'&&t.id==='afc-jest-wam'?['West Jam FC']:[])].join(' ')).includes(q));
  $('rankRows').replaceChildren();$('rankCount').textContent=filtered.length+' of '+all.length+' teams';
  filtered.forEach(t=>{const tr=node('tr');if(t.id===selected)tr.className='selected';const a=node('a',t.name,'rank-team');a.href=profileLink(t.id,key);a.addEventListener('click',e=>{if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;e.preventDefault();selected=t.id;history.replaceState(null,'',profileLink(t.id,key));showProfile();render();if(matchMedia('(max-width:880px)').matches)$('teamProfile').scrollIntoView({block:'start',behavior:'smooth'});});const td=node('td');td.append(a,node('span',(d.archived?'League ended · '+t.division:t.active?t.division:'Left the league · '+t.division)+(t.matches<10?' · Provisional':'')+(t.aliases?.length?' · Formerly '+t.aliases.join(', '):''),'rank-team-meta'));
   const score=node('td',fmt(t[key]),'rank-number');
   if(key==='peak'){
    const when=t.peakDate||t.firstRated;
    const stamp=node('time',date(when),'peak-date');
    stamp.dateTime=when;
    score.append(stamp);
    if(!t.peakDate)score.append(node('span','At entry','peak-entry'));
   }
   tr.append(node('td',String(rank(base,key,t.id))),td,node('td',String(t.matches)),score);
   if(leagueId!=='clapham'){
     const estimate=node('td',t.strength?fmt(t.strength):'—','rank-number')
     if(t.confidence)estimate.append(node('span',t.confidence+' confidence','peak-entry'))
     tr.append(estimate)
   }
   $('rankRows').append(tr);});
  if(!filtered.length){const tr=node('tr'),td=node('td','No matching teams. Try a different search.');td.colSpan=5;tr.append(td);$('rankRows').append(tr);}
 }
 function setMode(next){
  key=next;
  const peak=key==='peak';
  for(const id of Object.keys(leagues)){
   const query=new URLSearchParams();
   if(id!=='oval')query.set('league',id);
   if(peak)query.set('mode','peak');
   $(id+'Link').href='rankings.html'+(query.toString()?'?'+query:'');
  }
  $('currentTab').setAttribute('aria-pressed',String(!peak));
  $('peakTab').setAttribute('aria-pressed',String(peak));
  $('includeInactive').closest('label').style.display=d.archived||peak?'none':'';
  $('rankingTitle').textContent=peak?'Highest recorded Elo':d.archived?'Last recorded Elo':'Current Elo';
  $('eloHeading').textContent=peak?'Peak Elo':'Elo';
  const former=d.teams.length-active.length;
  $('rankDescription').textContent=d.archived
   ? (peak?'Each team’s highest Elo and the date it was first reached. All teams are included.':'Teams ranked by their last recorded Elo. Teams finished playing on different dates.')
   : peak
   ? 'Each team’s highest Elo and the date they first reached it. Includes '+former+(former===1?' team that has':' teams that have')+' left the league.'
   : 'Active teams by default, ranked by latest rating. Filters retain overall rank within the selected team pool.';
  render();
 }
 function changeMode(next){
  const url=new URL(location.href);
  if(next==='peak')url.searchParams.set('mode','peak');
  else if(d.archived)url.searchParams.set('mode','last');
  else url.searchParams.delete('mode');
  history.replaceState(null,'',url);
  $('includeInactive').checked=false;
  setMode(next);
 }
 $('currentTab').addEventListener('click',()=>changeMode('elo'));
 $('peakTab').addEventListener('click',()=>changeMode('peak'));
 $('teamSearch').addEventListener('input',render);
 $('divisionFilter').addEventListener('change',render);
 $('includeInactive').addEventListener('change',render);
 const formerSelected=selected&&!active.some(t=>t.id===selected);
 setMode(d.archived?(params.get('mode')==='last'?'elo':'peak'):(params.get('mode')==='peak'||formerSelected?'peak':'elo'));
 showProfile();
}
async function main(){try{const response=await fetch('data/'+leagueId+'-ratings.json?v='+config.version);if(!response.ok)throw Error('Snapshot not available');const d=await response.json();if(!valid(d))throw Error('Invalid snapshot');await addStrength(d);home(d);page(d);}catch(e){console.error(e);if($('rankRows')){$('rankRows').replaceChildren();const tr=node('tr'),td=node('td','Rankings are temporarily unavailable. Please reload or try again later.');td.colSpan=5;tr.append(td);$('rankRows').append(tr);}if($('homeRankCoverage'))$('homeRankCoverage').textContent='Ranking snapshot unavailable; please try again later.';}}
main();
