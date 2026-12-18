'use strict'
const el=id=>document.getElementById(id)
const write=(id,value)=>{el(id).textContent=value}
const when=s=>new Date(s+'T12:00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'})
const remote='https://raw.githubusercontent.com/henry-hodgson/grassdoor/grassfloor/playfootball-archive/data/playfootball/comparison.json?v=strength1'
async function get(path){
  const response=await fetch(path,{signal:AbortSignal.timeout(12000)})
  if(!response.ok)throw Error('Archive unavailable')
  const d=await response.json()
  if(!d.teams?.[3786]?.length || !d.status?.rated || d.strengthVersion!==1)throw Error('Incomplete archive')
  return d
}
function show({leagues:L,teams:T,status:s},backup){
  const one=el('one'),two=el('two'),query=el('query')
  const ids=Object.keys(L).sort((i,j)=>L[i].name.localeCompare(L[j].name))
  const label=i=>L[i].name+' · '+i
  write('coverage',(backup?'Saved copy · ':'')+when(s.date)+' · '+s.rated.toLocaleString('en-GB')+' rated matches · '+ids.length+' leagues · '+s.tables+' tables checked. Partial historical coverage. '+(s.profilesExcluded?'Team profiles excluded by site crawl rules. ':'')+(s.pending?s.pending+' pages queued. ':'All indexed tables attempted. ')+(s.errors?s.errors+' fetch errors. ':'')+(s.unresolved?s.unresolved+' unresolved rows. ':'')+(s.halted?'Import paused.':''))
  for(const i of ids)one.add(new Option(label(i),i))
  const params=new URLSearchParams(location.search)
  one.value=ids.includes(params.get('league'))?params.get('league'):'3786'
  function aliases(t){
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
      cell(t.name,[...names.slice(1),t.match+' · '+t.ids.join(', ')].join(' · '))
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
  function compare(){
    const a=L[one.value],b=L[two.value]
    write('evidence','')
    if(!b){write('gap','No second league available in this format.');return}
    const pairs=T[one.value].map(t=>[t,T[two.value].find(r=>r.club===t.club)]).filter(([t,r])=>r)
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
      const reason=old.match==='Name inferred'?'Inferred identity':Math.min(old.games,next.games)<10?'Fewer than ten games on one side':Date.parse(next.first)-Date.parse(old.last)>180*86400000?'More than 180 days between leagues':''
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
      if(!reason)changes.push(t===old?score(x)-score(y):score(y)-score(x))
    }
    if(changes.length<3){
      write('gap','Insufficient evidence to rank these leagues. '+(changes.length===1?'Only one qualifying team links them.':changes.length+' qualifying teams link them.')+' At least three are needed.')
      return
    }
    changes.sort((x,y)=>x-y)
    const mid=Math.floor(changes.length/2)
    const diff=Number(((changes[mid]+changes[changes.length-1-mid])/2).toFixed(1))
    write('gap',changes.length+' qualifying teams · '+(diff?'Median estimated team strength was '+Math.abs(diff)+' Elo points higher in '+(diff>0?a.name:b.name)+'.':'Median difference in estimated team strength was zero.')+' This describes team performance around moves. Squads can change and opponent ratings may be provisional.')
  }
  function choose(preferred){
    const a=L[one.value]
    two.replaceChildren()
    const options=ids.filter(i=>i!==one.value && a.format && L[i].format===a.format)
    options.sort((i,j)=>Number(L[j].group===a.group)-Number(L[i].group===a.group))
    for(const i of options)two.add(new Option(label(i),i))
    if(options.includes(String(preferred)))two.value=preferred
    else if(a.direct.length)two.value=a.direct[0]
    two.disabled=!options.length
    write('title',a.name)
    write('dates',when(a.first)+' – '+when(a.last)+' · '+a.games+' rated matches · '+T[one.value].length+' teams including former members')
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
  el('panel').hidden=false
}
get(remote).then(d=>show(d,false)).catch(()=>get('data/playfootball/comparison.json?v=strength1').then(d=>show(d,true))).catch(()=>write('coverage','Unable to load the archive. Please try again later.'))
