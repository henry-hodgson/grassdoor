const el=id=>document.getElementById(id)
const select=el('homeLeague')
const date=s=>new Date(s+'T12:00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'})
const fmt=x=>Math.round(x).toLocaleString('en-GB')
function node(tag,text,style=''){
  const e=document.createElement(tag)
  e.className=style
  e.textContent=text
  return e
}
async function json(url){
  const response=await fetch(url)
  if(!response.ok)throw Error('Snapshot unavailable')
  return response.json()
}
async function load(){
  const [pf,cj,five,vx,power,city]=await Promise.allSettled([json('data/playfootball/comparison.json?v=pf20261231b11'),json('data/clapham-ratings.json'),json('data/london5/comparison.json?v=unified1'),json('data/vauxhall/comparison.json?v=pf20261231b11'),json('data/powerleague/comparison.json?v=vaux5'),json('data/london-extra/comparison.json?v=pf20261231b11')])
  const {teams,leagues}=pf.value||{teams:{},leagues:{}}
  if(city.value){Object.assign(teams,city.value.teams);Object.assign(leagues,city.value.leagues)}
  if(power.value){Object.assign(teams,power.value.teams);Object.assign(leagues,power.value.leagues)}
  if(vx.value){
    Object.assign(teams,vx.value.teams)
    Object.assign(leagues,vx.value.leagues)
  }
  if(five.value){
    Object.assign(teams,five.value.teams)
    Object.assign(leagues,five.value.leagues)
  }
  if(cj.value){
    const c=cj.value
    leagues.clapham={name:'Clapham Junction Tuesday 6-a-side',first:c.from,last:c.through,games:c.ratedMatches}
    teams.clapham=c.teams.map(t=>({...t,games:t.matches,last:t.lastRated,date:t.peakDate}))
  }
  const ids=Object.keys(leagues).filter(i=>teams[i]?.length).sort((a,b)=>leagues[a].name.localeCompare(leagues[b].name))
  if(!ids.length)throw Error('No snapshots')
  select.replaceChildren()
  for(const id of ids){
    const name=leagues[id].name
    const duplicate=ids.some(i=>i!==id&&leagues[i].name===name)
    select.add(new Option(name+(leagues[id].provider?' · '+leagues[id].provider:Number(id)>=3000000?' · Powerleague':id==='2000001'?' · PlayFiveASide':Number(id)>=1000000?' · 5aside.org':'')+(duplicate?' · '+id:'')+(id==='3792'?' · Archive':''),id))
  }
  select.value=ids.includes('3786')?'3786':ids[0]
  select.disabled=false
  function render(){
    const id=select.value,l=leagues[id]
    const list=[...teams[id]].sort((a,b)=>b.elo-a.elo||a.name.localeCompare(b.name))
    const href=id==='clapham'?'rankings.html?league=clapham':'compare.html?league='+id
    el('openLeague').href=href
    el('homeRankCoverage').textContent=[l.provider|| (id==='clapham'?'Football567':Number(id)>=3000000?'Powerleague':id==='2000001'?'PlayFiveASide':Number(id)>=1000000?'5aside.org':'PlayFootball'),date(l.first)+' – '+date(l.last),fmt(l.games)+' rated games',list.length+' teams',Number(id)>=3000000&&Number(id)<4000000?'Vacancies and presumed administrative scores excluded':'8–0 excluded',id==='clapham'?'Strength unavailable without individual opponent records':'Partial history'].join(' · ')+(pf.value&&cj.value&&five.value&&vx.value&&power.value&&city.value?'':' · Some leagues unavailable')
    el('homeRankings').replaceChildren()
    el('homeRows').replaceChildren()
    el('homeAll').hidden=false
    el('homeAll').querySelector('summary').textContent='See all '+list.length+' teams, strength and peaks'
    list.forEach((t,i)=>{
      if(i<3){
        const card=node('a','','card')
        card.href=href+'&team='+encodeURIComponent(t.id||t.name)
        card.append(node('p','#'+(1+list.findIndex(r=>r.elo===t.elo))+' · '+t.games+' games'+(t.games<10?' · Provisional':''),'eyebrow'),node('h3',t.name),node('strong',fmt(t.elo)),node('span','Last game · '+date(t.last),'muted'))
        if(t.strength)card.append(node('p','Est. strength '+fmt(t.strength)+' · '+t.confidence.toLowerCase()+' confidence'))
        el('homeRankings').append(card)
      }
      const row=el('homeRows').insertRow()
      for(const value of [t.name,t.games,fmt(t.elo),t.strength?fmt(t.strength):"Unavailable",t.confidence||"—",fmt(t.peak),date(t.date),date(t.last)])row.insertCell().textContent=value
    })
  }
  select.onchange=render
  render()
}
load().catch(()=>{select.replaceChildren(new Option('Rankings unavailable'));el('homeRankCoverage').textContent='Please reload or use the league links below.'})
