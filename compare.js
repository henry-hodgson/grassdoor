'use strict'
const el=id=>document.getElementById(id)
const write=(id,value)=>{el(id).textContent=value}
const when=s=>new Date(s+'T12:00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'})
const remote='https://raw.githubusercontent.com/henry-hodgson/grassdoor/grassfloor/playfootball-archive/data/playfootball/audited.json?v=pf20261230b10'
async function get(path){
  const response=await fetch(path,{signal:AbortSignal.timeout(12000)})
  if(!response.ok)throw Error('Archive unavailable')
  const d=await response.json()
  if(!d.teams?.[3786]?.length || !d.status?.rated || d.strengthVersion!==1)throw Error('Incomplete archive')
  return d
}
function show({leagues:L,teams:T,status:s},backup,five,cj,vx,power,city){
  if(city){Object.assign(L,city.leagues);Object.assign(T,city.teams)}
  if(power){Object.assign(L,power.leagues);Object.assign(T,power.teams)}
  if(vx){
    Object.assign(L,vx.leagues)
    Object.assign(T,vx.teams)
    for(const [date,home,away] of vx.scheduled||[]){
      const row=el('unscored').insertRow()
      for(const value of [when(date),home,'Score unknown',away])row.insertCell().textContent=value
    }
    for(const [date,home,x,y,away] of vx.jam){
      const row=el('jamRows').insertRow()
      for(const value of [when(date),home,x+'–'+y,away])row.insertCell().textContent=value
    }
  }
  if(five){
    Object.assign(L,five.leagues)
    Object.assign(T,five.teams)
  }
  const provider=i=>L[i]?.provider||(i==='clapham'?'Football567':Number(i)>=3000000?'Powerleague':Number(i)===2000001?'PlayFiveASide':Number(i)>=1000000?'5aside.org':'PlayFootball')
  const one=el('one'),two=el('two'),query=el('query')
  const ids=Object.keys(L).sort((i,j)=>L[i].name.localeCompare(L[j].name))
  const label=i=>L[i].name+' · '+provider(i)+' · '+(Number(i)%1000000)
  const total=s.rated+(city?.status.rated||0)+(vx?.status.rated||0)+(five?.status.rated||0)+(power?.status.rated||0)
  write('coverage',(backup?'Saved copy · ':'')+when(s.date)+' · '+total.toLocaleString('en-GB')+' rated matches in the full comparison archive, including non-London venues · '+ids.length+' leagues. Partial historical coverage.'+(five?' '+five.status.rated.toLocaleString('en-GB')+' matches from 5aside.org.':' 5aside.org data unavailable.'))
  for(const name of ['PlayFiveASide','Leisure Leagues']){
    const count=ids.reduce((n,i)=>n+(provider(i)===name?L[i].games:0),0)
    if(count)el('coverage').textContent+=' '+count+' from '+name+'.'
  }
  if(power)el('coverage').textContent+=' '+power.status.rated+' rated Powerleague matches (partial historical archive).'
  const names=new Map(), moves=[],clubs=[]
  function add(i,team,format){
    clubs.push({i,team})
    const key=team.name.normalize('NFKC').trim().toLowerCase().replace(/\s+/g,' ')
    const now={i,team,format}
    const seen=names.get(key)||[]
    for(const other of seen){
      if(provider(i)===provider(other.i))continue
      const [a,b]=team.first<other.team.first?[now,other]:[other,now]
      const days=(Date.parse(b.team.first)-Date.parse(a.team.last))/86400000
      if(days>0&&days<=180)moves.push({a,b,days})
    }
    seen.push(now)
    names.set(key,seen)
  }
  for(const i of ids)for(const t of T[i])add(i,t,L[i].format)
  if(cj)for(const t of cj.teams)add('clapham',{...t,first:t.firstRated,last:t.lastRated,games:t.matches},6)
  const clubUrl=(i,team)=>i==='clapham'?'rankings.html?league=clapham&team='+encodeURIComponent(team.id):'compare.html?league='+i+'&team='+encodeURIComponent(team.name)
  const clubName=i=>(i==='clapham'?'Clapham Junction Tuesday':L[i].name)+' · '+provider(i)
  el('clubSearch').oninput=()=>{
    const q=el('clubSearch').value.toLowerCase().trim()
    const box=el('clubResults')
    box.replaceChildren()
    if(!q)return
    const found=clubs.filter(({i,team})=>[team.name,...(i==='clapham'?team.aliases||[]:aliases(team))].some(n=>n.toLowerCase().includes(q))).sort((a,b)=>a.team.first.localeCompare(b.team.first))
    const total=document.createElement('p')
    total.textContent=found.length+' matching records'+(found.length>40?' · Showing the earliest 40':'')
    box.append(total)
    if(found.some(({i,team})=>team.club===3102005||provider(i)==='PlayFootball'&&team.club===44810)){
      const link=document.createElement('a')
      link.className='text-link'
      link.href='records.html?club=West%20Jam'
      link.textContent='West Jam / AFC Jest Wam · combined record and match scores →'
      box.append(link)
    }
    for(const {i,team} of found.slice(0,40)){
      const p=document.createElement('p'),a=document.createElement('a'),sub=document.createElement('small')
      a.textContent=team.name+' · '+clubName(i)
      a.href=clubUrl(i,team)
      sub.textContent=when(team.first)+' – '+when(team.last)+' · '+team.games+' games · '+Math.round(team.elo)+' last Elo'
      p.append(a,sub)
      box.append(p)
    }
  }
  // Require the last appearance anywhere at A and the first anywhere at B.
  for(let j=moves.length-1;j>=0;j--){
    const {a,b}=moves[j]
    const records=names.get(a.team.name.normalize('NFKC').trim().toLowerCase().replace(/\s+/g,' '))
    if(records.some(r=>provider(r.i)===provider(a.i)&&r.team.last>a.team.last||
      provider(r.i)===provider(b.i)&&r.team.first<b.team.first))moves.splice(j,1)
  }
  write('moveCount','Possible moves between providers ('+moves.length+')')
  for(const {a,b,days} of moves.sort((x,y)=>x.days-y.days)){
    const row=el('moveRows').insertRow()
    row.insertCell().textContent=a.team.name
    for(const side of [a,b]){
      const cell=row.insertCell(),link=document.createElement('a'),sub=document.createElement('small')
      const {i,team}=side
      link.textContent=clubName(i)
      link.href=clubUrl(i,team)
      sub.textContent=when(side===a?team.last:team.first)+' · '+team.games+' games'
      cell.append(link,sub)
    }
    row.insertCell().textContent=days+(days===1?' day':' days')
    const sizes=[a.format,b.format].map(v=>v?v+'s':'?').join(' → ')
    const notes=[]
    if(!a.format||!b.format)notes.push('Unknown format')
    else if(a.format!==b.format)notes.push('Format changed')
    if(Math.min(a.team.games,b.team.games)<10)notes.push('Fewer than 10 games on one side')
    row.insertCell().textContent=[sizes,...notes].join(' · ')
  }
  for(const i of ids)one.add(new Option(label(i),i))
  const params=new URLSearchParams(location.search)
  const london=/^(Islington|Brixton|Mile End|Archbishops|Whitechapel|Gunnersbury|Old Street|Oval|Elephant & Castle|South Kensington|Bermondsey|Battersea|Kennington|London Bridge|Blackfriars|Euston|Shoreditch|Aldgate|Kentish Town|Waterloo|Marlborough)/;
  const cityIds=ids.filter(i=>provider(i)!=='PlayFootball'||london.test(L[i].name))
  const directory=cityIds.map(i=>({...L[i],i,provider:provider(i),href:'compare.html?league='+i+'#title'}))
  if(cj)directory.push({name:'Clapham Junction Tuesday',format:6,provider:'Football567',games:cj.ratedMatches,first:cj.from,last:cj.through,href:'rankings.html?league=clapham'})
  directory.sort((a,b)=>a.name.localeCompare(b.name))
  const summary=list=>list.reduce((sum,l)=>sum+l.games,0).toLocaleString('en-GB')+' rated games across '+list.length+' competitions'
  el('london').hidden=false
  el('london').open=location.hash==='#london'
  write('archiveSummary','London directory · '+summary(directory))
  el('citySearch').oninput=()=>{
    const words=el('citySearch').value.trim().toLowerCase().split(/\s+/)
    const list=directory.filter(l=>words.every(w=>(l.name+' '+l.provider+' '+(l.format?l.format+'-a-side':'')).toLowerCase().includes(w)))
    el('archiveRows').replaceChildren()
    write('cityCount',summary(list))
    for(const l of list){
      const tr=el('archiveRows').insertRow(),link=document.createElement('a')
      link.className='text-link'
      link.href=l.href
      link.textContent=l.name
      tr.insertCell().append(link)
      for(const value of [l.provider,l.format?l.format+'s':'Unknown',l.games,when(l.first),when(l.last)])tr.insertCell().textContent=value
    }
  }
  el('citySearch').oninput()
  const cache=new Map()
  function canList(id){return city?.leagues[id]||power?.leagues[id]||id==='2000001'}
  async function scoreData(id){
    const file=id==='2000001'?'vauxhall/fixtures':city?.leagues[id]?'london-extra/fixtures':
      id==='3000008'?'powerleague/vauxhall-wednesday-fixtures':id==='3000009'?'powerleague/vauxhall-thursday-fixtures':'powerleague/fixtures'
    if(!cache.has(file))cache.set(file,optional('data/'+file+'.json?v=pf20261230b10'))
    const raw=await cache.get(file)
    if(!raw){cache.delete(file);return}
    if(city?.leagues[id])return raw[id]
    if(id==='2000001')return {sources:raw.map(s=>s.source),matches:raw.flatMap((s,i)=>s.matches.map(m=>[...m,i]))}
    const sources=L[id].sources
    const matches=raw.fixtures?raw.fixtures.map(m=>[...m,0]):raw.matches.filter(m=>sources.includes(m.source))
      .map(m=>[m.date,m.home,m.homeGoals,m.awayGoals,m.away,sources.indexOf(m.source)])
    return {sources,matches:matches.filter(([,h,x,y,a])=>!/vacancy/i.test(h+a)&&
      !(Math.min(x,y)===0&&[0,5,8,10].includes(Math.max(x,y))))}
  }
  let renderId=0
  async function showScores(){
    const id=one.value,version=++renderId
    const body=el('cityGames')
    body.replaceChildren()
    if(!canList(id)||!el('cityScores').open)return
    write('scoreCount','Loading results…')
    const source=await scoreData(id)
    if(version!==renderId)return
    if(!source||source.matches.length!==L[id].games){write('scoreCount','Score list unavailable. Reopen to retry.');return}
    const term=el('scoreSearch').value.toLowerCase().trim()
    const matches=source.matches.filter(([day,h,x,y,a])=>(day+' '+h+' '+a).toLowerCase().includes(term)).sort((a,b)=>b[0].localeCompare(a[0]))
    write('scoreCount',matches.length+' of '+source.matches.length+' rated results')
    for(const [day,h,x,y,a,ref] of matches){
      const tr=body.insertRow()
      for(const value of [when(day),h,x+'–'+y,a])tr.insertCell().textContent=value
      const link=document.createElement('a')
      link.href=source.sources[ref];link.textContent='Results ↗';link.className='text-link'
      tr.insertCell().append(link)
    }
  }
  el('scoreSearch').oninput=showScores
  el('cityScores').ontoggle=showScores
  one.value=ids.includes(params.get('league'))?params.get('league'):'3786'
  function aliases(t){
    if(t.club===3102005||t.club===44810||t.ids?.includes(2000014)&&t.name==='West Jam')
      return ['West Jam','West Jam FC','AFC Jest Wam'].filter(n=>n!==t.name)
    return t.other.map(i=>T[i].find(r=>r.club===t.club)?.name).filter(n=>n&&n!==t.name)
  }
  function render(){
    const body=el('rows')
    body.replaceChildren()
    const term=query.value.trim().toLowerCase()
    for(const t of [...T[one.value]].sort((a,b)=>b.elo-a.elo)){
      const names=[...new Set([t.name,...aliases(t)])]
      if(!names.some(n=>n.toLowerCase().includes(term)))continue
      const row=body.insertRow()
      const cell=(value,sub)=>{
        const c=row.insertCell()
        c.textContent=value
        if(sub){const small=document.createElement('small');small.textContent=sub;c.append(small)}
      }
      cell(t.name,[...names.slice(1),one.value==='2000001'?'Matched by name':t.match+' · '+t.ids.map(id=>id%1000000).join(', ')].join(' · '))
      cell(t.games,t.games<10?'Provisional':'')
      cell(t.elo)
      cell(t.strength,t.confidence+' confidence')
      cell(t.peak,when(t.date))
      cell(t.start,when(t.first))
      cell(t.travel)
      cell(when(t.last))
      const other=row.insertCell()
      if(!t.other.length)other.textContent='—'
      for(const i of t.other){
        const btn=document.createElement('button')
        btn.type='button'
        btn.textContent=L[i].name
        btn.onclick=()=>{const old=one.value;el('filter').value='';el('filter').oninput();one.value=i;choose(old);query.value=t.name;render();one.focus()}
        other.append(btn,document.createElement('br'))
      }
    }
    if(!body.rows.length)body.insertRow().insertCell().textContent='No teams found'
  }
  function pairsFor(id){
    return T[one.value].map(t=>[t,T[id].find(r=>r.club===t.club)]).filter(([,r])=>r)
  }
  function exclusion(t,r){
    const [old,next]=t.first<=r.first?[t,r]:[r,t]
    if(old.last>=next.first)return 'Overlapping dates'
    if([t,r].some(team=>team.match==='Name inferred'))return 'Inferred identity'
    if(Math.min(t.games,r.games)<10)return 'Fewer than ten games on one side'
    if(Date.parse(next.first)-Date.parse(old.last)>180*86400000)return 'More than 180 days between leagues'
    return ''
  }
  function compare(){
    const a=L[one.value],b=L[two.value]
    write('evidence','')
    if(!b){write('gap',a.format?'No second league available in this format.':'The archive does not establish this league’s team size.');return}
    const pairs=pairsFor(two.value)
    const changes=[]
    const form=f=>f.w+'W '+f.d+'D '+f.l+'L'
    const score=f=>f.strength
    const signed=n=>(n>0?'+':'')+n.toFixed(2)
    for(const [t,r] of pairs){
      const [old,next,from,to]=t.first<=r.first?[t,r,a,b]:[r,t,b,a]
      const label=old.name+(old.name===next.name?'':' → '+next.name)+' · '+old.match
      const p=document.createElement('p')
      el('evidence').append(p)
      if(old.last>=next.first){
        p.textContent=label+' · Overlapping dates, excluded from comparison.'
        continue
      }
      const short=el('shortWindow').checked
      const x=short?old.closing:old.matched?.[t===old?two.value:one.value]
      const y=short?next.opening:next.matched?.[t===old?one.value:two.value]
      if(!x||!y){p.textContent=label+' · Transfer results unavailable.';continue}
      const reason=exclusion(t,r)
      p.textContent=label+' · '+(x.w+x.d+x.l)+' games each'+(reason?' · '+reason+' (excluded)':'')
      for(const [league,f] of [[from,x],[to,y]]){
        const line=document.createElement('small')
        line.textContent=league.name+' · '+form(f)+' · '+when(f.first)+' – '+when(f.last)
        const detail=document.createElement('small')
        const points=f.w+f.d/2, n=f.w+f.d+f.l
        detail.textContent=points+' / '+n+' points · '+f.expected.toFixed(2)+' expected for a 1,500 team · '+signed(points-f.expected)+' vs expected'
        const opponents=document.createElement('small')
        opponents.textContent='Average opponent Elo '+f.opponentElo.toLocaleString('en-GB')+(f.provisional?' · '+f.provisional+' of '+n+' games against provisional opposition':'')
        line.className='fixture-period'
        const strength=document.createElement('strong')
        strength.textContent='Estimated strength '+f.strength.toLocaleString('en-GB')+' · '+f.confidence.toLowerCase()+' confidence'
        p.append(line,strength,detail,opponents)
      }
      if(!reason&&!short&&Math.min(t.games,r.games)>10&&old.closing&&next.opening){
        const alt=score(old.closing)-score(next.opening)
        const note=document.createElement('small')
        note.textContent='Using only the ten games either side of the move, '+(alt?(alt>0?to.name:from.name)+' looks stronger by '+Math.abs(alt)+' Elo points.':'the estimated gap is zero.')
        p.append(note)
      }
      // A lower local estimate for the same team implies stronger opposition.
      if(!reason)changes.push(t===old?score(y)-score(x):score(x)-score(y))
    }
    if(!changes.length){
      write('gap','No qualifying transfer between these leagues. One confirmed move with at least ten games on each side and no more than 180 days between them is enough.')
      return
    }
    changes.sort((x,y)=>x-y)
    const mid=Math.floor(changes.length/2)
    const diff=Number(((changes[mid]+changes[changes.length-1-mid])/2).toFixed(1))
    const count=changes.length
    const evidence=(count<3?'Preliminary · ':'')+count+' qualifying transfer'+(count===1?'':'s')
    const message=diff?(diff>0?a.name:b.name)+' looks stronger by about '+Math.abs(diff)+' Elo points.':'No estimated gap in this sample.'
    write('gap',evidence+'. '+message+' This assumes the '+(count===1?'team stayed':'teams stayed')+' at a similar level after moving.')
  }
  function choose(preferred){
    const a=L[one.value]
    two.replaceChildren()
    const options=ids.filter(i=>i!==one.value && a.format && L[i].format===a.format)
    const counts=new Map(options.map(i=>[i,pairsFor(i).filter(([t,r])=>!exclusion(t,r)).length]))
    options.sort((i,j)=>counts.get(j)-counts.get(i)||Number(L[j].group===a.group)-Number(L[i].group===a.group))
    for(const i of options){
      const n=counts.get(i)
      two.add(new Option(label(i)+(n?' · '+n+' transfer'+(n===1?'':'s'):''),i))
    }
    if(options.includes(String(preferred)))two.value=preferred
    else if(!counts.get(options[0])&&a.direct.length)two.value=a.direct[0]
    two.disabled=!options.length
    el('historySources').hidden=!a.archive?.length
    el('sourceList').replaceChildren()
    for(const [season,n,url] of (a.archive||[]).slice().sort((x,y)=>y[0]-x[0])){
      const li=document.createElement('li'),link=document.createElement('a')
      link.href=url;link.className='text-link';link.textContent='PlayFootball season ID '+season
      li.append(link,document.createTextNode(' · '+n+' added'));el('sourceList').append(li)
    }
    el('cityScores').hidden=!canList(one.value)
    el('scoreSearch').value=''
    showScores()
    el('ovalMonday').hidden=one.value!=='3784'
    el('vauxhall').hidden=one.value!=='2000001'
    write('title',a.name+' · '+provider(one.value))
    write('dates',when(a.first)+' – '+when(a.last)+' · '+a.games+' rated matches · '+T[one.value].length+' teams including former members');
    const powerNote=el('powerSource');powerNote.hidden=provider(one.value)!=='Powerleague';powerNote.replaceChildren();if(!powerNote.hidden){powerNote.append(document.createTextNode('Partial archive; name-only identities within each competition. Presumed administrative scores (0–0, 5–0, 8–0, 10–0 and reversals) and vacancy fixtures excluded. '));for(const [i,url] of (a.sources||[]).entries()){const link=document.createElement('a');link.href=url;link.textContent='Source '+(i+1);link.className='text-link';powerNote.append(link,document.createTextNode(' · '));}}
    query.value=''
    compare()
    render()
  }
  el('filter').oninput=()=>{
    const term=el('filter').value.trim().toLowerCase()
    const matching=ids.filter(i=>label(i).toLowerCase().includes(term))
    one.replaceChildren()
    for(const i of matching)one.add(new Option(label(i),i))
    el('noResults').hidden=matching.length>0
    if(!matching.length){
      for(const i of ids)one.add(new Option(label(i),i))
    }
    choose()
  }
  one.onchange=()=>choose()
  two.onchange=compare
  el('shortWindow').onchange=compare
  query.oninput=render
  choose(one.value==='3786'?'3792':undefined)
  if(params.has('team')){query.value=params.get('team');render()}
  if(params.has('club')){el('clubSearch').value=params.get('club');el('clubSearch').oninput()}
  el('panel').hidden=false
  if(['#title','#london'].includes(location.hash))el(location.hash.slice(1)).scrollIntoView()
  if(location.hash==='#vauxhall'&&one.value==='2000001')el('title').scrollIntoView()
  if(location.hash==='#moves'){el('moves').open=true;el('moves').scrollIntoView()}
}
async function optional(url){
  try{const r=await fetch(url);if(r.ok)return await r.json()}catch{}
}
Promise.all([get('data/playfootball/comparison.json?v=pf20261230b10').then(data=>[data,false]).catch(async()=>[await get(remote),true]),optional('data/london5/comparison.json?v=unified1'),optional('data/clapham-ratings.json'),optional('data/vauxhall/comparison.json?v=pf20261230b10'),optional('data/powerleague/comparison.json?v=vaux5'),optional('data/london-extra/comparison.json?v=pf20261230b10')])
  .then(([[data,backup],five,cj,vx,power,city])=>show(data,backup,five,cj,vx,power,city)).catch(()=>write('coverage','Unable to load the archive. Please try again later.'))
