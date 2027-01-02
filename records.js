/* Source-separated historical records. Null is unknown, never zero. */
(function () {
  'use strict';
  const ratings=typeof module!=='undefined'&&module.exports?require('./record-ratings.js'):window.recordRatings;
  const numeric = ['p','w','d','l','gf','ga'];
  function decode(data) {
    if(data.version!==1) throw new Error('Unknown record version');
    return data.rows.map(values=>Object.fromEntries(data.fields.map((field,i)=>[
      field, field==='source'?data.sources[values[i]]:data.dictionaries[field]?data.dictionaries[field][values[i]]:values[i]
    ])));
  }
  const isJam=r=>(r.provider==='Powerleague'&&r.clubId==='3102005')||(r.provider==='Rocks Lane'&&r.clubId==='west jam')||(r.provider==='PlayFootball'&&r.clubId==='44810')||
    (r.provider==='PlayFiveASide'&&r.clubId==='west jam'&&r.division==='Vauxhall Thursday 6-a-side');
  function combine(rows, view='club') {
    const map=new Map();
    for(const r of rows) {
      const id=view==='team'?r.id:r.clubId;
      const linked=view==='club'&&isJam(r);
      const key=linked?'west-jam':JSON.stringify([r.provider,view==='club'?null:r.format,id]);
      let t=map.get(key);
      if(!t) {
        const name=linked?'AFC Jest Wam / West Jam':view==='team'?r.team:r.club;
        t={snapshots:new Map(),rocks:[],formats:new Set(),name,provider:r.provider,format:r.format, p:0,w:0,d:0,l:0,gf:0,ga:0, outcomeP:0,goalP:0,names:new Set(),sources:new Set()};
        map.set(key,t);
      }
      if(linked)t.provider=[...new Set([...t.provider.split(' + '),r.provider])].join(' + ');
      t.formats.add(r.format);
      if(t.formats.size>1)t.format=[...t.formats].sort((a,b)=>a-b).map(n=>n??'?').join(' / ');
      if(r.rating)t.snapshots.set(r.rating,(t.snapshots.get(r.rating)||0)+r.p);
      if(r.rocks)t.rocks.push(...r.rocks);
      if(isJam(r))['West Jam FC','West Jam','AFC Jest Wam'].forEach(n=>t.names.add(n));
      t.names.add(r.team);t.names.add(r.club);t.sources.add(r.source);
      for(const field of numeric) {
        if(r[field]==null)t[field]=null;
        else if(t[field]!=null)t[field]+=r[field];
      }
      if(r.w!=null)t.outcomeP+=r.p;
      if(r.gf!=null)t.goalP+=r.p;
    }
    return [...map.values()].map(ratings.aggregate).map(t=>({
      ...t,gd:t.gf==null||t.ga==null?null:t.gf-t.ga,
      win:t.w==null||!t.p?null:100*t.w/t.p,
      gpg:t.gf==null||!t.p?null:t.gf/t.p,
      gapg:t.ga==null||!t.p?null:t.ga/t.p
    }));
  }
  function sortRecords(rows, field='p', direction=-1) {
    return [...rows].sort((a,b)=>{
      const x=a[field],y=b[field];
      if(x==null&&y!=null)return 1;
      if(y==null&&x!=null)return -1;
      const primary=x==null?0:typeof x==='string'?x.localeCompare(y):x-y;
      return direction*primary || b.p-a.p || a.name.localeCompare(b.name) || a.provider.localeCompare(b.provider);
    });
  }
  if(typeof module!=='undefined'&&module.exports)module.exports={decode,combine,sortRecords};
  if(typeof document==='undefined')return;
  const $=id=>document.getElementById(id), fmt=new Intl.NumberFormat('en-GB'), frac=new Intl.NumberFormat('en-GB',{maximumFractionDigits:2,minimumFractionDigits:2});
  const controls=['view','provider','format','division','season','kind','search','minimum','coverage'];
  let rows=[], selected=[], page=0, field='p', direction=-1;
  const limit=100;
  function options(id,items,all) {
    const el=$(id), preserved=el.value;el.replaceChildren(new Option(all,''));
    for(const [value,label] of items)el.add(new Option(label,value));
    if([...el.options].some(o=>o.value===preserved))el.value=preserved;
  }
  function formatLabel(n){return n==null?'Format unknown':n+'-a-side';}
  function divisionKey(r){return JSON.stringify([r.provider,r.division]);}
  let formats=new Set();
  function showFormats(scope){
    const values=[...new Set(scope.map(r=>r.format))].sort((a,b)=>(a??99)-(b??99));
    const parent=$('format');
    formats=new Set([...formats].filter(v=>values.includes(v)));
    const add=(text,checked,change)=>{
      const label=document.createElement('label'),input=document.createElement('input');
      input.type='checkbox';input.checked=checked;input.onchange=change;
      label.append(input,document.createTextNode(text));parent.append(label);
    };
    parent.replaceChildren();
    add('All formats',!formats.size,()=>{formats.clear();available();filter();$('format').querySelector('input').focus();});
    values.forEach((v,i)=>add(formatLabel(v),formats.has(v),()=>{
      if(formats.has(v))formats.delete(v);else formats.add(v);
      if(formats.size===values.length)formats.clear();
      available();filter();$('format').querySelectorAll('input')[i+1].focus();
    }));
  }
  const matchesFormat=r=>!formats.size||formats.has(r.format);
  function available() {
    let provider=$('provider').value;
    let scope=rows.filter(r=>!provider||r.provider===provider);
    showFormats(scope);scope=scope.filter(matchesFormat);
    options('division',[...new Map(scope.map(r=>[divisionKey(r),r.division+(provider?'':' · '+r.provider)])).entries()].sort((a,b)=>a[1].localeCompare(b[1])),'All competitions');
    const division=$('division').value;scope=scope.filter(r=>!division||divisionKey(r)===division);
    options('season',[...new Set(scope.map(r=>r.season))].sort((a,b)=>(b||'').localeCompare(a||'')).map(s=>[String(s),s||'Archive total (season unknown)']),'All recorded seasons');
  }
  function filter() {
    const provider=$('provider').value, division=$('division').value, season=$('season').value, kind=$('kind').value;
    const term=$('search').value.trim().toLocaleLowerCase(), min=Math.max(0,Number($('minimum').value)||0), coverage=$('coverage').value;
    const scope=rows.filter(r=>(!provider||r.provider===provider)&&matchesFormat(r)&&(!division||divisionKey(r)===division)&&(!season||String(r.season)===season)&&(!kind||r.kind===kind));
    selected=sortRecords(combine(scope,$('view').value).filter(t=>t.p>=min&&(!term||[...t.names,t.name].some(n=>n.toLocaleLowerCase().includes(term)))&&(!coverage||(coverage==='wdl'?t.w!=null:t.gf!=null))),field,direction);
    page=0;render();
    const history=$('jamHistory');
    history.hidden=!term||!selected.some(t=>t.names.has('AFC Jest Wam'));
    if(!history.hidden&&history.open)loadHistory();

  }
  function td(tr,value,cls) {
    const cell=tr.insertCell();cell.textContent=value;if(cls)cell.className=cls;return cell;
  }
  let historyData;
  async function loadHistory(){
    const note=$('jamNote');
    try{
      historyData??=fetch('data/west-jam.json?v=pf20270102b13').then(r=>r.json());
      const {games,leagues,skipped}=await historyData;
      const body=$('jamGames');body.replaceChildren();
      note.textContent='Full club history across all filters · '+games.length+' verified results. Coverage starts in August 2019 and has gaps. Presumed 8–0 walkovers are excluded. Each format keeps its own ratings.';
      const exclusions=$('jamSkipped');exclusions.replaceChildren();
      for(const [day,h,x,y,a,why] of skipped){
        const li=document.createElement('li');li.textContent=day+' · '+h+' '+x+'–'+y+' '+a+' · '+why;exclusions.append(li);
      }
      for(const [date,key,home,x,y,away,url] of games.slice().reverse()){
        const tr=body.insertRow();
        for(const value of [date,leagues[key],home,x+'–'+y,away])td(tr,value);
        const a=document.createElement('a');a.href=url;a.className='text-link';a.textContent='Archive ↗';
        tr.insertCell().append(a);
      }
    }catch{historyData=null;note.textContent='Unable to load results. Close and reopen to retry.';}
  }
  $('jamHistory').ontoggle=()=>{if($('jamHistory').open)loadHistory();};
  function render() {
    const from=page*limit, to=Math.min(from+limit,selected.length);
    const totals=selected.reduce((a,t)=>[a[0]+t.p,a[1]+t.outcomeP,a[2]+t.goalP],[0,0,0]);
    $('count').textContent=fmt.format(selected.length);
    $('countLabel').textContent=$('view').value==='club'?'Club records':'Team records';
    ['appearances','outcomes','goalsCoverage'].forEach((id,i)=>$(id).textContent=fmt.format(totals[i]));
    $('status').textContent=selected.length?fmt.format(selected.length)+' records match your filters.':'No records match your filters.';
    $('rows').replaceChildren();
    for(const [i,t] of selected.slice(from,to).entries()) {
      const tr=$('rows').insertRow();td(tr,fmt.format(from+i+1));const name=td(tr,t.name);name.title=[...t.names].sort().join(', ');
      td(tr,t.provider+' · '+formatLabel(t.format));
      td(tr,fmt.format(t.p));
      for(const k of ['strength','elo','power','peak']){
        const c=td(tr,t[k]==null?'—':fmt.format(t[k]),t[k]==null?'record-unknown':'rating');
        if(t[k]==null)continue;
        const sample=t[(k==='peak'?'elo':k)+'Games'];
        const detail=document.createElement('small');
        detail.textContent=k==='peak'&&t.peakDate?t.peakDate:sample+' games';
        if(t.provisional&&k!=='peak')detail.textContent+=' *';
        c.append(detail);
      }
      for(const k of ['w','d','l','gf','ga','gd','win','gpg','gapg']) {
        const n=t[k], s=n==null?'—':k==='win'?frac.format(n)+'%':k==='gpg'||k==='gapg'?frac.format(n):k==='gd'&&n>0?'+'+fmt.format(n):fmt.format(n);
        td(tr,s,n==null?'record-unknown':k==='gd'?n>0?'record-positive':n<0?'record-negative':'':'');
      }
    }
    $('pageInfo').textContent=selected.length?'Showing '+fmt.format(from+1)+'–'+fmt.format(to)+' of '+fmt.format(selected.length):'0 records';
    $('prev').disabled=!page;$('next').disabled=to>=selected.length;$('download').disabled=!selected.length;
    for(const button of document.querySelectorAll('[data-sort]')) {
      const th=button.closest('th');if(button.dataset.sort===field)th.setAttribute('aria-sort',direction===1?'ascending':'descending');else th.removeAttribute('aria-sort');
    }
    const sourceLinks=$('sourceLinks');sourceLinks.replaceChildren();
    for(const url of [...new Set(selected.flatMap(t=>[...t.sources]))].sort()) {
      const li=document.createElement('li'),a=document.createElement('a');a.href=url;a.textContent=url;a.style.overflowWrap='anywhere';li.append(a);sourceLinks.append(li);
    }
  }
  function csv() {
    const cols=['name','provider','format','p','strength','strengthGames','elo','eloGames','power','powerGames','peak','peakDate','w','d','l','gf','ga','gd','win','gpg','gapg'];
    const quote=v=>{if(v==null)return '';let s=String(v);if(typeof v==='string'&&/^[=+\-@\t\r]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"';};
    const contents=[cols.join(','),...selected.map(t=>cols.map(c=>quote(typeof t[c]==='number'&&!Number.isInteger(t[c])?Number(t[c].toFixed(2)):t[c])).join(','))].join('\r\n');
    const url=URL.createObjectURL(new Blob([contents],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='grassfloor-club-records.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  for(const id of controls)$(id).disabled=true;
  const sources=['club-records','playfootball/comparison','london5/comparison','vauxhall/comparison','powerleague/comparison','clapham-ratings','arthurian','amateur-ratings','west-jam','london-extra/comparison'];
  Promise.all(sources.map(async name=>{
    try{
      const res=await fetch('data/'+name+'.json?v=pf20270102b13');
      if(!res.ok)throw Error(name);
      return await res.json();
    }catch(e){if(name==='club-records')throw e;return null;}
  })).then(([data,pf,l5,vx,power,cj,arthur,amateur,west,city])=>{
    rows=[...decode(data),...(power?.records||[]),...(city?.records||[])];
    const feeds=[pf,l5,vx,power,city];
    ratings.attach(rows,feeds,cj,arthur,amateur,west,groupsFor);
    if([...feeds,cj,arthur,amateur,west].some(d=>!d))$('ratingWarning').hidden=false;
    const providers=[...new Set(rows.map(r=>r.provider))].sort();
    options('provider',providers.map(p=>[p,p]),'All providers');available();
    $('updated').textContent='Archive snapshot: '+new Date(data.updated+'T12:00:00Z').toLocaleDateString('en-GB',{dateStyle:'long'});
    for(const id of controls){$(id).disabled=false;if(id==='format')continue;$(id).addEventListener(id==='search'||id==='minimum'?'input':'change',()=>{if(['provider','format','division'].includes(id))available();filter();});}
    document.querySelectorAll('[data-sort]').forEach(b=>b.addEventListener('click',()=>{const next=b.dataset.sort;direction=field===next?-direction:next==='name'?1:-1;field=next;filter();}));
    $('prev').addEventListener('click',()=>{if(page){page--;render();}});
    $('next').addEventListener('click',()=>{if((page+1)*limit<selected.length){page++;render();}});
    $('download').addEventListener('click',csv);
    const query=new URLSearchParams(location.search).get('club');
    if(query)$('search').value=query;
    filter();
    if(query&&!$('jamHistory').hidden)$('jamHistory').open=true;
  }).catch(e=>{$('status').textContent='Club records could not be loaded. Please refresh or try again later.';console.error(e);});
})();

