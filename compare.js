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
    if(!b){write('gap','No second league available in this format.');return}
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
