'use strict'
const $ = s => document.querySelector(s), main=$('#main')
const esc = s => String(s??'').replace(/[&<>"']/g, x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]))
const places = {
 Orchards:[15,27,18,32,'food'],Woodlands:[49,12,48,18,'wood'],Quarry:[84,19,84,24,'stone'],
 Market:[28,63,27,69,'market'],Commons:[56,42,56,47,'home'],Harbor:[81,69,80,74,'harbor']
}
const tabs = {world:['world','World'],live:['pulse','Live'],people:['people','Residents'],progress:['rise','Technology'],names:['book','Names'],chronicle:['clock','Chronicle'],log:['log','Decision log']}
const actions = {craft:'Craft',survey:'Survey',found:'Found town',develop:'Expand',tend:'Produce',migrate:'Move',rename:'Rename',propose:'Propose',support:'Support',oppose:'Oppose',study:'Research',explore:'Research',apply:'Prototype',restore:'Restore',generate:'Power',smelt:'Smelt',fabricate:'Fabricate',assemble:'Assemble',launch:'Launch',harvest:'Harvest',log:'Cut timber',mine:'Mine',fish:'Fish',rest:'Rest',build:'Build',visit:'Visit',talk:'Talk',seek:'Meet',vote:'Vote',steal:'Steal',trade:'Trade',share:'Share',arrival:'Arrival'}
const tag = a => `<span class="tag ${esc(a)}">${esc(actions[a]||a)}</span>`
const fmt = n => Number(n).toLocaleString('en-US')
const signed = n => n>0?'+'+n:String(n)
const avatar = (p,size=40) => `<img class="avatar" alt="" width="${size}" height="${size}" src="${portrait(p)}">`
const pc = (v,t) => Math.min(100,Math.round(v*100/(t||1)))
const bar = (v,t) => `<div class="bar"><i style="width:${pc(v,t)}%"></i></div>`
const btn = (cmd,ic,title) => `<button data-cmd="${cmd}" title="${title}" aria-label="${title}">${icon(ic)}</button>`
const raw = (title,data,open=false) => `<details ${open?'open':''}><summary>${esc(title)}</summary><pre>${esc(typeof data==='string'?data:JSON.stringify(data,null,2))}</pre></details>`
const time = ts=>new Date(ts*1000).toLocaleTimeString('en-GB',{hour12:false})
const stamp = ts=>new Date(ts*1000).toLocaleString()
const turnLink = (id,t)=>`#turn/${id}/${t}`
const when = w=>`Day ${w.day} · ${w.phase} · ${w.season} · ${w.weather}`
const person = id => state.people[id-1]
const link = id=>`<a class="gold" href="#resident/${id}">${esc(person(id).name)}</a>`
const block = (ic,title,body,extra='')=>`<section class="card"><div class="heading"><h2>${icon(ic,20)}${title}</h2>${extra}</div>${body}</section>`
const route = ()=>(location.hash.slice(1)||'world').split('/')
let state, epoch=0, zoom=1, pageBefore, activeTab
async function fetchData(path,params={}){
 const res=await fetch('/api/'+path+'?'+new URLSearchParams(Object.entries(params).filter(([,v])=>v!==undefined)))
 if(!res.ok)throw Error(res.status)
 return res.json()
}
const publicName=(key,w=state.world)=>w.names?.labels?.[key]??key
const label=(key,w)=>esc(publicName(key,w))
const home=()=>publicName('Alderfall')
const registryLink=key=>'#names/'+encodeURIComponent(key)
const townLink=key=>'#world/'+encodeURIComponent(key)
function headingName(){
 const logo=$('.brand')
 if(logo.title!==home()){
  logo.innerHTML=`<img src="/mark.svg" width="37" height="37" alt=""><span>${esc(home())}</span>`
  logo.title=home()
 }
}
function nameEvent(r){
 const who=person(r.pid)
 return `<article class="logRow">
 <a href="#resident/${r.pid}">${avatar(who,42)}</a>
 <div><div class="row"><b>${esc(r.old)} → ${esc(r.new||'No name')}</b>${tag(r.status)}<small>Turn ${fmt(r.tick)}</small></div>
 <p class="result">${esc(r.detail)}</p>
 ${['support','oppose','failed','expired','rejected'].includes(r.status)?`<p>${esc(r.reason)}</p>`:''}
 <div class="recordLinks"><a href="${turnLink(r.pid,r.tick)}">${esc(who.name)} · Turn ${r.tick} ↗</a>
 ${r.pid!==r.proposer||r.tick!==r.origin?`<a href="${turnLink(r.proposer,r.origin)}">Proposal · Turn ${r.origin} ↗</a>`:''}
 <a href="${registryLink(r.key)}">Name history ↗</a>
 ${r.yes+r.no?`<small>${r.yes} for · ${r.no} against</small>`:''}</div></div></article>`
}
async function registry(token){
 const key=decodeURIComponent(route()[1]||''), names=state.world.names
 const data=await fetchData('names',{key,before:pageBefore})
 if(token!==epoch)return
 const residents=[...state.people].sort((a,b)=>a.name.localeCompare(b.name))
 const open=Object.values(names?.pending||{}).filter(b=>!key||key===b.key)
 const fields=Object.entries(names?.labels||{}).filter(([k])=>!state.world.lands?.[k]||state.world.lands[k].founded!=null)
 const choice=(k,v,original)=>`<option value="${esc(k)}" ${key===k?'selected':''}>${esc(v)}${original&&v!==original?' · originally '+esc(original):''}</option>`
 main.innerHTML=`<div class="title"><h1>Name history</h1><small>Stable identities · Original names retained</small></div>
 <div class="filters"><select aria-label="Name history" id="subject"><option value="">All names</option>
 <optgroup label="Places, works and discoveries">${fields.map(([k,v])=>choice(k,v,k)).join('')}</optgroup>
 <optgroup label="Residents">${residents.map(p=>choice('person:'+p.id,p.name,p.original_name)).join('')}</optgroup></select></div>
 <section class="card pad"><h2>${icon('book')} Naming rules</h2>
 <p class="guide">Each resident may choose their own name. Public changes need a majority of votes cast, with at least five supporting residents besides the proposer. Ballots stay open for up to six turns. Previous names and the original records remain searchable.</p>
 ${open.map(b=>`<div class="proposal"><b>${esc(b.old)} → ${esc(b.new)}</b><p>${esc(b.reason)}</p><div class="recordLinks"><a href="${turnLink(b.proposer,b.origin)}">Proposed by ${esc(person(b.proposer).name)} ↗</a><small>${b.yes.length} for · ${b.no.length} against · Closes turn ${b.deadline}</small></div></div>`).join('')}
 </section><div class="title"><h2>Decisions and votes</h2></div><section class="card">${data.rows.map(nameEvent).join('')||'<p class="pad">No naming decisions recorded here yet. Existing names remain in use.</p>'}</section>
 ${pagination(data.more,data.rows.at(-1)?.id)}`
 $('#subject').onchange=e=>{location.hash=e.target.value?registryLink(e.target.value):'#names'}
}
function mapTarget(){
 const key=decodeURIComponent(route()[1]||'Alderfall')
 return key==='region'||state.world.lands?.[key]?.founded!=null?key:'Alderfall'
}
function population(key){return state.people.filter(p=>(p.town||'Alderfall')===key)}
function drawRegion(w){
 const points=drawAtlas($('canvas'),w)
 const html=Object.entries(w.lands).filter(([k])=>k!=='Orbit').map(([k,land],i)=>{
  const [x,y]=points[i]
  const known=land.founded!=null
  const title=known?label(k):land.survey?esc(land.biome):'Uncharted'
  const attr=known?`href="${townLink(k)}"`:`href="#lands/${encodeURIComponent(k)}"`
  return `<a class="pin ${known?'':'unfounded'}" ${attr} style="left:${x}%;top:${y}%;">${icon(known?'home':'pin',14)}${title}<span>${known?population(k).length:land.survey+'/'+land.goal}</span></a>`
 })
 $('#markers').innerHTML=html.join('')
}
function mapNav(w){
 if(!w.lands)return ''
 const current=mapTarget()
 return `<div class="mapNav">
 <a href="#world/region" class="${current==='region'?'selected':''}">${icon('world',16)} Region</a>
 ${Object.entries(w.lands).filter(([,l])=>l.founded!=null).map(([k])=>`<a class="${k===current?'selected':''}" href="${townLink(k)}">${label(k)} · ${population(k).length}</a>`).join('')}
 <a href="#lands">Settlements ${icon('arrow',15)}</a></div>`
}
function townCard(key,l){
 const residents=population(key)
 const founded=l.founded!=null
 return `<div class="card pad town"><div class="row"><h2>${icon(founded?'home':'world')} ${founded||l.survey?label(key):'Uncharted · '+esc(l.biome)}</h2>
 ${tag(founded?'settled':l.survey>=l.goal?'surveyed':l.survey?'exploring':'uncharted')}</div>
 <p>${esc(l.biome)} · ${esc(l.resource)}</p>
 ${founded?`<div class="changes"><div><span>Population</span>${residents.length} / ${l.capacity}</div><div><span>Building tier</span>${l.level}</div></div>
 <p>${l.level>=6?'Largest buildings complete':`Construction · ${l.work} / ${l.required}`}</p>${bar(l.level>=6?1:l.work,l.level>=6?1:l.required)}
 <div class="recordLinks"><a href="${townLink(key)}">Town map ↗</a><a href="${registryLink(key)}">Names ↗</a>
 ${l.founder?`<a href="${turnLink(l.founder,l.founded)}">Founded by ${esc(person(l.founder).name)} · Turn ${l.founded} ↗</a>`:'<small>Original settlement</small>'}</div>
 <div class="townPeople">${residents.map(p=>`<a href="#resident/${p.id}" title="${esc(p.name)}" aria-label="${esc(p.name)}">${avatar(p,28)}</a>`).join('')}</div>`:
 `<p>Survey · ${l.survey} / ${l.goal}</p>${bar(l.survey,l.goal)}`}</div>`
}
function landsPage(){
 const w=state.world, lands=w.lands
 if(!lands){main.innerHTML='<p class="pad">Waiting for regional records.</p>';return}
 const focus=decodeURIComponent(route()[1]||'')
 const ordered=Object.entries(lands).sort(([a],[b])=>Number(b===focus)-Number(a===focus))
 main.innerHTML=`<div class="title"><h1>Settlements</h1><a class="more" href="#world/region">${icon('world')} View region</a></div>
 <p class="guide">Surveys reveal new terrain. Founding a town, constructing buildings and moving between settlements are voluntary. Residents share public stores and can meet people in their own town. The same 100 residents remain in the simulation.</p>
 <div class="townGrid">${ordered.map(([k,l])=>townCard(k,l)).join('')}</div>`
}

function navigation(){
 const tab=route()[0]
 activeTab=tab==='lands'?'world':tab==='invention'?'progress':tab==='resident'?'people':tab==='turn'?'log':tab
 $('nav').innerHTML=Object.entries(tabs).map(([k,[ic,t]])=>`<a href="#${k}" ${k===activeTab?'aria-current="page"':''}>${icon(ic)}${t}</a>`).join('')
 $('#readonly').innerHTML=icon('eye',16)+'Read only'
 $('footer').innerHTML=`<span>${icon('brain',16)} Qwen3-4B-Instruct-2507 · Q4_K_M</span><span><a href="https://github.com/WebWalker3D/Emergent-Worlds" target="_blank" rel="noopener noreferrer">Emergent Worlds by Blaine Bouvier</a></span>`
}
function metrics(w){
 return [['people','Population',state.people.length],['food','Food',w.food],['wood','Timber',w.wood],['stone','Stone',w.stone],['treasury','Treasury',w.treasury]].map(([k,name,v])=>{
 const diff=k==='people'?null:v-state.history.at(-2)?.[k]
 return `<div title="${k==='people'?'Residents':'Public stores · change since previous turn'}"><span class="statIcon ${k}">${icon(k,22)}</span><div><small>${name}</small><strong>${fmt(v)}</strong>${diff?`<small class="delta ${diff<0?'down':''}">${signed(diff)}</small>`:''}</div></div>`
 }).join('')
}
function liveRows(){
 return state.feed.map(a=>{
  const p=person(a.pid)
  return `<a class="feedRow" href="${turnLink(p.id,a.tick)}">${avatar(p,38)}<div><div class="row"><b>${esc(p.name)}</b>${tag(a.decision.action)}<time>${time(a.ended)}</time></div><p>${esc(a.decision.reason)}</p></div></a>`
 }).join('')||'<p class="pad">Waiting for the first decisions…</p>'
}
function projects(w){
 return block('build','Town projects',`<div class="projects">${Object.entries(w.projects).map(([name,v])=>`<div title="${esc(v.benefit)}"><div class="row"><b>${label(name)}</b><small>Lv. ${v.level}</small><span>${v.progress} / ${v.goal}</span></div>${bar(v.progress,v.goal)}<small>${esc(v.benefit)}</small></div>`).join('')}</div>`)
}
function votes(w){
 const total=Object.values(w.votes).reduce((a,b)=>a+b,0)
 return block('vote','Food policy',`<div class="votes pad"><p>In force <b class="gold">${label(w.policy)}</b></p>${Object.entries(w.votes).map(([name,n])=>`<div class="row"><span>${label(name)}</span>${bar(n,total)}<b>${n}</b></div>`).join('')}<small>${total} votes · Counted at night</small></div>`)
}
function drawPeople(){
 let html=''
 for(const [name,[x,y,gx,gy,ic]] of Object.entries(places)){
  if(mapTarget()==="Orbit"&&!["Commons","Market","Harbor"].includes(name))continue
  const group=population(mapTarget()).filter(p=>p.place===name)
  html+=`<a class="pin" href="#people/${name}/${encodeURIComponent(mapTarget())}" style="left:${x}%;top:${y}%" title="See residents in ${label(name)}">${icon(ic,15)}${label(name)}<span>${group.length}</span></a>`
  // Offset rows along the open ground below each landmark.
  const cols=Math.min(13,Math.ceil(Math.sqrt(group.length*1.65)))
  group.forEach((p,i)=>{
   const r=Math.floor(i/cols), n=Math.min(cols,group.length-r*cols)
   const px=gx+(i%cols-(n-1)/2)*Math.min(2.85,22/cols)+Math.sin(p.id*47)*.64
   const py=gy+r*Math.min(4.15,12/Math.ceil(group.length/cols))+Math.sin(p.id*92)*1.15
   html+=`<a class="sprite" title="${esc(p.name)} · ${esc(p.role)}" href="#resident/${p.id}" style="left:${px}%;top:${py}%;animation-delay:-${p.id*.23}s"><img alt="${esc(p.name)}" src="${sprite(p)}"></a>`
  })
 }
 $('#markers').innerHTML=html
}
function eraName(w){
 return w.civ?state.development.eras[w.civ.era]:'Agrarian'
}
function eraStrip(w){
 if(!w.civ)return ''
 const c=w.civ, info=state.development
 return `<a class="eraStrip card" href="#progress"><b>${icon('rise',20)}${eraName(w)} era</b><span>${esc(info.pressure[0])}</span><span class="more">Technology · ${Object.keys(c.known).length}/18 ${icon('arrow',16)}</span></a>`
}
async function invention(key,token){
 const item=state.development.catalog[key]
 const history=await fetchData('invention',{key})
 if(token!==epoch)return
 const [research,prototype]=state.world.civ.research[key]||[0,0]
 main.innerHTML=`<div class="trace">
 <a class="crumb" href="#progress">${icon('back',16)} Technology & growth</a>
 <section class="card pad"><h1>${label(item.name)}</h1><p>${item.benefit}</p>
 <div class="changes"><div>Research · ${research} / ${item.theory}</div><div>Prototype · ${prototype} / ${item.trials}</div><div>${state.development.prices[item.era]} per prototype action</div></div>
 </section>${block('people','Contributions & attempts',history.rows.map(r=>`<a class="logRow" href="${turnLink(r.pid,r.tick)}">${avatar(person(r.pid))}<div><div class="row"><b>${esc(person(r.pid).name)}</b>${tag(r.action)}<small>Turn ${r.tick} · Action ${r.rank}</small></div><p>${esc(r.effect)}</p></div>${icon('next',16)}</a>`).join('')||'<p class="pad">No attempts yet.</p>',`<small>${history.rows.length} records</small>`)}
 </div>`
}

function science(){
 const w=state.world, c=w.civ, info=state.development
 if(!c){main.innerHTML='<p class="pad">The first workshops have yet to open.</p>';return}
 function tech(key,item){
  const [study,trial]=c.research[key]||[0,0], found=c.known[key]
  const ready=study>=item.theory
  return `<div class="card tech ${found?'found':''}"><div class="row"><a class="more" href="#invention/${key}"><b>${label(item.name)}</b>${icon("arrow",15)}</a>${found?tag('adopted'):item.era>c.era?tag('locked'):ready?tag('prototype'):tag('research')}</div>
    <p>${item.benefit}</p><div class="row"><small>Research</small><small>${study} / ${item.theory}</small></div>${bar(study,item.theory)}
    <div class="row"><small>Prototype</small><small>${trial} / ${item.trials}</small></div>${bar(trial,item.trials)}
    ${found?`<a class="more" href="${turnLink(found.pid,found.tick)}">${esc(person(found.pid).name)} · Turn ${found.tick} ↗</a>`:`<small>Each trial needs ${info.prices[item.era]}</small>`}</div>`
 }
 const pipeline=info.eras.map((era,i)=>{
  const items=Object.entries(info.catalog).filter(([,v])=>v.era===i)
  const unlock=c.milestones.find(m=>m.era===i)
  const ready=items.filter(([k])=>c.known[k]).length
  return `<section class="era ${i>c.era?'future':''}" id="era${i}"><div class="title"><h2>${i+1} · ${era}</h2>
  ${i===c.era?tag('current'):unlock?`<a class="gold" href="#log/turn/${unlock.tick}">Reached turn ${unlock.tick} ↗</a>`:''}
  <small>${i===6?'Orbital missions':`${ready} adopted · ${i===5?'All 3':'2'} needed for ${info.eras[i+1]}`}</small></div>
  ${i<6?`<div class="techGrid">${items.map(([k,v])=>tech(k,v)).join('')}</div>`:`<section class="card pad"><h2>Weather satellites · ${c.flights} in orbit</h2>
  <p>Each spacecraft needs 16 sections. Each section takes 2 metal, 2 parts and 3 power. Launch uses 8 more power. Storms increase launch risk. Satellites help protect food sources during severe weather.</p>
  <p>Assembly · ${c.pads} / 16</p>${bar(c.pads,16)}
  ${c.last_flight?`<a class="more" href="${turnLink(c.last_flight.pid,c.last_flight.tick)}">Last flight · ${c.last_flight.success?'Reached orbit':'Launch failed'} ↗</a>`:''}</section>`}
  </section>`
 })
 main.innerHTML=`<div class="title"><h1>Technology & growth</h1><small>Day ${w.day} · Turn ${w.tick} settled</small></div>
 <div class="eras">${info.eras.map((e,i)=>`<button class="${i===c.era?'active':i<c.era?'done':''}" data-cmd="stage" data-id="${i}">${e}</button>`).join('')}</div>
 <section class="card pad pressure"><div class="row"><h2>${icon('rise')}${eraName(w)} era</h2><small>Since turn ${c.since}</small></div>
 ${info.pressure.map(s=>`<p>${esc(s)}</p>`).join('')}
 <div class="changes">${[['Soil',c.soil+'%'],['Pollution',c.pollution+'%'],['Missed meals',c.missed],['Timber',w.wood],['Stone',w.stone],['Metal',c.metal],['Power',c.power],['Shortfall',c.shortage],['Parts',c.parts]].map(([k,v])=>`<div><span>${k}</span>${v}</div>`).join('')}</div></section>
 <p class="guide">Residents choose what to study. A discovery takes effect only after they build its prototype. Earlier projects stay available, even after a new era begins. Select a technology for the full list of contributors, including failed attempts.</p>
 ${pipeline.join('')}`
}


function dashboard(){
 const w=state.world
 if(!$('#map')){
  zoom=1
  main.innerHTML=`<div class="worldTop"><div id="date"></div><div id="progress"></div></div>
    <div id="mapNav"></div><div id="giftNotice" aria-live="polite"></div><div class="dashboard"><div class="land">
     <div id="map"><div id="viewport"><div id="scene"><canvas aria-label="Settlement map"></canvas><div id="markers"></div></div></div>
      <div class="tools left">${btn('out','minus','Zoom out') }${btn('in','zoom','Zoom in')}</div>
      <div class="tools right">${btn('layers','layers','Toggle labels and residents') }${btn('expand','expand','Expand map')}</div>
     </div>
     <section class="card metrics"></section></div>
     <section class="card feed"><div class="heading"><h2>${icon('pulse',21)}Live decisions</h2><a class="more" href="#log">View log ${icon('arrow',16)}</a></div><a class="preview" href="#live"><b>Watch inference →</b><div id="preview">Waiting for the model…</div></a><div id="feed"></div></section>
    </div><div id="eraStrip"></div><div class="dashboard lower"></div>`
  adjustZoom(0)
 }
 updateGiftNotice()
 const clockIcon=['Evening','Night'].includes(w.phase)?'moon':'sun'
 $('#date').innerHTML=`<h1>Day ${fmt(w.day)}</h1><span class="season">${icon('leaf')}${w.season}</span><span>${icon(clockIcon)}${w.phase}</span><span>${icon(w.weather==='Clear'?'sun':'cloud')}${w.weather}</span>`
 $('#progress').innerHTML=`<b>Turn ${fmt(w.tick+1)}</b>${bar(state.progress,100)}<span>${state.progress}/100 decided</span>`
 if($('#map').dataset.tick!==String(w.tick)){
  $('#mapNav').innerHTML=mapNav(w)
  if(mapTarget()==='region'&&w.lands)drawRegion(w)
  else{drawVillage($('canvas'),w,mapTarget());drawPeople()}
  $('.metrics').innerHTML=metrics(w)
  $('#eraStrip').innerHTML=eraStrip(w)
  $('.lower').innerHTML=projects(w)+votes(w)
  $('#map').dataset.tick=w.tick
 }
 showStream()
 const feed=$('#feed')
 if(!feed.matches(':hover')&&!feed.contains(document.activeElement)&&feed.scrollTop<2||!feed.children.length)feed.innerHTML=liveRows()
}
function adjustZoom(n){
 zoom=Math.max(1,Math.min(3,zoom+n))
 const view=$('#viewport'), ratio=zoom/(parseFloat($('#scene').style.width||'100')/100)
 $('#scene').style.width=zoom*100+'%'
 view.scrollLeft=(view.scrollLeft+view.clientWidth/2)*ratio-view.clientWidth/2
 view.scrollTop=(view.scrollTop+view.clientHeight/2)*ratio-view.clientHeight/2
 $('[data-cmd="out"]').disabled=zoom<=1
 $('[data-cmd="in"]').disabled=zoom>=3
}
function expand(){
 const full=$('#map').classList.toggle('full')
 const b=$('[data-cmd="expand"]')
 b.innerHTML=icon(full?'close':'expand')
 b.title=full?'Close map':'Expand map'
 b.setAttribute('aria-label',b.title)
}
function filterOptions(list,value){return list.map(x=>`<option ${x===value?'selected':''}>${esc(x)}</option>`).join('')}
function placeOptions(keys,current){return keys.map(k=>`<option value="${esc(k)}" ${current===k?'selected':''}>${label(k)}</option>`).join('')}
function directory(){
 if(!$('#residents')){
  const roles=[...new Set(state.people.map(p=>p.role))].sort()
  main.innerHTML=`<div class="title"><h1>Residents <small id="count"></small></h1></div><div class="filters"><label>${icon('search')}<input type="search" placeholder="Search by name" aria-label="Search by name"></label><select aria-label="Location" id="location"><option value="">All locations</option>${placeOptions(Object.keys(places),route()[1])}</select><select aria-label="Town" id="town"><option value="">All towns</option>${placeOptions(Object.keys(state.world.lands||{}).filter(k=>state.world.lands[k].founded!=null),decodeURIComponent(route()[2]||''))}</select><select aria-label="Role" id="role"><option value="">All roles</option>${filterOptions(roles)}</select></div><div id="residents"></div>`
  $('.filters').oninput=directory
 }
 const town=$('#town'),place=$('#location')
 const towns=Object.keys(state.world.lands||{}).filter(k=>state.world.lands[k].founded!=null)
 if(town.options.length!==towns.length+1||town.dataset.tick!==String(state.world.tick)){
  town.innerHTML='<option value="">All towns</option>'+placeOptions(towns,town.value)
  place.innerHTML='<option value="">All locations</option>'+placeOptions(Object.keys(places),place.value)
  town.dataset.tick=state.world.tick
 }
 const people=state.people.filter(p=>(!town.value||p.town===town.value)&&(!$('#location').value||p.place===$('#location').value)&&(!$('#role').value||p.role===$('#role').value)&&[p.name,...p.former_names||[]].some(n=>n.toLowerCase().includes($('input').value.trim().toLowerCase()))).sort((a,b)=>a.name.localeCompare(b.name))
 $('#count').textContent=people.length
 $('#residents').innerHTML=people.map(p=>`<a class="card resident" href="#resident/${p.id}">${avatar(p,56)}<div><b>${esc(p.name)}</b><p>${esc(p.role)} · ${p.age}</p><small>${icon('pin',13)} ${label(p.place)} · ${label(p.town||'Alderfall')}</small></div>${icon('next')}</a>`).join('')||'<p>No residents match these filters.</p>'
}

function pagination(more,before){
 return `<div class="paging">${pageBefore?'<button data-cmd="latest">Back to latest</button>':''}${more?`<button data-cmd="older" data-id="${before}">Older entries ${icon('arrow',16)}</button>`:''}</div>`
}
function deltas(a,b){
 if(!a)return ''
 const changes=['name','energy','food','coins','town','place','belief','motivation'].map(k=>[k,a[k],b[k]])
 if(a.tool||b.tool){
  const kit=p=>p.tool?p.tool.name+' ('+p.tool.durability+')':'none'
  changes.push(['Tool',kit(a),kit(b)])
 }
 if(a.expertise&&b.expertise) ['Welfare','Industry','Knowledge'].forEach((s,i)=>changes.push([s+' skill',a.expertise[i],b.expertise[i]]))
 for(const id of new Set([...Object.keys(a.relationships),...Object.keys(b.relationships)])){
  changes.push(['Bond with '+person(id).name,a.relationships[id]||0,b.relationships[id]||0])
 }
 return `<div class="changes">${changes.filter(([,f,t])=>f!==t).map(([k,f,t])=>`<div><span>${esc(k)}</span> ${esc(f)} <em>→</em> ${esc(t)}</div>`).join('')||'No personal state changes'}</div>`
}
function pastRow(r,i,rows){
 const earlier=rows[i+1]?.person
 return `<a class="past" href="${turnLink(r.pid,r.tick)}"><div class="row"><small>${r.tick?'Turn '+fmt(r.tick)+' · Day '+fmt(Math.ceil(r.tick/4)):'Founding'}</small>${tag(r.action)}${icon('next',16)}</div>
  ${r.decision?`<p>“${esc(r.decision.reason)}”</p>`:''}<p class="result">${esc(r.effect)}</p>
  ${deltas(earlier,r.person)}</a>`
}
function profile(p){
 const ties=Object.entries(p.relationships).sort((a,b)=>b[1]-a[1])
 return `<div class="card bio pad">${avatar(p,80)}<h1>${esc(p.name)}</h1><p>${esc(p.trait)} ${esc(p.role.toLowerCase())} · Age ${p.age}</p><small>${icon('pin',15)} ${label(p.place)} · ${label(p.town||'Alderfall')}</small>
  <a class="more" href="${registryLink('person:'+p.id)}">${p.former_names?.length?'Previously '+esc(p.former_names.join(', ')):'Name history'} ↗</a>
  ${p.town?`<h3>Equipment</h3><p>${p.tool?label(p.tool.name)+' · +'+p.tool.bonus+' · '+p.tool.durability+' uses left':'No tools'}</p><a class="more" href="${townLink(p.town)}">Town map ↗</a>`:''}
  <div class="personal">${[['Energy',p.energy],['Food',p.food],['Coins',p.coins]].map(([name,v])=>`<div><small>${name}</small><strong>${v}</strong></div>`).join('')}</div>
  ${p.expertise?`<h3>Expertise</h3><div class="changes">${p.expertise.map((n,i)=>`<div><span>${['Welfare','Industry','Knowledge'][i]}</span>${n}</div>`).join('')}</div>`:''}
  <h3>Belief</h3><p>${esc(p.belief)}</p><h3>Motivation</h3><p>${esc(p.motivation)}</p>
  <h3>Relationships · ${ties.length}</h3><div class="ties">${ties.map(([id,v])=>`<div class="row">${avatar(person(id),24)}${link(id)}<b class="${v<0?'down':''}">${signed(v)}</b></div>`).join('')}</div>
  <a class="more" href="#log/person/${p.id}">All model calls ${icon('arrow',16)}</a></div>`
}
async function resident(id,token){
 const data=await fetchData('person',{pid:id,before:pageBefore})
 if(token!==epoch)return
 const p=person(id)
 document.title=p.name+' · '+home()
 main.innerHTML=`<a class="crumb" href="#people">${icon('back',16)} All residents</a><div class="split"><aside>${profile(p)}</aside><div><div id="intent"></div><pre id="personalLive" hidden></pre>${block('book','Personal history',data.rows.map(pastRow).join(''),`<small>${fmt(state.world.tick+1)} memories</small>`)}${pagination(data.more,data.rows.at(-1)?.tick)}</div></div>`
 intent(p)
}
function intent(p){
 if(!$('#intent'))return
 const key=[p.id,p.status,state.world.tick].join()
 if($('#intent').dataset.key===key)return
 $('#intent').dataset.key=key
 $('#intent').innerHTML=p.status?`<a class="intent card" href="${turnLink(p.id,state.world.tick+1)}">${icon('pulse')} Turn ${fmt(state.world.tick+1)} · ${p.intent?'Chose '+actions[p.intent].toLowerCase()+' · Awaiting results':p.status==='running'?'Deciding':'Retry pending'}${icon('next',16)}</a>`:''
}
function logFilters(){
 const [,filter,val]=route()
 return `<div class="title"><h1>Decision log</h1><span class="muted">Qwen3-4B-Instruct-2507 · Q4_K_M</span></div>
 <div class="filters"><select id="who" aria-label="Resident"><option value="">All residents</option>${[...state.people].sort((a,b)=>a.name.localeCompare(b.name)).map(p=>`<option value="${p.id}" ${filter==='person'&&+val===p.id?'selected':''}>${esc(p.name)}</option>`).join('')}</select>
 <select id="status" aria-label="Status"><option value="">All statuses</option>${filterOptions(['running','accepted','failed','interrupted'])}</select>
 <select id="action" aria-label="Settled action"><option value="">All actions</option>${Object.keys(actions).filter(a=>a!=='arrival').map(a=>`<option value="${a}">${actions[a]} (settled)</option>`).join('')}</select>
 <input type="number" id="tick" min="1" placeholder="Turn #" aria-label="Turn number" value="${filter==='turn'&&Number.isInteger(+val)?+val:''}">
 <button data-cmd="reset">Reset</button></div><div id="log"></div>`
}
async function logPage(token){
 if(!$('#log')){
  main.innerHTML=logFilters()
  $('.filters').oninput=()=>{pageBefore=undefined;render()}
 }
 const data=await fetchData('log',{pid:$('#who').value,status:$('#status').value,action:$('#action').value,tick:$('#tick').value,before:pageBefore})
 if(token!==epoch)return
 $('#log').innerHTML=`<section class="card">${data.rows.map(a=>{
 const p=person(a.pid)
 return `<a href="${turnLink(a.pid,a.tick)}" class="logRow">${avatar(p)}<div><div class="row"><b>${esc(a.name||p.name)}</b><small>Turn ${fmt(a.tick)}</small>${a.decision?tag(a.decision.action):tag(a.status)}<time>${time(a.started)} · #${a.id}</time></div><p>${esc(a.decision?.reason||a.error||'Waiting for model response…')}</p>${a.decision?`<p class="result">${esc(a.effect||'Decision accepted · Awaiting settlement')}</p>`:''}</div>${icon('next',15)}</a>`
 }).join('')||'<p class="pad">No calls match these filters.</p>'}</section>${pagination(data.more,data.rows.at(-1)?.id)}`
}
const giftIcon='<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" aria-hidden="true"><path d="M3 8h18v4H3zM5 12v9h14v-9M12 8v13M12 8c-6 0-8-5-4-5 3 0 4 5 4 5s1-5 4-5c4 0 2 5-4 5Z"/></svg>'
const giftResource=r=>r.resource==='wood'?'timber':esc(r.resource)
const giftName=r=>r.pid==null?'Public stores':esc(person(r.pid)?.name||('Resident #'+r.pid))
const recentGifts=()=>Array.isArray(state.gifts)?state.gifts:[]
function updateGiftNotice(){
 const box=$('#giftNotice'), rows=recentGifts()
 const gift=rows.find(r=>r.status==='pending')||rows.find(r=>r.tick===state.world.tick)
 const key=gift?JSON.stringify(gift)+giftName(gift):''
 if(box.dataset.key===key)return
 box.dataset.key=key
 if(!gift){box.replaceChildren();return}
 const pending=gift.status==='pending'
 box.innerHTML=`<a href="#chronicle/gifts" class="giftNotice card">${giftIcon}
 <b>${pending?'Gift pending':'Gift recorded · Turn '+fmt(gift.tick)}</b>
 <span>${giftName(gift)} · ${fmt(pending?gift.amount:gift.applied)} ${giftResource(gift)} ${pending?'requested':'received'}</span>
 <span class="more">View gifts ${icon('arrow',16)}</span></a>`
}
function giftReceipt(r){
 const who=r.pid==null?null:person(r.pid)
 const waiting=r.status==='pending'
 const partial=!waiting&&r.applied<r.amount
 const name=who?`<a class="gold" href="#resident/${who.id}">${giftName(r)}</a>`:giftName(r)
 const tick=r.tick==null?'':`Turn ${fmt(r.tick)}`
 const url=who?turnLink(who.id,r.tick):'#log/turn/'+r.tick
 const resource=giftResource(r)
 return `<article class="giftRow"${r.detail?' title="'+esc(r.detail)+'"':''}>
 <div class="giftWho">${who?avatar(who,36):`<span class="statIcon">${icon('home',19)}</span>`}
 <div><b>${name}</b><small>Gift #${fmt(r.id)}${r.pid==null?'':' · ID '+fmt(r.pid)}</small></div></div>
 <div><b>${fmt(r.amount)} ${resource}</b><small>Requested at turn ${fmt(r.requested_tick)}</small></div>
 <div>${waiting?'<span class="tag trade">Pending</span>':`<b class="giftGain">+${fmt(r.applied)} ${resource}</b><small>${fmt(r.before)} → ${fmt(r.after)}${partial?' · '+fmt(r.amount-r.applied)+' over capacity':''}</small>`}</div>
 <div>${waiting?'<small>After settlement</small>':`<span class="tag ${partial?'trade':'settled'}">${partial?(r.applied?'Partial':'At capacity'):'Delivered'}</span>
 <a href="${url}">${tick} ↗</a>`}</div></article>`
}
function giftPanel(rows,all=false){
 if(!rows?.length)return ''
 return `<section class="card gifts"><div class="heading"><h2>${giftIcon}Gifts</h2>
 ${all?'':`<a class="more" href="#chronicle/gifts">All receipts ${icon('arrow',16)}</a>`}</div>
 <div class="giftNote">The owner’s gifts arrive after residents act, eat and settle the turn. Residents see the updated balances on their next turn.</div>
 ${rows.map(giftReceipt).join('')}</section>`
}
async function giftHistory(token){
 const key=JSON.stringify(recentGifts())
 const data=await fetchData('gifts',{before:pageBefore})
 if(token!==epoch)return
 const rows=data.rows||[]
 main.innerHTML=`<div class="chronicle" id="giftHistory"><a class="crumb" href="#chronicle">${icon('back',16)} Chronicle</a>
 ${giftPanel(rows,true)||'<p>No gifts recorded.</p>'}${pagination(data.more,rows.at(-1)?.id)}</div>`
 $('#giftHistory').dataset.key=key
}
function updateGiftPreview(){
 const box=$('#giftPreview')
 if(!box)return
 const rows=recentGifts().slice(0,3)
 const key=JSON.stringify(rows)+rows.map(giftName).join()
 if(box.dataset.key!==key&&!box.contains(document.activeElement)){
  box.dataset.key=key
  box.innerHTML=giftPanel(rows)
 }
}
async function chronicle(token){
 if(route()[1]==='gifts')return giftHistory(token)
 const data=await fetchData('chronicle',{before:pageBefore})
 if(token!==epoch)return
 main.innerHTML=`<div class="title"><h1>Chronicle</h1><small>Four turns per day · Seven days per season</small></div><div class="chronicle">${pageBefore?'':'<div id="giftPreview"></div>'}${data.rows.map(({world:w,events,created},i)=>{
  const prev=data.rows[i+1]?.world
  return `<section class="card pad"><div class="row"><h2>${w.tick?'Turn '+fmt(w.tick):'Founding'}</h2><small>${stamp(created)}</small>${w.tick?`<a class="more" href="#log/turn/${w.tick}">Decisions ${icon('arrow',16)}</a>`:''}</div><p class="gold">World after settlement · ${when(w)} · ${eraName(w)}</p>
   ${events.map(e=>`<p>${esc(e)}</p>`).join('')}
   <div class="changes">${['food','wood','stone','treasury'].map(k=>`<div><span>${k}</span> ${fmt(w[k])} ${prev?'('+signed(w[k]-prev[k])+')':''}</div>`).join('')}</div>
   ${raw('World stateframe',w)}</section>`
 }).join('')}</div>${pagination(data.more,data.rows.at(-1)?.world.tick)}`
 updateGiftPreview()
}
function attemptDetails(a){
 const body=a.request.body, response=a.response
 return `<section class="card pad"><div class="row"><h2>Model call #${a.id}</h2>${tag(a.status)}</div>
 <p class="muted">${stamp(a.started)} · ${a.ended?((a.ended-a.started)).toFixed(2)+' s':'In progress'} ${response?.usage?` · ${response.usage.prompt_tokens} input / ${response.usage.completion_tokens} output tokens`:''}</p>
 <p>${esc(body.model)} · ${esc(a.request.runtime||'llama.cpp b13804')}</p>${a.error?`<p class="down">${esc(a.error)}</p>`:''}
 <h3>Recalled memories</h3>${a.request.memories.map(m=>`<p><a class="gold" href="${turnLink(a.pid,m.tick)}">Turn ${m.tick} ↗</a> · ${esc(m.memory)}</p>`).join('')}
 <h3>Available actions</h3><div class="options">${Object.entries(a.request.options).map(([k,v])=>`<p class="${a.decision?.action===k?'gold':''}"><b>${esc(actions[k]||k)}</b> · ${esc(v)}</p>`).join('')}</div>
 ${raw('System prompt',(a.request.messages||body.messages)[0].content)}${raw('Resident prompt',(a.request.messages||body.messages)[1].content)}${raw('Complete request and sampling settings',body)}${raw('Model response',response?.chunks?{...response,chunks:undefined}:response)}
 ${response?.chunks?raw('Streamed chunks · elapsed milliseconds and raw data',response.chunks):''}
 </section>`
}
function impact(a){
 if(!a)return ''
 return `<h3>Direct effects · Action ${a.rank} of 100</h3>
 <p class="muted">Changes at the moment of resolution, before meals and nightfall. The turn’s draw used seed ${a.seed}.</p>
 <div class="impact">${Object.entries(a.changes).map(([name,[from,to]])=>`<div><b>${esc(name)}</b><span>${esc(from)}</span>${icon('arrow',16)}<span>${esc(to)}</span></div>`).join('')||'<p>No direct state changes.</p>'}</div>`
}

async function turnPage(id,t,token){
 const {before,after,attempts,start,end,ledger,recalled=[],gifts}=await fetchData('turn',{pid:id,tick:t})
 if(token!==epoch)return
 const p=person(id),d=attempts.find(a=>a.decision)?.decision
 document.title=p.name+' · Turn '+t+' · '+home()
 main.innerHTML=`<div class="trace"><a class="crumb" href="#resident/${id}">${icon('back',16)} ${esc(p.name)}’s history</a>
 <div class="row traceHead">${avatar(p,58)}<div><h1>${esc(before?.person.name||after?.person.name||p.name)} · ${t?'Turn '+fmt(t):'Founding'}</h1><small>${when((start||end).world)}</small></div></div>
 <pre id="personalLive" hidden></pre><div class="card pad">${d?`<div class="row"><h2>Decision</h2>${tag(d.action)}</div><p class="gold">${esc(attempts.find(a=>a.decision).request.options[d.action])}</p><p>“${esc(d.reason)}”</p>${d.speech?`<p><b>${['rename','propose'].includes(d.action)?'Chosen name':'Proposed speech'}</b> · ${esc(d.speech)}</p>`:''}`:''}
 <h3>${t?'Outcome':'Arrival'}</h3><p class="result">${esc(after?.effect||'Pending. The world advances when all 100 decisions are accepted.')}</p>
 ${after?`${impact(ledger)}
 ${ledger?.naming?`<a class="more" href="${registryLink(ledger.naming.key)}">Name history ↗</a>${raw('Naming decision',ledger.naming)}`:''}
 <h3>Net changes over the full turn</h3>${deltas(before?.person,after.person)}
 ${after.links.length?'<h3>Interactions</h3>':''}${after.links.map(l=>{
  const other=l.actor===id?l.target:l.actor
  return `<p>${esc(l.detail)} <a class="gold" href="${turnLink(other,t)}">View ${esc(person(other).name)}’s turn ↗</a></p>`}).join('')}
 <h3>Memory stored</h3><p>${esc(after.memory)}</p>
 ${recalled.length?`<h3>Recalled in the next 48 turns</h3><div class="row">${recalled.map(n=>`<a class="gold" href="${turnLink(id,n)}">Turn ${fmt(n)} ↗</a>`).join('')}</div>`:''}`:''}
 ${before?raw('Personal stateframe before',before.person):''}${after?raw('Personal stateframe after',after.person):''}</div>
 ${giftPanel(gifts)}
 ${attempts.map(attemptDetails).join('')}
 <section class="card pad"><h2>Shared consequences</h2><p class="muted">All residents act on the same starting world. A seeded draw settles competing claims before meals and nightly rules.</p>
 ${end?end.events.map(e=>`<p>${esc(e)}</p>`).join(''):''}
 ${start?raw('World before',start.world):''}${end?raw('World after',end.world):''}
 ${t?`<a class="more" href="#log/turn/${t}">All calls for turn ${t} ${icon('arrow',15)}</a>`:''}</section>
 <div class="paging">${t?`<a href="${turnLink(id,t-1)}">← Previous turn</a>`:''}${t<state.world.tick?`<a href="${turnLink(id,t+1)}">Next turn →</a>`:''}</div></div>`
}
async function render(){
 if(!state)return
 const token=++epoch, [view,id,t]=route()
 try{
  if(view==='people')directory()
  else if(view==='live')livePage()
  else if(view==='lands')landsPage()
  else if(view==='names')await registry(token)
  else if(view==='progress')science()
  else if(view==='invention')await invention(id,token)
  else if(view==='resident'&&person(+id))await resident(+id,token)
  else if(view==='log')await logPage(token)
  else if(view==='chronicle')await chronicle(token)
  else if(view==='turn'&&person(+id))await turnPage(+id,+t,token)
  else dashboard()
  showStream()
 }catch(e){
  if(token===epoch)main.innerHTML='<p class="pad">This record is unavailable. <a class="gold" href="#world">Return to world</a></p>'
  console.error(e)
 }
}
function go(){
 pageBefore=undefined
 main.innerHTML=''
 window.scrollTo(0,0)
 document.title=home()+' · '+(tabs[route()[0]]?.[1]||'Observer')
 navigation()
 render()
}
let streamData, pulseFlag=false, fetching=false
function activeText(s){
 return s.text||'Reading state and memories…'
}
function runningPerson(id){
 return streamData?.slots.find(s=>s.pid===+id)
}
function showStream(){
 const d=streamData
 if(!d||!state||d.tick<state.world.tick+1)return
 const [view,id,t]=route()
 if(view==='live'){
  if(!$('#slots'))return
  $('#working').textContent=d.slots.length===0&&state.health?.note==='Settled'?'Turn settled · Preparing the next calls':d.slots.length+' generating · '+d.ready+' decided · '+(100-d.slots.length-d.ready)+' waiting'
  $('#turnCount').textContent='Turn '+fmt(d.tick)
  $('#slotBar i').style.width=d.ready+'%'
  for(const slot of document.querySelectorAll('.slot')){
    slot.hidden=+slot.dataset.slot>=(d.parallel||16)
    const s=d.slots.find(s=>s.slot===+slot.dataset.slot)
    if(!s){
      if(slot.dataset.id){
        slot.textContent='Waiting'
        slot.classList.add('idle')
        delete slot.dataset.id
      }
      continue
    }
    if(+slot.dataset.id!==s.id){
      slot.dataset.id=s.id
      slot.classList.remove('idle')
      const p=person(s.pid)
      slot.innerHTML=`<div class="row">${avatar(p,32)}${link(s.pid)}<a class="more" href="${turnLink(s.pid,d.tick)}">#${s.id} ${icon('next',14)}</a></div><a href="${turnLink(s.pid,d.tick)}" class="chunk"></a>`
    }
    const box=slot.querySelector('.chunk')
    if(box.textContent!==activeText(s)){
      box.textContent=activeText(s)
      box.scrollTop=box.scrollHeight
    }
  }
 }else if(view==='world'){
  const box=$('#preview')
  if(!box)return
  const s=d.slots.find(s=>s.text)||d.slots[0]
  if(!s){box.textContent=d.ready===100?'Settling all decisions…':'Preparing the next model calls…';return}
  const text=s.text.match(/"reason"\s*:\s*"([^"]*)/)?.[1]
  box.textContent=person(s.pid).name+' · '+(text||activeText(s))
 }else if(view==='resident'||(view==='turn'&&+t===d.tick)){
  const box=$('#personalLive')
  if(!box)return
  const s=runningPerson(id)
  box.hidden=!s
  if(s)box.textContent=activeText(s)
 }
}
function livePage(){
 if(!$('#slots')){
  main.innerHTML=`<div class="title"><h1>Live inference</h1><span class="muted">Qwen3-4B-Instruct-2507 · Local inference</span></div>
  <div class="card watch"><div class="row"><b class="gold" id="turnCount"></b><span id="working">Connecting to the live stream…</span></div><div id="slotBar">${bar(0,100)}</div></div>
  <div id="slots">${Array.from({length:16},(_,i)=>`<div data-slot="${i}" class="card slot idle">Waiting</div>`).join('')}</div>
  <div class="title"><h2>${icon('book')}Last settlement</h2><a href="#chronicle" class="more">Chronicle ${icon('arrow',16)}</a></div><div id="settlement"></div><div class="title"><h2>${icon('pulse')}Latest decisions</h2><a class="more" href="#log">Full log ${icon('arrow',16)}</a></div><section class="card" id="recent"></section>`
 }
 $('#settlement').innerHTML=eraStrip(state.world)+`<div class="card pad"><b class="gold">Turn ${fmt(state.world.tick)}</b> · ${when(state.world)}
 ${state.events.map(e=>`<p>${esc(e)}</p>`).join('')}<a class="more" href="#log/turn/${state.world.tick}">Inspect outcomes ${icon('arrow',16)}</a></div>`
 if(!$('#recent').matches(':hover')||!$('#recent').children.length)$('#recent').innerHTML=liveRows()
 showStream()
}
function connectStream(){
 const connection=new EventSource('/api/live')
 connection.onmessage=e=>{
  const next=JSON.parse(e.data), prev=streamData
  streamData=next
  showStream()
  if(!prev||next.tick!==prev.tick||next.ready!==prev.ready||next.slots.map(s=>s.id).join()!=prev.slots.map(s=>s.id).join()){
   pulseFlag=true
  }
 }
 connection.onerror=()=>{if($('#working'))$('#working').textContent='Reconnecting to inference…'}
 setInterval(()=>{if(pulseFlag&&!fetching){pulseFlag=false;poll()}},450)
}


let timer
async function poll(){
 if(fetching)return
 fetching=true
 clearTimeout(timer)
 try{
  const last=state
  state=await fetchData('world')
  headingName()
  const healthy=state.health&&state.now-state.health.updated<30&&!state.health.note.startsWith('Paused')&&!state.health.note.startsWith('Retrying')
  $('#live').textContent=healthy?'Live':state.health?.note.startsWith('Retrying')?'Retrying':'Paused'
  $('#live').className=healthy?'live':''
  if(!healthy&&$('#working'))$('#working').textContent=state.health?.note||'Waiting for simulator'
  if(!last)go()
  else{
   const [view,id,t]=route()
   const advanced=state.world.tick!==last.world.tick
   if(view==='world')dashboard()
   else if(view==='live')livePage()
   else if(view==='resident') {
    if(advanced&&!pageBefore)await render()
    else if(person(+id))intent(person(+id))
   }else if(view==='turn'&&+t>last.world.tick&&(advanced||person(+id)?.status!==last.people[id-1]?.status)){
    const open=[...document.querySelectorAll('details[open]')].map(d=>d.querySelector('summary').textContent)
    await render()
    document.querySelectorAll('details').forEach(d=>d.open=open.includes(d.querySelector('summary').textContent))
   }else if(view==='log'&&!pageBefore&&scrollY<100&&!$('#log')?.matches(':hover')&&!$('#log')?.contains(document.activeElement))await render()
   else if(view==='chronicle'&&!pageBefore){
    const idle=scrollY===0&&!$('details[open]')&&!main.contains(document.activeElement)
    if(id==='gifts'){
     const history=$('#giftHistory')
     if(idle&&history&&history.dataset.key!==JSON.stringify(recentGifts()))await render()
    }else if(advanced&&idle)await render()
    else updateGiftPreview()
   }
   else if(advanced&&(view==='lands'||(view==='names'&&!pageBefore&&document.activeElement?.id!=='subject')||view==='invention'||view==='progress'||view==='people'))await render()
  }
 }catch(e){$('#live').textContent='Offline';$('#live').className='';console.error(e)}
 fetching=false
 timer=setTimeout(poll,3000)
}
window.addEventListener('hashchange',go)
window.addEventListener('keydown',e=>{if(e.key==='Escape'&&$('#map.full'))expand()})
main.addEventListener('click',e=>{
 const button=e.target.closest('[data-cmd]')
 if(!button)return
 const cmd=button.dataset.cmd
 if(cmd==='stage')$('#era'+button.dataset.id).scrollIntoView({block:'start'})
 if(cmd==='expand')expand()
 if(cmd==='layers')$('#markers').hidden=!$('#markers').hidden
 if(cmd==='in'||cmd==='out')adjustZoom(cmd==='in'?.5:-.5)
 if(cmd==='reset'){if(location.hash==='#log')go();else location.hash='log'}
 if(cmd==='older'||cmd==='latest'){
  pageBefore=button.dataset.id
  window.scrollTo(0,0)
  render()
 }
})
navigation()
connectStream()
poll()
