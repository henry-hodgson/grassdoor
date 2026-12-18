'use strict'
const el=id=>document.getElementById(id)
const write=(id,value)=>{el(id).textContent=value}
const when=s=>new Date(s+'T12:00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'})
const remote='https://raw.githubusercontent.com/henry-hodgson/grassdoor/grassfloor/playfootball-archive/data/playfootball/comparison.json?v=b23a595'
async function get(path){
  const response=await fetch(path,{signal:AbortSignal.timeout(12000)})
  if(!response.ok)throw Error('Archive unavailable')
  const d=await response.json()
  if(!d.teams?.[3786]?.length || !d.status?.rated)throw Error('Incomplete archive')
  return d
}
function show({leagues:L,teams:T,status:s},backup){
  const one=el('one'),two=el('two'),query=el('query')
  const ids=Object.keys(L).sort((i,j)=>L[i].name.localeCompare(L[j].name))
  const label=i=>L[i].name+' · '+i
  write('coverage',(backup?'Saved copy · ':'')+when(s.date)+' · '+s.rated.toLocaleString('en-GB')+' rated matches · '+ids.length+' leagues · '+s.tables+' tables checked. Partial historical coverage. '+(s.profilesExcluded?'Team profiles excluded by site crawl rules. ':'')+(s.pending?s.pending+' pages queued. ':'All indexed tables attempted. ')+(s.errors?s.errors+' fetch errors. ':'')+(s.unresolved?s.unresolved+' unresolved rows. ':'')+(s.halted?'Import paused.':''))
  for(const i of ids)one.add(new Option(label(i),i))
  one.value='3786'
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
    if(!b || a.group!==b.group){
      write('gap','No reliable comparison yet. These leagues need a chain of shared teams in the same format with at least five games per league.')
      return
    }
    const pairs=T[one.value].map(t=>[t,T[two.value].find(r=>r.club===t.club)]).filter(([t,r])=>r&&Math.min(t.games,r.games)>=5)
    const diff=a.offset-b.offset
    const desc=pairs.length===0?'Indirect estimate':pairs.length<3?'Tentative estimate':'Historical estimate'
    write('gap',desc+' · '+(diff?(diff>0?a.name:b.name)+' rates about '+Math.abs(diff)+' Elo points higher.':'The estimated gap rounds to zero.'))
    write('evidence',pairs.length?pairs.length+' shared '+(pairs.length===1?'team':'teams')+' with 5+ games each — '+pairs.map(([t,r])=>t.name+(r.name!==t.name?' / '+r.name:'')+' ('+t.match+')').join(', '):'These leagues are connected through other leagues. They have no qualifying team in common.')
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
  query.oninput=render
  choose('3792')
  el('panel').hidden=false
}
get(remote).then(d=>show(d,false)).catch(()=>get('data/playfootball/comparison.json').then(d=>show(d,true))).catch(()=>write('coverage','Unable to load the archive. Please try again later.'))
