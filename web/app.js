'use strict'
const $ = s => document.querySelector(s), main=$('#main')
const esc = s => String(s??'').replace(/[&<>"']/g, x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]))
const places = {Orchards:'food',Woodlands:'wood',Quarry:'stone',Market:'market',Commons:'home',Harbor:'harbor'}
const tabs = {world:['world','World'],history:['clock','Archive'],live:['pulse','Live'],people:['people','Residents'],progress:['rise','Technology'],names:['book','Names'],chronicle:['clock','Chronicle'],log:['log','Decision log']}
const actions = {craft:'Craft',survey:'Survey',found:'Found town',develop:'Expand',tend:'Produce',migrate:'Move',rename:'Rename',propose:'Propose',support:'Support',oppose:'Oppose',study:'Research',explore:'Research',apply:'Prototype',restore:'Restore',generate:'Power',smelt:'Smelt',fabricate:'Fabricate',assemble:'Assemble',launch:'Launch',harvest:'Harvest',log:'Cut timber',mine:'Mine',fish:'Fish',rest:'Rest',build:'Build',visit:'Visit',talk:'Talk',seek:'Meet',vote:'Vote',steal:'Steal',trade:'Trade',share:'Share',arrival:'Arrival'}
Object.assign(actions,{garden:'Plant garden',pot:'Pot houseplant',water:'Water houseplant',cultivate:'Tend garden',reap:'Gather vegetables',hunt:'Hunt hare',adopt:'Adopt dog',tame:'Tame horse',feed_animal:'Feed animal',play:'Play with dog',haul:'Haul timber',release_animal:'Release animal'})
Object.assign(actions,{dedicate:'Propose a memorial name',immigration:'Immigration',housing:'Build housing',forage:'Forage',raise:'Raise a child',call:'Ask for food',learn:'Learn',birth:'Birth'})
// Spanish labels adapted from sentarou. Keep simulation keys and user names intact.
const spanishActions = {craft:'Elaborar',survey:'Explorar',found:'Fundar pueblo',develop:'Ampliar',tend:'Producir',migrate:'Mudarse',rename:'Renombrar',propose:'Proponer',support:'Apoyar',oppose:'Oponerse',study:'Investigar',explore:'Investigar',apply:'Prototipar',restore:'Restaurar',generate:'Generar electricidad',smelt:'Fundir',fabricate:'Fabricar',assemble:'Ensamblar',launch:'Lanzar',harvest:'Cosechar',log:'Talar',mine:'Extraer',fish:'Pescar',rest:'Descansar',build:'Construir',visit:'Visitar',talk:'Conversar',seek:'Reunirse',vote:'Votar',steal:'Robar',trade:'Comerciar',share:'Compartir',arrival:'Llegada'}
Object.assign(spanishActions,{garden:'Plantar huerto',pot:'Plantar en maceta',water:'Regar planta',cultivate:'Cuidar huerto',reap:'Recoger verduras',hunt:'Cazar liebre',adopt:'Adoptar perro',tame:'Domar caballo',feed_animal:'Alimentar animal',play:'Jugar con perro',haul:'Transportar madera',release_animal:'Liberar animal'})
Object.assign(spanishActions,{dedicate:'Proponer nombre conmemorativo',immigration:'Inmigración',housing:'Construir viviendas',pickpocket:'Robar moneda',court_motion:'Proponer tribunal',defend:'Defenderse',uphold:'Confirmar',dismiss:'Desestimar',forage:'Recolectar',raise:'Criar un hijo',call:'Pedir comida',learn:'Aprender',birth:'Nacimiento'})
const spanishLabels = {
 Orchards:'Huertos',Woodlands:'Bosques',Quarry:'Cantera',Market:'Mercado',Commons:'Plaza',Harbor:'Puerto',Orbit:'Órbita',
 Morning:'Mañana',Afternoon:'Tarde',Evening:'Atardecer',Night:'Noche',
 Spring:'Primavera',Summer:'Verano',Autumn:'Otoño',Winter:'Invierno',
 Clear:'Despejado',Cloudy:'Nublado',Windy:'Ventoso',Rain:'Lluvia',Storm:'Tormenta',Snow:'Nieve',
 'Equal shares':'Reparto equitativo','Common table':'Mesa común','Private stores':'Reservas privadas',
 Irrigation:'Riego',Breakwater:'Rompeolas','Tree nursery':'Vivero',Stoneworks:'Cantería',Granary:'Granero',Bathhouse:'Casa de baños',
 Full:'Normal', Half:'Mitad', Quarter:'Cuarto', Archive:'Archivo', Society:'Sociedad', World:'Mundo', Live:'En vivo', Residents:'Residentes', Technology:'Tecnología', Names:'Nombres',
 Chronicle:'Crónica', 'Decision log':'Registro de decisiones', 'Read only':'Solo lectura',
 'Live inference':'Inferencia en vivo', 'Live decisions':'Decisiones en vivo', 'View log':'Ver registro',
 'Watch inference':'Ver inferencia', 'Name history':'Historial de nombres', Settlements:'Asentamientos',
 'Technology & growth':'Tecnología y crecimiento', 'Town jobs':'Empleos', 'Great people':'Grandes figuras',
 Population:'Población', Food:'Alimentos', Timber:'Madera', Stone:'Piedra', Treasury:'Tesoro',
 Energy:'Energía', Coins:'Monedas', Year:'Año', Day:'Día', Turn:'Turno', Living:'Habitantes',
 'Missed meals':'Comidas omitidas', Foraged:'Recolectadas', Critical:'En estado crítico',
 Births:'Nacimientos', Deaths:'Muertes', Ended:'Finalizado', Retrying:'Reintentando', Paused:'En pausa',
 Memorial:'Memorial', 'All actions':'Todas las acciones', 'Available actions':'Acciones disponibles'
}
const tr = key => state?.language==='es' && Object.hasOwn(spanishLabels,key) ? spanishLabels[key] : key
const actionText = key => (state?.language==='es'&&spanishActions[key]) || actions[key] || String(key).replace(/^[hwuxjft]_/, '').replaceAll('_',' ')
const modelLabel = () => state?.model ? esc(state.model)+' · '+esc(state.backend||'llama.cpp') : ''
const tag = a => `<span class="tag ${esc(a)}">${esc(actionText(a))}</span>`
const greatTag = p => p.great?`<span class="tag greatPerson">${esc(p.great.title)}</span>`:''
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
const when = w=>`${tr('Day')} ${w.day} · ${tr(w.phase)} · ${tr(w.season)} · ${tr(w.weather)}`
// Identities outlive individuals. The next stream can also arrive before its roster.
const roster = new Map()
const person = id => roster.get(+id) || {id:+id,name:'Resident #'+Number(id),role:''}
const link = id=>`<a class="gold" href="#resident/${+id}">${esc(person(id).name)}${person(id).died!=null?' · Deceased':''}</a>`
const byName=(a,b)=>a.name.localeCompare(b.name)||a.id-b.id
const allResidents=()=>[...roster.values()].sort(byName)
const livingAt=tick=>[...roster.values()].filter(p=>(p.born??0)<=tick&&(p.died==null||p.died>tick)).length
const turnTotal=()=>state.total??state.people.length
const emptyWorld='No living residents. The archive is still available.'
const block = (ic,title,body,extra='')=>`<section class="card"><div class="heading"><h2>${icon(ic,20)}${title}</h2>${extra}</div>${body}</section>`
const route = ()=>(location.hash.slice(1)||'world').split('/')
let state, epoch=0, pageBefore, activeTab
async function fetchData(path,params={}){
 const res=await fetch('/api/'+path+'?'+new URLSearchParams(Object.entries(params).filter(([,v])=>v!==undefined)))
 if(!res.ok)throw Error(res.status)
 return res.json()
}
const publicName=(key,w=state.world)=>w.names?.labels?.[key]??key
const label=(key,w)=>esc(publicName(key,w)===key ? tr(key) : publicName(key,w))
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
function sourceCard(r){
 if(!r)return ''
 const href=r.pid?turnLink(r.pid,r.tick):'#history/'+r.tick
 return '<br><a class="gold" href="'+href+'">R'+r.id+' · T'+r.tick+' ↗</a> · '+esc(r.kind)+'<br>'+esc(r.text)
}
function nameEvent(r){
 const who=person(r.pid)
 return `<article class="logRow">
 <a href="#resident/${r.pid}">${avatar(who,42)}</a>
 <div><div class="row"><b>${esc(r.old)} → ${esc(r.new||'No name')}</b>${tag(r.status)}<small>${tr('Turn')} ${fmt(r.tick)}</small></div>
 <p class="result">${esc(r.detail)}${sourceCard(r.source)}</p>${r.honoree?'<p>In memory of '+link(r.honoree)+'</p>':''}
 ${['support','oppose','failed','expired','rejected'].includes(r.status)?`<p>${esc(r.reason)}</p>`:''}
 <div class="recordLinks"><a href="${turnLink(r.pid,r.tick)}">${esc(who.name)} · Turn ${r.tick} ↗</a>
 ${r.pid!==r.proposer||r.tick!==r.origin?`<a href="${turnLink(r.proposer,r.origin)}">Proposal · Turn ${r.origin} ↗</a>`:''}
 <a href="${registryLink(r.key)}">${tr('Name history')} ↗</a>
 ${r.yes+r.no?`<small>${r.yes} for · ${r.no} against</small>`:''}</div></div></article>`
}
async function registry(token){
 const key=decodeURIComponent(route()[1]||''), names=state.world.names
 const data=await fetchData('names',{key,before:pageBefore})
 if(token!==epoch)return
 const residents=allResidents()
 const open=Object.values(names?.pending||{}).filter(b=>!key||key===b.key)
 const fields=Object.entries(names?.labels||{}).filter(([k])=>!state.world.lands?.[k]||state.world.lands[k].founded!=null)
 const choice=(k,v,original)=>`<option value="${esc(k)}" ${key===k?'selected':''}>${esc(v)}${original&&v!==original?' · originally '+esc(original):''}</option>`
 main.innerHTML=`<div class="title"><h1>${tr('Name history')}</h1><small>Stable identities · Original names retained</small></div>
 <div class="filters"><select aria-label="Name history" id="subject"><option value="">All names</option>
 <optgroup label="Places, works and discoveries">${fields.map(([k,v])=>choice(k,v,k)).join('')}</optgroup>
 <optgroup label="Residents">${residents.map(p=>choice('person:'+p.id,p.name,p.original_name)).join('')}</optgroup></select></div>
 <section class="card pad"><h2>${icon('book')} Naming rules</h2>
 <p class="guide">Each resident may choose their own name. Public changes need a majority of votes cast, with at least five supporting residents besides the proposer. Ballots stay open for up to six turns. Previous names and the original records remain searchable.</p>
 ${names?.dedications?'<h3>Named in remembrance</h3>'+Object.entries(names.dedications).map(([k,r])=>'<p><a class="gold" href="'+registryLink(k)+'">'+esc(r.name)+'</a> · '+link(r.honoree)+' · T'+r.tick+'<br>'+esc(r.reason)+'</p>').join(''):''}
 ${open.map(b=>`<div class="proposal"><b>${esc(b.old)} → ${esc(b.new)}</b><p>${esc(b.reason)}${sourceCard(b.source)}</p><div class="recordLinks"><a href="${turnLink(b.proposer,b.origin)}">Proposed by ${esc(person(b.proposer).name)} ↗</a><small>${b.yes.length} for · ${b.no.length} against · Closes turn ${b.deadline}</small></div></div>`).join('')}
 </section><div class="title"><h2>Decisions and votes</h2></div><section class="card">${data.rows.map(nameEvent).join('')||'<p class="pad">No naming decisions recorded here yet. Existing names remain in use.</p>'}</section>
 ${pagination(data.more,data.rows.at(-1)?.id)}`
 $('#subject').onchange=e=>{location.hash=e.target.value?registryLink(e.target.value):'#names'}
}
function mapTarget(){
 const key=decodeURIComponent(route()[1]||'Alderfall')
 return key==='region'||state.world.lands?.[key]?.founded!=null?key:'Alderfall'
}
function population(key){return state.people.filter(p=>(p.town||'Alderfall')===key)}
// Labels are placed in map pixels. The view keeps them on screen.
function regionPins(w,people=state.people){
 return Object.entries(w.lands).filter(([k])=>k!=='Orbit').map(([k,land],i)=>{
  const [x,y]=drawAtlas.pins[i]
  const known=land.founded!=null
  const title=known?label(k,w):land.survey?esc(land.biome):'Uncharted'
  return {x:x*5.6,y:y*3.2,cls:known?'':'unfounded',href:known?townLink(k):'#lands/'+encodeURIComponent(k),
   html:`${icon(known?'home':'pin',14)}${title}<span>${known?people.filter(p=>(p.town||'Alderfall')===k).length:land.survey+'/'+land.goal}</span>`}
 })
}
function townPins(key,w,residents=population(key)){
 const spots=key==='Orbit'?{Commons:[280,52],Market:[150,200],Harbor:[410,200]}:Layouts[w.lands?.[key]?.biome||'River'].places
 return Object.entries(places).filter(([name])=>spots[name]).map(([name,ic])=>{
  const [x,y,,ry]=spots[name]
  return {x,y:ry?y-ry-10:y,toX:x,toY:y,href:`#people/${name}/${encodeURIComponent(key)}`,title:'See residents in '+label(name),
   html:`${icon(ic,15)}${label(name,w)}<span>${residents.filter(p=>p.place===name).length}</span>`}
 })
}
let mapView
function drawMap(w){
 mapView??=new MapView($('#map'),{onZoom:(least,most)=>{$('[data-cmd="out"]').disabled=least;$('[data-cmd="in"]').disabled=most}})
 const key=w.lands?mapTarget():'Alderfall',region=key==='region'
 mapView.update({key,world:w,people:region?[]:population(key),deceased:state.deceased,pins:region?regionPins(w):townPins(key,w)})
}
function mapNav(w){
 if(!w.lands)return ''
 const current=mapTarget()
 return `<div class="mapNav">
 <a href="#world/region" class="${current==='region'?'selected':''}">${icon('world',16)} Region</a>
 ${Object.entries(w.lands).filter(([,l])=>l.founded!=null).map(([k])=>`<a class="${k===current?'selected':''}" href="${townLink(k)}">${label(k)} · ${population(k).length}</a>`).join('')}
 <a href="#lands">${tr('Settlements')} ${icon('arrow',15)}</a></div>`
}
const blockedReason={jobs:'All jobs filled',storage:'Storage full',supplies:'Insufficient supplies'}
function jobRow(name,entry){
 const {applications,filled,capacity,jobs,storage,supplies}=entry
 const rejected=jobs+storage+supplies
 return `<div class="jobRow">
  <div class="jobTown"><b>${esc(name)}</b><span>${fmt(applications)} application${applications===1?'':'s'}</span></div>
  <div class="jobFill" title="Jobs filled out of total slots at the end of the shift"><span><strong>${fmt(filled)} / ${fmt(capacity)}</strong> jobs filled</span>${bar(filled,capacity)}</div>
  <div class="jobReasons" title="Each rejected application counts once, under the first reason that blocked production."><b class="${rejected?'down':''}">${fmt(rejected)} rejected</b>
   <span>Jobs full <strong>${fmt(jobs)}</strong></span><span>Storage full <strong>${fmt(storage)}</strong></span><span>Supplies short <strong>${fmt(supplies)}</strong></span>
  </div>
 </div>`
}
function jobReport(w,focus,expanded=false){
 const keys=Object.keys(w.employment||{})
 if(!keys.length)return ''
 const selected=keys.includes(focus)?[focus]:keys
 const rows=selected.map(key=>jobRow(publicName(key,w),w.employment[key])).join('')
 let content=rows
 if(selected.length>1){
  const total={applications:0,filled:0,capacity:0,jobs:0,storage:0,supplies:0}
  for(const key of selected)for(const field of Object.keys(total))total[field]+=w.employment[key][field]
  content=jobRow('All towns',total)+`<details class="jobBreakdown" ${expanded?'open':''}>
   <summary>By town · ${selected.length}</summary>${rows}</details>`
 }
 return `<section class="card jobReport" aria-label="Town jobs for turn ${fmt(w.tick)}">
  <div class="jobHeading"><b>${icon('build',18)}${tr('Town jobs')}</b><small>${focus?'Last shift · ':''}${tr('Turn')} ${fmt(w.tick)}</small>
   <a href="#log/produce/${w.tick}">Produce log · All towns ${icon('arrow',15)}</a></div>
  ${content}
  ${focus?'':'<small class="jobNote">Capacity reflects the end of the shift. Each rejection counts once, under the first reason that blocked production.</small>'}
 </section>`
}
function townCard(key,l){
 const residents=population(key)
 const founded=l.founded!=null
 return `<div class="card pad town"><div class="row"><h2>${icon(founded?'home':'world')} ${founded||l.survey?label(key):'Uncharted · '+esc(l.biome)}</h2>
 ${tag(founded?'settled':l.survey>=l.goal?'surveyed':l.survey?'exploring':'uncharted')}</div>
 <p>${esc(l.biome)} · ${esc(l.resource)}</p>
 ${founded?`<div class="changes"><div><span>Population</span>${residents.length} / ${l.capacity}</div><div><span>Building tier</span>${l.level}</div></div>
 <p>${l.level>=6?'Largest buildings complete':`Construction · ${l.work} / ${l.required}`}</p>${bar(l.level>=6?1:l.work,l.level>=6?1:l.required)}
 ${state.world.employment?.[key]?`<div class="townJobs"><h3>${tr('Town jobs')} · Turn ${fmt(state.world.tick)}</h3>${jobRow(publicName(key),state.world.employment[key])}</div>`:''}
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
 main.innerHTML=`<div class="title"><h1>${tr('Settlements')}</h1><a class="more" href="#world/region">${icon('world')} View region</a></div>
 <p class="guide">Surveys reveal new terrain. Founding a town, constructing buildings and moving between settlements are voluntary. Residents share public stores and can meet people in their own town. Population counts include living residents only.</p>
 <div class="townGrid">${ordered.map(([k,l])=>townCard(k,l)).join('')}</div>`
}

function navigation(){
 const tab=route()[0]
 activeTab=tab==='lands'?'world':tab==='invention'?'progress':tab==='resident'?'people':tab==='turn'?'log':tab
 $('nav').innerHTML=Object.entries(tabs).map(([k,[ic,t]])=>`<a href="#${k}" ${k===activeTab?'aria-current="page"':''}>${icon(ic)}${tr(t)}</a>`).join('')
 $('#readonly').innerHTML=icon('eye',16)+tr('Read only')
 $('footer').innerHTML=`<span>${icon('brain',16)} ${modelLabel()}</span><span><a href="https://github.com/WebWalker3D/Emergent-Worlds" target="_blank" rel="noopener noreferrer">Emergent Worlds by Blaine Bouvier</a></span>`
}
const conditionTag=p=>p.condition?`<span class="tag condition ${esc(p.condition)}">${esc(p.condition)}</span>`:''
function census(w){
 const life=w.life
 if(!life)return ''
 const critical=state.people.filter(p=>p.condition==='Critical').length
 const missed=state.people.filter(p=>p.hunger>0).length
 const greatPeople=state.people.filter(p=>p.great).length
 return `<div class="wellbeing card">
  <div class="census">
   <b>${icon('pulse',19)} ${tr('Year')} ${fmt(life.year)}</b>
   <a href="#people">${tr('Living')} <strong>${fmt(state.people.length)} / ${fmt(life.target)}</strong></a>
   <a href="#people/hunger" title="${fmt(missed)} living residents with a missed meal streak">${tr('Missed meals')} <strong class="${life.missed?'down':''}">${fmt(life.missed)}</strong></a>
   <span>${tr('Foraged')} <strong>${fmt(life.gathered)}</strong></span>
   <a href="#people/critical">${tr('Critical')} <strong class="${critical?'down':''}">${fmt(critical)}</strong></a>
   <a href="#people/descendants">${tr('Births')} <strong>${fmt(life.births)}</strong></a>
   <a href="#people/memorial">${tr('Deaths')} <strong>${fmt(life.deaths)}</strong></a>
   ${greatPeople?`<a href="#people/great">${tr('Great people')} <strong>${fmt(greatPeople)}</strong></a>`:''}
  </div>
  <details class="lifeGuide"><summary>Health &amp; family rules</summary>
   <div><p><b>Meals.</b> One ration restores 8 nutrition and, at 56 nutrition or higher, 4 health. A missed meal costs 12 nutrition and up to 12 energy. Hunger continues at zero energy. Poor nutrition reduces yields and rest. Zero health is fatal.</p>
   <p><b>Getting food.</b> Residents eat from personal stores first, then the pantry. Talking about a meal moves no food. Someone must harvest, fish or share. On land, anyone aged six or older with no food can forage one ration per turn from local stocks, even at zero energy.</p>
   <p><b>Generations.</b> A year lasts 112 turns. Healthy, supplied adults can choose to raise a child when a bed is free and the population is below target. Children can ask for food, learn skills from age six and start work at 18. Residents can die of starvation or old age. The <a class="gold" href="#people/memorial">memorial</a> preserves their records.</p></div>
   <small>${tr('Missed meals')} and foraging reflect the last settled turn. Births and deaths are cumulative since turn ${fmt(life.since)}.</small>
  </details>
 </div>`
}
function lifeEvents(w){
 if(!w.life)return ''
 const items=[]
 for(const p of roster.values()){
  if(p.born&&p.born===w.tick)items.push(`<a href="${turnLink(p.id,w.tick)}">${tag('birth')} ${esc(p.name)} ↗</a>`)
  if(p.died===w.tick)items.push(`<a href="${turnLink(p.id,w.tick)}">${tag('Death')} ${esc(p.name)} · ${esc(p.cause)} ↗</a>`)
  if(p.great?.since===w.tick)items.push(`<a href="${turnLink(p.id,w.tick)}">${greatTag(p)} ${esc(p.name)} ↗</a>`)
 }
 return `<div class="changes">${[['Year',w.life.year],['Living',livingAt(w.tick)],['Missed meals',w.life.missed],['Rations foraged',w.life.gathered],['Total births',w.life.births],['Total deaths',w.life.deaths]].map(([k,n])=>`<div><span>${k}</span>${fmt(n)}</div>`).join('')}</div>${items.length?`<div class="recordLinks">${items.join('')}</div>`:''}`
}
function metrics(w){
 return [['people','Population',state.people.length],['food','Food',w.food],['wood','Timber',w.wood],['stone','Stone',w.stone],['treasury','Treasury',w.treasury]].map(([k,name,v])=>{
 const diff=k==='people'?(w.tick&&w.life?v-livingAt(w.tick-1):null):v-state.history.at(-2)?.[k]
 return `<div title="${k==='people'?'Residents':'Public stores · change since previous turn'}"><span class="statIcon ${k}">${icon(k,22)}</span><div><small>${tr(name)}</small><strong>${fmt(v)}</strong>${diff?`<small class="delta ${diff<0?'down':''}">${signed(diff)}</small>`:''}</div></div>`
 }).join('')
}
function liveRows(){
 return state.feed.map(a=>{
  const p=person(a.pid)
  return `<a class="feedRow" href="${turnLink(p.id,a.tick)}">${avatar(p,38)}<div><div class="row"><b>${esc(p.name)}</b>${tag(a.decision.action)}<time>${time(a.ended)}</time></div><p>${esc(a.decision.reason)}</p></div></a>`
 }).join('')||`<p class="pad">${state.people.length?'Waiting for the first decisions…':emptyWorld}</p>`
}
function projects(w){
 return block('build','Town projects',`<div class="projects">${Object.entries(w.projects).map(([name,v])=>`<div title="${esc(v.benefit)}"><div class="row"><b>${label(name)}</b><small>Lv. ${v.level}</small><span>${v.progress} / ${v.goal}</span></div>${bar(v.progress,v.goal)}<small>${esc(v.benefit)}</small></div>`).join('')}</div>`)
}
function votes(w){
 const total=Object.values(w.votes).reduce((a,b)=>a+b,0)
 return block('vote','Food policy',`<div class="votes pad"><p>In force <b class="gold">${label(w.policy)}</b></p>${Object.entries(w.votes).map(([name,n])=>`<div class="row"><span>${label(name)}</span>${bar(n,total)}<b>${n}</b></div>`).join('')}<small>${total} votes · Counted at night</small></div>`)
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
 <a class="crumb" href="#progress">${icon('back',16)} ${tr('Technology & growth')}</a>
 <section class="card pad"><h1>${label(item.name)}</h1><p>${item.benefit}</p>
 <div class="changes"><div>Research · ${research} / ${item.theory}</div><div>Prototype · ${prototype} / ${item.trials}</div><div>${state.development.prices[item.era]} per prototype action</div></div>
 </section>${block('people','Contributions & attempts',history.rows.map(r=>`<a class="logRow" href="${turnLink(r.pid,r.tick)}">${avatar(person(r.pid))}<div><div class="row"><b>${esc(person(r.pid).name)}</b>${tag(r.action)}<small>${tr('Turn')} ${r.tick} · Action ${r.rank}</small></div><p>${esc(r.effect)}</p></div>${icon('next',16)}</a>`).join('')||'<p class="pad">No attempts yet.</p>',`<small>${history.rows.length} records</small>`)}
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
 main.innerHTML=`<div class="title"><h1>${tr('Technology & growth')}</h1><small>${tr('Day')} ${w.day} · Turn ${w.tick} settled</small></div>
 <div class="eras">${info.eras.map((e,i)=>`<button class="${i===c.era?'active':i<c.era?'done':''}" data-cmd="stage" data-id="${i}">${e}</button>`).join('')}</div>
 <section class="card pad pressure"><div class="row"><h2>${icon('rise')}${eraName(w)} era</h2><small>Since turn ${c.since}</small></div>
 ${info.pressure.map(s=>`<p>${esc(s)}</p>`).join('')}
 <div class="changes">${[['Soil',c.soil+'%'],['Pollution',c.pollution+'%'],['Missed meals',w.life?.missed??c.missed],['Timber',w.wood],['Stone',w.stone],['Metal',c.metal],['Power',c.power],['Shortfall',c.shortage],['Parts',c.parts]].map(([k,v])=>`<div><span>${k}</span>${v}</div>`).join('')}</div></section>
 <p class="guide">Residents choose what to study. A discovery takes effect only after they build its prototype. Earlier projects stay available, even after a new era begins. Select a technology for the full list of contributors, including failed attempts.</p>
 ${pipeline.join('')}`
}


function mapMarkup(){return `     <div id="map"><div id="viewport" tabindex="0" role="region" aria-label="Settlement map. Arrow keys move, plus and minus zoom."><canvas></canvas><div id="markers"></div></div>
      <nav class="mapPeople" aria-label="Residents on this map"></nav><div class="mapTip" hidden></div><div class="mapHint" role="status"></div>
      <div class="tools left">${btn('out','minus','Zoom out') }${btn('in','zoom','Zoom in')}</div>
      <div class="tools right">${btn('layers','layers','Toggle labels and residents') }${btn('expand','expand','Expand map')}</div>
     </div>
`}
function dashboard(){
 const w=state.world
 if(!$('#map')){
  main.innerHTML=`<div class="worldTop"><div id="date"></div><div id="progress"></div></div>
    <div id="mapNav"></div><div id="census"></div><div id="townJobs"></div><div id="giftNotice" aria-live="polite"></div><div class="dashboard"><div class="land">
${mapMarkup()}     <section class="card metrics"></section></div>
     <section class="card feed"><div class="heading"><h2>${icon('pulse',21)}${tr('Live decisions')}</h2><a class="more" href="#log">${tr('View log')} ${icon('arrow',16)}</a></div><a class="preview" href="#live"><b>${tr('Watch inference')} →</b><div id="preview">Waiting for the model…</div></a><div id="feed"></div></section>
    </div><div id="eraStrip"></div><div class="dashboard lower"></div>`
 }
 updateGiftNotice()
 const clockIcon=['Evening','Night'].includes(w.phase)?'moon':'sun'
 $('#date').innerHTML=`<h1>${tr('Day')} ${fmt(w.day)}</h1><span class="season">${icon('leaf')}${tr(w.season)}</span><span>${icon(clockIcon)}${tr(w.phase)}</span><span>${icon(w.weather==='Clear'?'sun':'cloud')}${tr(w.weather)}</span>`
 const total=turnTotal()
 $('#progress').innerHTML=total?`<b>${tr('Turn')} ${fmt(w.tick+1)}</b>${bar(state.progress,total)}<span>${fmt(state.progress)}/${fmt(total)} decided</span>`:`<a class="gold" href="#people/memorial">${emptyWorld}</a>`
 if(!total)$('#preview').textContent='No model calls pending'
 if($('#map').dataset.tick!==String(w.tick)){
  $('#mapNav').innerHTML=mapNav(w)
  const rulesOpen=$('.lifeGuide')?.open
  $('#census').innerHTML=census(w)
  $('#townJobs').innerHTML=jobReport(w,mapTarget(),$('.jobBreakdown')?.open)
  if(rulesOpen&&$('.lifeGuide'))$('.lifeGuide').open=true
  $('.metrics').innerHTML=metrics(w)
  $('#eraStrip').innerHTML=eraStrip(w)
  $('.lower').innerHTML=projects(w)+votes(w)
  $('#map').dataset.tick=w.tick
 }
 drawMap(w)
 showStream()
 const feed=$('#feed')
 if(!feed.matches(':hover')&&!feed.contains(document.activeElement)&&feed.scrollTop<2||!feed.children.length)feed.innerHTML=liveRows()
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
 const [,scope,region]=route()
 const memorial=scope==='memorial'
 const source=memorial?state.deceased:state.people
 const life=state.world.life
 const great=!!state.world.great_people
 const filtersVersion=`${!!life}/${great}`
 if($('#residents')?.dataset.filtersVersion!==filtersVersion){
  const search=$('.filters input')?.value||''
  main.innerHTML=`<div class="title"><h1>${tr(memorial?'Memorial':'Residents')} <small id="count" aria-live="polite"></small></h1><div class="rosterTabs"></div></div>
   <div class="filters"><label>${icon('search')}<input type="search" placeholder="Search by name or ID" aria-label="Search by name or ID"></label>
   <select aria-label="Location" id="location"><option value="">All locations</option>${placeOptions(Object.keys(places),scope)}</select>
   <select aria-label="Town" id="town"></select><select aria-label="Role" id="role"></select>
   ${!memorial&&life?`<select aria-label="Health" id="condition"><option value="">All conditions</option>
   <option value="missed" ${scope==='hunger'?'selected':''}>Missed a meal</option>${filterOptions(['Healthy','Hungry','Malnourished','Ill','Critical'],scope==='critical'?'Critical':null)}</select>`:''}
   ${life?`<select aria-label="Generation" id="generation"><option value="">All generations</option><option value="founders">Founders</option><option value="descendants" ${scope==='descendants'?'selected':''}>Born here</option></select>`:''}
   ${great?`<select aria-label="Great people" id="great-person"><option value="">All profiles</option><option value="great" ${scope==='great'?'selected':''}>${tr('Great people')}</option></select>`:''}
   </div><div id="residents" data-filters-version="${filtersVersion}"></div>`
  $('.filters input').value=search
  $('.filters').oninput=directory
 }
 const town=$('#town'),place=$('#location'),role=$('#role')
 const health=$('#condition')?.value,generation=$('#generation')?.value,greatOnly=$('#great-person')?.value
 if(town.dataset.tick!==String(state.world.tick)){
  $('.rosterTabs').innerHTML=life||state.deceased.length?`<a href="#people" ${memorial?'':'aria-current="page"'}>${tr('Living')} · ${fmt(state.people.length)}</a><a href="#people/memorial" ${memorial?'aria-current="page"':''}>Memorial · ${fmt(state.deceased.length)}</a>`:''
  const towns=Object.keys(state.world.lands||{}).filter(k=>state.world.lands[k].founded!=null)
  town.innerHTML='<option value="">All towns</option>'+placeOptions(towns,town.dataset.tick?town.value:decodeURIComponent(region||''))
  place.innerHTML='<option value="">All locations</option>'+placeOptions(Object.keys(places),place.value)
  role.innerHTML='<option value="">All roles</option>'+filterOptions([...new Set(source.map(p=>p.role))].sort(),role.value)
  town.dataset.tick=state.world.tick
 }
 const q=$('.filters input').value.trim().toLowerCase()
 const people=source.filter(p=>(!town.value||(p.town||'Alderfall')===town.value)&&(!place.value||p.place===place.value)&&(!role.value||p.role===role.value)
   &&(!health||(health==='missed'?p.hunger>0:p.condition===health))
   &&(!generation||(generation==='founders'?!p.born:!!p.born))
   &&(!greatOnly||p.great)
   &&(String(p.id)===q.replace(/^#/,'')||[p.name,...p.former_names||[]].some(n=>n.toLowerCase().includes(q))))
   .sort((a,b)=>(memorial?b.died-a.died:0)||byName(a,b))
 $('#count').textContent=people.length===source.length?fmt(source.length):fmt(people.length)+' of '+fmt(source.length)
 const empty=source.length?'No residents match these filters.':memorial?'No deaths have been recorded.':emptyWorld
 $('#residents').innerHTML=people.map(p=>`<a class="card resident ${memorial?'memorial':''}" href="#resident/${p.id}">${avatar(p,56)}<div><b>${esc(p.name)}</b><p>${esc(p.role)} · Age ${p.age}${p.generation?' · Gen '+p.generation:''}</p><small>${icon('pin',13)} ${label(p.place)} · ${label(p.town||'Alderfall')}</small>
 ${memorial?`<p>Died turn ${fmt(p.died)} · ${esc(p.cause)}</p>`:p.condition?`<div class="row">${conditionTag(p)}<small>Health ${p.health}${p.hunger?' · Missed '+p.hunger:''}</small></div>`:''}
 ${p.great?`<div class="row">${greatTag(p)}</div>`:''}
 </div>${icon('next')}</a>`).join('')||`<p>${empty}</p>`
}

function pagination(more,before){
 return `<div class="paging">${pageBefore?'<button data-cmd="latest">Back to latest</button>':''}${more?`<button data-cmd="older" data-id="${before}">Older entries ${icon('arrow',16)}</button>`:''}</div>`
}
function deltas(a,b){
 if(!a)return ''
 const changes=['name','age','role','condition','health','nutrition','hunger','energy','food','coins','town','place','belief','motivation'].map(k=>[k==='hunger'?'Missed in a row':k,a[k]??'—',b[k]??'—'])
 if(a.great?.key!==b.great?.key)changes.push(['Great person',a.great?.title||'—',b.great?.title||'—'])
 if(b.children?.length!==a.children?.length&&b.children?.length){
  const names=p=>p.children?.map(id=>person(id).name).join(', ')||'None'
  changes.push(['Children',names(a),names(b)])
 }
 if(a.tool||b.tool){
  const kit=p=>p.tool?p.tool.name+' ('+p.tool.durability+')':'none'
  changes.push(['Tool',kit(a),kit(b)])
 }
 if(a.expertise&&b.expertise) ['Welfare','Industry','Knowledge'].forEach((s,i)=>changes.push([s+' skill',a.expertise[i],b.expertise[i]]))
 for(const id of new Set([...Object.keys(a.relationships||{}),...Object.keys(b.relationships||{})])){
  changes.push(['Bond with '+person(id).name,a.relationships?.[id]||0,b.relationships?.[id]||0])
 }
 return `<div class="changes">${changes.filter(([,f,t])=>f!==t).map(([k,f,t])=>`<div><span>${esc(k)}</span> ${esc(f)} <em>→</em> ${esc(t)}</div>`).join('')||'No personal state changes'}</div>`
}
function pastRow(r,i,rows){
 const earlier=rows[i+1]?.person
 return `<a class="past" href="${turnLink(r.pid,r.tick)}"><div class="row"><small>${r.tick?'Turn '+fmt(r.tick)+' · Day '+fmt(Math.ceil(r.tick/4)):'Founding'}</small>${tag(r.action)}${r.person.died===r.tick?tag('Death'):''}${icon('next',16)}</div>
  ${r.decision?`<p>“${esc(r.decision.reason)}”</p>`:''}<p class="result">${esc(r.effect)}</p>
  ${r.person.died===r.tick?`<p class="down">Final record · ${esc(r.person.cause)}</p>`:''}
  ${deltas(earlier,r.person)}</a>`
}
function healthProfile(p){
 if(!p.condition)return ''
 const meter=(name,value)=>`<div class="vital${value<=25?' low':''}"><div class="row"><span>${name}</span><b>${fmt(value)} / 100</b></div>${bar(value,100)}</div>`
 return `<div class="healthProfile"><div class="row">${conditionTag(p)} <small>Generation ${fmt(p.generation)} · #${fmt(p.id)}</small></div>
  ${p.died!=null?`<p class="epitaph">${esc(p.cause)} · <a class="gold" href="${turnLink(p.id,p.died)}">Died turn ${fmt(p.died)} ↗</a></p>`:''}
  ${meter('Health',p.health)}${meter('Nutrition',p.nutrition)}
  <small>Consecutive missed meals · ${fmt(p.hunger)}</small>
  ${p.last_meal?`<small>Last meal · ${p.last_meal==='pantry'?'Public pantry':p.last_meal==='town'?'Town reserves':'Personal stores'}</small>`:''}
  ${p.vocation?`<small>Learning a trade · ${esc(p.vocation)}</small>`:''}
  <h3>Family</h3>
  <a class="gold" href="${turnLink(p.id,p.born||0)}">${p.born?'Born turn '+fmt(p.born):'Founder · Turn 0'} ↗</a>
  ${p.parent!=null?`<p>Parent · ${link(p.parent)}</p>`:''}
  <p>Children · ${p.children?.length?p.children.map(link).join(', '):'None'}</p></div>`
}
function facility(w,town,k){
 const id='facility:'+town+':'+k
 return w.names?.dedications?.[id]?'<a class="gold" href="'+registryLink(id)+'">'+esc(publicName(id,w))+'</a>':esc(k)
}
function household(p){
 const rows=[]
 if(p.garden)rows.push('Garden · '+(p.garden.grown?'ready to harvest':'needs tending')+' by T'+p.garden.until)
 if(p.houseplant)rows.push('Houseplant · water by T'+p.houseplant.until)
 if(p.animal)rows.push(esc(p.animal.name||p.animal.species)+' · feed by T'+p.animal.until+(p.animal.age==null?'':'<br>'+p.animal.age+' shifts · health '+p.animal.health+' · bond '+(p.animal.bond||0)))
 return rows.join('<br>')
}
function profile(p){
 const ties=Object.entries(p.relationships||{}).sort((a,b)=>b[1]-a[1])
 return `<div class="card bio pad ${p.died!=null?'memorial':''}">${avatar(p,80)}<h1>${esc(p.name)}</h1><p>${esc(p.trait)} ${esc(p.role.toLowerCase())} · Age ${p.age}</p><small>${icon('pin',15)} ${label(p.place)} · ${label(p.town||'Alderfall')}</small>
  <a class="more" href="${registryLink('person:'+p.id)}">${p.former_names?.length?'Previously '+esc(p.former_names.join(', ')):'Name history'} ↗</a>
  ${healthProfile(p)}${personalLinks(p)}
  ${household(p)?'<h3>Plants & animals</h3><p>'+household(p)+'</p>':''}
  ${p.guardian?'<p>Guardian · '+link(p.guardian)+'</p>':''}
  ${p.mentor?'<p>Mentor · '+link(p.mentor)+'</p>':''}
  ${p.savings?'<p>Savings · '+fmt(p.savings)+' coins</p>':''}
  ${p.milestones?.length?'<h3>Milestones</h3>'+p.milestones.slice().reverse().map(m=>'<p><a class="gold" href="'+turnLink(p.id,m.tick)+'">T'+m.tick+'</a> · '+esc(m.text)+'</p>').join(''):''}
  ${p.town?`<h3>Equipment</h3><p>${p.tool?label(p.tool.name)+' · +'+p.tool.bonus+' · '+p.tool.durability+' uses left':'No tools'}</p><a class="more" href="${townLink(p.town)}">Town map ↗</a>`:''}
  <div class="personal">${[['Energy',p.energy],['Food',p.food],['Coins',p.coins]].map(([name,v])=>`<div><small>${tr(name)}</small><strong>${v}</strong></div>`).join('')}</div>
  ${p.expertise?`<h3>Expertise</h3><div class="changes">${p.expertise.map((n,i)=>`<div><span>${['Welfare','Industry','Knowledge'][i]}</span>${n}</div>`).join('')}</div>`:''}
  ${p.parent||p.children?.length||p.guardian?'<h3>Family</h3><p>'+[p.parent?'Parent '+link(p.parent):'',p.guardian?'Guardian '+link(p.guardian):'',p.children?.length?'Children '+p.children.map(link).join(', '):''].filter(Boolean).join('<br>')+'</p>':''}
  ${p.mentor?'<p>Mentor '+link(p.mentor)+'</p>':''}
  ${p.career?'<p>'+esc(p.career)+' · '+p.experience+' shifts</p>':''}
  ${p.milestones?.length?'<h3>Milestones</h3>'+p.milestones.map(m=>'<p><a class="gold" href="'+turnLink(p.id,m.tick)+'">T'+m.tick+'</a> '+esc(m.text)+'</p>').join(''):''}
  <h3>Belief</h3><p>${esc(p.belief)}</p><h3>Motivation</h3><p>${esc(p.motivation)}</p>
  ${p.great?`<div class="greatProfile"><h3>Great person</h3>${greatTag(p)}<p>${esc(p.great.drive)}</p><a class="gold" href="${turnLink(p.id,p.great.since)}">Emerged on turn ${fmt(p.great.since)} ↗</a></div>`:''}
  <button data-cmd="follow" data-id="${p.id}">${followLabel(p.id)}</button>
  ${networkCard(p)}
  <h3>Relationships · ${ties.length}</h3><div class="ties">${ties.map(([id,v])=>`<div class="row">${avatar(person(id),24)}${link(id)}<b class="${v<0?'down':''}">${signed(v)}</b></div>`).join('')}</div>
  <a class="more" href="#log/person/${p.id}">All model calls ${icon('arrow',16)}</a></div>`
}
async function resident(id,token){
 const data=await fetchData('person',{pid:id,before:pageBefore})
 if(token!==epoch)return
 const p=person(id)
 document.title=p.name+' · '+home()
 main.innerHTML=`<a class="crumb" href="${p.died!=null?'#people/memorial':'#people'}">${icon('back',16)} ${p.died!=null?'Memorial':'All residents'}</a><div class="split"><aside>${profile(p)}</aside><div><div id="intent"></div><pre id="personalLive" hidden></pre>${block('book','Personal history',data.rows.map(pastRow).join(''),`<small>${fmt((p.died??state.world.tick)-(p.born||0)+1)} records</small>`)}${pagination(data.more,data.rows.at(-1)?.tick)}</div></div>`
 intent(p)
}
function intent(p){
 if(!$('#intent'))return
 const key=[p.id,p.status,state.world.tick].join()
 if($('#intent').dataset.key===key)return
 $('#intent').dataset.key=key
 $('#intent').innerHTML=p.died==null&&p.status?`<a class="intent card" href="${turnLink(p.id,state.world.tick+1)}">${icon('pulse')} ${tr('Turn')} ${fmt(state.world.tick+1)} · ${p.intent?'Chose '+esc(actionText(p.intent)).toLowerCase()+' · Awaiting results':p.status==='running'?'Deciding':'Retry pending'}${icon('next',16)}</a>`:''
}
function logOptions(pid){
 return `<option value="">All residents</option>${allResidents().map(p=>`<option value="${p.id}" ${+pid===p.id?'selected':''}>${esc(p.name)} · #${p.id}${p.died!=null?' · Deceased':''}</option>`).join('')}`
}
function logFilters(){
 const [,filter,val]=route()
 return `<div class="title"><h1>${tr('Decision log')}</h1><span class="muted">${modelLabel()}</span></div>
 <div class="filters"><select id="who" aria-label="Resident" data-tick="${state.world.tick}">${logOptions(filter==='person'?val:null)}</select>
 <select id="status" aria-label="Status"><option value="">All statuses</option>${filterOptions(['running','accepted','failed','interrupted'],filter==='produce'?'accepted':null)}</select>
 <select id="action" aria-label="Settled action"><option value="">${tr('All actions')}</option>${Object.keys(actions).filter(a=>!['arrival','birth'].includes(a)).map(a=>`<option value="${a}" ${filter==='produce'&&a==='tend'?'selected':''}>${actionText(a)} (settled)</option>`).join('')}</select>
 <input type="number" id="tick" min="1" placeholder="Turn #" aria-label="Turn number" value="${['turn','produce'].includes(filter)&&Number.isInteger(+val)?+val:''}">
 <button data-cmd="reset">Reset</button></div><div id="log"></div>`
}
async function logPage(token){
 if(!$('#log')){
  main.innerHTML=logFilters()
  $('.filters').oninput=()=>{pageBefore=undefined;render()}
 }
 const who=$('#who')
 if(who.dataset.tick!==String(state.world.tick)&&who!==document.activeElement){
  who.innerHTML=logOptions(who.value)
  who.dataset.tick=state.world.tick
 }
 const data=await fetchData('log',{pid:$('#who').value,status:$('#status').value,action:$('#action').value,tick:$('#tick').value,before:pageBefore})
 if(token!==epoch)return
 $('#log').innerHTML=`<section class="card">${data.rows.map(a=>{
 const p=person(a.pid)
 return `<a href="${turnLink(a.pid,a.tick)}" class="logRow">${avatar(p)}<div><div class="row"><b>${esc(a.name||p.name)}</b><small>${tr('Turn')} ${fmt(a.tick)}</small>${a.decision?tag(a.decision.action):tag(a.status)}<time>${time(a.started)} · #${a.id}</time></div><p>${esc(a.decision?.reason||a.error||'Waiting for model response…')}</p>${a.decision?`<p class="result">${esc(a.effect||'Decision accepted · Awaiting settlement')}</p>`:''}</div>${icon('next',15)}</a>`
 }).join('')||'<p class="pad">No calls match these filters.</p>'}</section>${pagination(data.more,data.rows.at(-1)?.id)}`
}
const giftIcon='<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" aria-hidden="true"><path d="M3 8h18v4H3zM5 12v9h14v-9M12 8v13M12 8c-6 0-8-5-4-5 3 0 4 5 4 5s1-5 4-5c4 0 2 5-4 5Z"/></svg>'
const giftResource=r=>r.resource==='wood'?'timber':esc(r.resource)
const giftName=r=>r.pid==null?'Public stores':esc(person(r.pid)?.name||('Resident #'+r.pid))
const recentGifts=()=>Array.isArray(state.gifts)?state.gifts:[]
function updateGiftNotice(){
 const box=$('#giftNotice'), rows=recentGifts()
 const gift=rows.find(r=>r.source==='gods'&&r.tick===state.world.tick)||rows.find(r=>r.status==='pending')||rows.find(r=>r.tick===state.world.tick)
 const key=gift?JSON.stringify(gift)+giftName(gift):''
 if(box.dataset.key===key)return
 box.dataset.key=key
 if(!gift){box.replaceChildren();return}
 const pending=gift.status==='pending'
 box.innerHTML=`<a href="#chronicle/gifts" class="giftNotice card">${giftIcon}
 <b>${gift.source==='gods'?'Gift from the gods':pending?'Gift pending':gift.status==='unapplied'?'Gift not delivered':'Gift recorded · Turn '+fmt(gift.tick)}</b>
 <span>${giftName(gift)} · ${fmt(pending||gift.status==='unapplied'?gift.amount:gift.applied)} ${giftResource(gift)} ${pending?'requested':gift.status==='unapplied'?'not applied':'received'}</span>
 <span class="more">View gifts ${icon('arrow',16)}</span></a>`
}
function giftReceipt(r){
 const who=r.pid==null?null:person(r.pid)
 const waiting=r.status==='pending'
 const unapplied=r.status==='unapplied'
 const partial=!waiting&&!unapplied&&r.applied<r.amount
 const name=who?`<a class="gold" href="#resident/${who.id}">${giftName(r)}</a>`:giftName(r)
 const tick=r.tick==null?'':`${tr('Turn')} ${fmt(r.tick)}`
 const url=who?turnLink(who.id,r.tick):'#log/turn/'+r.tick
 const resource=giftResource(r)
 return `<article class="giftRow"${r.detail?' title="'+esc(r.detail)+'"':''}>
 <div class="giftWho">${who?avatar(who,36):`<span class="statIcon">${icon('home',19)}</span>`}
 <div><b>${name}</b>${r.source==='gods'?'<small class="gold">Gift from the gods</small>':''}<small>Gift #${fmt(r.id)}${r.pid==null?'':' · ID '+fmt(r.pid)}</small></div></div>
 <div><b>${fmt(r.amount)} ${resource}</b><small>${r.requested_tick!=null?'Requested at turn '+fmt(r.requested_tick):''}</small></div>
 <div>${unapplied?'<small>Recipient died before delivery</small>':waiting?'<span class="tag trade">Pending</span>':`<b class="giftGain">+${fmt(r.applied)} ${resource}</b><small>${fmt(r.before)} → ${fmt(r.after)}${partial?' · '+fmt(r.amount-r.applied)+' over capacity':''}</small>`}</div>
 <div>${waiting?'<small>After settlement</small>':`${unapplied?'<span class="tag failed">Not delivered</span>':`<span class="tag ${partial?'trade':'settled'}">${partial?(r.applied?'Partial':'At capacity'):'Delivered'}</span>`}
 <a href="${url}">${tick} ↗</a>`}</div></article>`
}
function giftPanel(rows,all=false){
 if(!rows?.length)return ''
 return `<section class="card gifts"><div class="heading"><h2>${giftIcon}Gifts</h2>
 ${all?'':`<a class="more" href="#chronicle/gifts">All receipts ${icon('arrow',16)}</a>`}</div>
 <div class="giftNote">Gifts arrive after residents act, eat and settle the turn. Residents see the updated balances on their next turn.${all&&state.world.life?.aid?`<p>${esc(state.world.life.aid)}</p>`:''}</div>
 ${rows.map(giftReceipt).join('')}</section>`
}
async function giftHistory(token){
 const key=JSON.stringify(recentGifts())
 const data=await fetchData('gifts',{before:pageBefore})
 if(token!==epoch)return
 const rows=data.rows||[]
 main.innerHTML=`<div class="chronicle" id="giftHistory"><a class="crumb" href="#chronicle">${icon('back',16)} ${tr('Chronicle')}</a>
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
 main.innerHTML=`<div class="title"><h1>${tr('Chronicle')}</h1><small>Four turns per day · Seven days per season</small></div><div class="chronicle">${pageBefore?'':'<div id="giftPreview"></div>'}${data.rows.map(({world:w,events,created},i)=>{
  const prev=data.rows[i+1]?.world
  return `<section class="card pad"><div class="row"><h2>${w.tick?'Turn '+fmt(w.tick):'Founding'}</h2><small>${stamp(created)}</small>${w.tick?`<a class="more" href="#log/turn/${w.tick}">Decisions ${icon('arrow',16)}</a>`:''}</div><p class="gold">World after settlement · ${when(w)} · ${eraName(w)}</p>
   ${lifeEvents(w)}${jobReport(w)}${events.map(e=>`<p>${esc(e)}</p>`).join('')}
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
 <h3>Recalled memories</h3>${a.request.memories.map(m=>`<p><a class="gold" href="${turnLink(a.pid,m.tick)}">${tr('Turn')} ${m.tick} ↗</a> · ${esc(m.memory)}</p>`).join('')}
 <h3>${tr('Available actions')}</h3><div class="options">${Object.entries(a.request.options).map(([k,v])=>`<p class="${a.decision?.action===k?'gold':''}"><b>${esc(actionText(k))}</b> · ${esc(v)}</p>`).join('')}</div>
 ${raw('System prompt',(a.request.messages||body.messages)[0].content)}${raw('Resident prompt',(a.request.messages||body.messages)[1].content)}${raw('Complete request and sampling settings',body)}${raw('Model response',response?.chunks?{...response,chunks:undefined}:response)}
 ${response?.chunks?raw('Streamed chunks · elapsed milliseconds and raw data',response.chunks):''}
 </section>`
}
function produceChoice(decision,ledger,w){
 if(decision?.action!=='tend'||(decision.fallback===undefined&&ledger?.fallback===undefined))return ''
 const choice=ledger?.fallback??decision.fallback
 const target=ledger?.fallback_target
 const reason=ledger?.blocked
 const status=!ledger?'Awaiting settlement':reason?'Rejected · '+(blockedReason[reason]||reason):'Job filled'
 const use=ledger&&choice?(ledger.fallback_used?'Used at the same rank':reason?'Not used':'Not needed'):''
 return `<div class="produceChoice">
  <div><small>Produce application</small><b class="${reason?'down':''}">${esc(status)}</b></div>
  <div><small>Voluntary fallback</small><span>${choice?tag(choice):'None chosen'}
   ${target!=null?' · '+label(target,w):''}${use?`<b class="${ledger.fallback_used?'used':''}">${use}</b>`:''}</span></div>
 </div>`
}
function lotteries(a,total){
 const draw=(name,rank,seed)=>`<div><span>${name}</span><strong>${fmt(rank)} of ${fmt(total)}</strong><small>Seed ${esc(seed)}</small></div>`
 return `<div class="lotteries">${draw('Action lottery',a.rank,a.seed)}${draw('Meal lottery',a.meal_rank,a.meal_seed)}</div>
 <p class="muted">The first draw orders actions. After everyone acts, an independent draw sets the order for meals.</p>`
}
function impact(a,tick){
 if(!a)return ''
 const total=a.total??livingAt(tick-1), separate=a.meal_rank!=null
 return `${separate?lotteries(a,total):''}
 <h3>Direct effects${separate?'':' · Action '+fmt(a.rank)+' of '+fmt(total)}</h3>
 <p class="muted">Changes at the moment of resolution, before meals and nightfall.${separate?'':' The turn’s draw used seed '+esc(a.seed)+'.'}</p>
 <div class="impact">${Object.entries(a.changes).map(([name,[from,to]])=>`<div><b>${esc(name)}</b><span>${esc(from)}</span>${icon('arrow',16)}<span>${esc(to)}</span></div>`).join('')||'<p>No direct state changes.</p>'}</div>`
}

async function turnPage(id,t,token){
 const {before,after,attempts,start,end,ledger,recalled=[],gifts}=await fetchData('turn',{pid:id,tick:t})
 if(token!==epoch)return
 const p=person(id),d=attempts.find(a=>a.status==='accepted')?.decision
 const birth=after?.action==='birth'
 const final=after?.person.died===t
 const newborns=after?.person.children?.filter(child=>person(child).born===t)||[]
 document.title=p.name+' · Turn '+t+' · '+home()
 main.innerHTML=`<div class="trace"><a class="crumb" href="#resident/${id}">${icon('back',16)} ${esc(p.name)}’s history</a>
 <div class="row traceHead">${avatar(p,58)}<div><h1>${esc(before?.person.name||after?.person.name||p.name)} · ${t?'Turn '+fmt(t):'Founding'}</h1><small>${when((birth?end:start||end).world)}</small></div></div>
 <pre id="personalLive" hidden></pre><div class="card pad">${d?`<div class="row"><h2>Decision</h2>${tag(d.action)}</div><p class="gold">${esc(attempts.find(a=>a.status==='accepted').request.options[d.action])}</p><p>“${esc(d.reason)}”</p>${d.speech?`<p><b>${['rename','propose'].includes(d.action)?'Chosen name':'Proposed speech'}</b> · ${esc(d.speech)}</p>`:''}`:''}
 ${d?.price&&['ask','bid','hire'].includes(d.action)?'<p>Price · '+esc(d.price)+' coins</p>':''}
 ${produceChoice(d,ledger,start?.world)}
 ${birth?`<h2>Birth</h2><p>First record for ${link(id)}${after.person.parent!=null?` · Parent ${link(after.person.parent)} · <a class="gold" href="${turnLink(after.person.parent,t)}">Parent’s decision ↗</a>`:''}</p><p>A birth has no model call.</p>`:`<h3>${t?'Outcome':'Arrival'}</h3>`}<p class="result">${esc(after?.effect||'Pending. The world advances when every resident has chosen an action.')}</p>
 ${after?`
 ${final?`<p class="epitaph">${tag('Death')} Final turn · Age ${after.person.age} · ${esc(after.person.cause)} · <a class="gold" href="#people/memorial">Memorial ↗</a></p>`:''}
 ${newborns.map(child=>`<p>${tag('birth')} ${link(child)} · <a class="gold" href="${turnLink(child,t)}">Birth record ↗</a></p>`).join('')}
 ${impact(ledger,t)}
 ${ledger?.naming?`<a class="more" href="${registryLink(ledger.naming.key)}">${tr('Name history')} ↗</a>${raw('Naming decision',ledger.naming)}`:''}
 ${before?`<h3>Net changes over the full turn</h3>${deltas(before.person,after.person)}`:after.person.condition?`<div class="changes"><div>${esc(after.person.condition)}</div><div>Health ${after.person.health}</div><div>Nutrition ${after.person.nutrition}</div><div>Generation ${after.person.generation}</div></div>`:''}
 ${after.links?.length?'<h3>Interactions</h3>':''}${(after.links||[]).map(l=>{
  const other=l.actor===id?l.target:l.actor
  return `<p>${esc(l.detail)} <a class="gold" href="${turnLink(other,t)}">View ${esc(person(other).name)}’s turn ↗</a></p>`}).join('')}
 <h3>Memory stored</h3><p>${esc(after.memory)}</p>
 ${recalled.length?`<h3>Recalled in the next 48 turns</h3><div class="row">${recalled.map(n=>`<a class="gold" href="${turnLink(id,n)}">${tr('Turn')} ${fmt(n)} ↗</a>`).join('')}</div>`:''}`:''}
 ${ledger?.meal_rank!=null?raw('Settlement ledger',ledger):''}
 ${before?raw('Personal stateframe before',before.person):''}${after?raw('Personal stateframe after',after.person):''}</div>
 ${giftPanel(gifts)}
 ${attempts.map(attemptDetails).join('')}
 <section class="card pad"><h2>Shared consequences</h2><p class="muted">Residents see the same starting world. The action lottery settles competing claims before meals and nightly rules. Promises in speech do not transfer goods. Look at the chosen action and its outcome.</p>
 ${end?lifeEvents(end.world)+jobReport(end.world):''}
 ${end?end.events.map(e=>`<p>${esc(e)}</p>`).join(''):''}
 ${start?raw('World before',start.world):''}${end?raw('World after',end.world):''}
 ${t?`<a class="more" href="#log/turn/${t}">All calls for turn ${t} ${icon('arrow',15)}</a>`:''}</section>
 <div class="paging">${t>(p.born||0)?`<a href="${turnLink(id,t-1)}">← Previous turn</a>`:''}${t<(p.died??state.world.tick)?`<a href="${turnLink(id,t+1)}">Next turn →</a>`:''}</div></div>`
}
const follows=new Set()
const followKey='emergent-worlds.follows.v1'
try{
 const saved=JSON.parse(localStorage.getItem(followKey)||'[]')
 if(Array.isArray(saved))for(const id of saved)if(Number.isInteger(id))follows.add(id)
}catch{}
function followLabel(id){return follows.has(id)?'★ Following':'☆ Follow'}
function followPerson(id,button){
 if(follows.has(id))follows.delete(id);else follows.add(id)
 button.textContent=followLabel(id)
 try{localStorage.setItem(followKey,JSON.stringify([...follows]))}catch{button.title='Session only'}
}
function networkCard(p){
 const ties=Object.entries(p.relationships||{}).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1])).slice(0,10)
 if(!ties.length)return ''
 const nodes=ties.map(([id,v],i)=>{
  const angle=i*2*Math.PI/ties.length,x=170+119*Math.cos(angle),y=132+104*Math.sin(angle)
  const color=v<0?'#f4a492':'#68dfbd'
  return '<a href="#resident/'+Number(id)+'"><title>'+esc(person(id).name)+' '+signed(v)+'</title><line x1="170" y1="132" x2="'+x+'" y2="'+y+'" stroke="'+color+'" stroke-width="'+(1+Math.abs(v)/30)+'"/><circle cx="'+x+'" cy="'+y+'" r="7" fill="'+color+'"/><text x="'+x+'" y="'+(y+19)+'">'+esc(person(id).name.split(' ')[0].slice(0,12))+'</text></a>'
 })
 return '<svg class="tiesGraph" viewBox="0 0 340 265" aria-label="Strongest bonds. Mint positive, coral negative.">'+nodes.join('')+'<circle cx="170" cy="132" r="12" fill="#efca88"/></svg>'
}
function trend(rows,key,title){
 const data=rows.filter(r=>r[key]!=null)
 if(!data.length)return ''
 const high=Math.max(1,...data.map(r=>r[key]))
 const line=data.map((r,i)=>(i*260/Math.max(1,data.length-1))+','+(54-50*r[key]/high)).join(' ')
 return '<div><small>'+esc(title)+' · peak '+fmt(Math.max(...data.map(r=>r[key])))+'</small><b>'+fmt(data.at(-1)[key])+'</b><svg viewBox="-2 0 264 60"><polyline fill="none" stroke="#62dcbb" stroke-width="2" points="'+line+'"/></svg></div>'
}
let playbackTimer
async function historyPage(token,id){
 const max=state.world.tick
 let tick=/^\d+$/.test(id||'')?Math.min(+id,max):max,serial=0,playing=false,key='Alderfall'
 main.innerHTML='<div class="title"><h1>World archive</h1><a class="gold" href="#world">Return to live</a></div>'+
  '<div class="card pad timeline"><button id="play">Play</button><input id="seek" type="range" min="0" max="'+max+'" value="'+tick+'" aria-label="Recorded turn"><a class="gold" id="permalink"></a><select id="histTown" aria-label="Historical town"></select></div>'+
  '<div class="dashboard"><div class="land">'+mapMarkup()+'</div><section class="card pad" id="news"></section></div><div id="trends"></div><div class="civicGrid" id="followed"></div>'
 const slider=$('#seek'),play=$('#play'),town=$('#histTown')
 function pause(){clearTimeout(playbackTimer);playing=false;play.textContent='Play'}
 async function show(){
  const n=++serial
  clearTimeout(playbackTimer)
  try{
   const snap=await fetchData('snapshot',{tick})
   if(n!==serial||token!==epoch)return
   const w=snap.world, towns=w.lands?['region',...Object.keys(w.lands).filter(k=>w.lands[k].founded!=null)]:['Alderfall']
   if(!towns.includes(key))key='Alderfall'
   town.innerHTML=towns.map(k=>'<option value="'+esc(k)+'">'+label(k,w)+'</option>').join('')
   town.value=key
   const people=snap.people.filter(p=>(p.town||'Alderfall')===key)
   mapView??=new MapView($('#map'),{onZoom:()=>{}})
   mapView.update({key,world:w,people,deceased:state.deceased.filter(p=>p.died<=tick),pins:key==='region'?regionPins(w,snap.people):townPins(key,w,people)})
   $('#permalink').href='#history/'+tick
   $('#permalink').textContent='Turn '+fmt(tick)+' ↗'
   $('#news').innerHTML='<h2>Settlement bulletin</h2><p>'+esc(when(w))+' · '+snap.people.length+' residents</p>'+snap.events.map(s=>'<p>'+esc(s)+'</p>').join('')+'<a class="gold" href="#log/turn/'+tick+'">Decision records ↗</a>'+(w.community?' · <a class="gold" href="#society/'+tick+'">Society at T'+tick+' ↗</a>':'')
   $('#followed').innerHTML=civicPanel('Following · this browser',snap.people.filter(p=>follows.has(p.id)).map(p=>'<a class="gold" href="'+turnLink(p.id,tick)+'">'+esc(p.name)+'</a> · '+esc(p.effect)))
   if(playing&&tick<max){
    playbackTimer=setTimeout(()=>{if(token===epoch&&playing){slider.value=++tick;show()}},850)
    return
   }
   pause()
   const {rows}=await fetchData('trends',{tick})
   if(n!==serial||token!==epoch||!rows.length)return
   const actions={}
   for(const r of rows)for(const [a,count] of Object.entries(r.actions))actions[a]=(actions[a]||0)+count
   $('#trends').innerHTML='<h2>Turns '+fmt(rows[0].tick)+'–'+fmt(tick)+'</h2><div class="trendGrid">'+Object.entries({population:'Population',food:'Food',waste:'Overflow',missed:'Missed meals',power:'Power remaining',shortage:'Shortfall',generated:'Generated',treasury:'Treasury',pollution:'Pollution',failures:'Failed attempts'}).map(([k,t])=>trend(rows,k,t)).join('')+'</div><p>'+Object.entries(actions).sort((a,b)=>b[1]-a[1]).map(([a,v])=>esc(actionText(a))+' '+v).join(' · ')+'</p>'
  }catch(e){if(token===epoch&&n===serial){pause();$('#news').textContent='This archive frame is unavailable.';console.error(e)}}
 }
 slider.onchange=()=>{pause();tick=+slider.value;show()}
 town.onchange=()=>{pause();key=town.value;show()}
 play.onclick=()=>{if(playing)pause();else{if(tick>=max){tick=0;slider.value=0}playing=true;play.textContent='Pause'}show()}
 await show()
}

function civicPanel(title, rows){
 return '<section class="card pad"><h2>'+esc(title)+'</h2>'+(rows.length?rows.map(row=>'<p>'+row+'</p>').join(''):'<p class="muted">No entries yet.</p>')+'</section>'
}
async function societyPage(token,id){
 const historical=/^\d+$/.test(id||'')
 const frame=historical?await fetchData('snapshot',{tick:id}):state
 if(token!==epoch)return
 const w=frame.world,c=w.community
 const names=new Map(frame.people.map(p=>[p.id,p.name]))
 const link=i=>'<a class="gold" href="'+(historical&&names.has(+i)?turnLink(i,w.tick):'#resident/'+Number(i))+'">'+esc(names.get(+i)||'Resident #'+Number(i))+'</a>'
 if(!c){main.innerHTML='<p class="pad">Society was inactive on this turn.</p>';return}
 const pact=a=>link(a.pid)+' · '+esc(a.task)+' · '+esc(a.status)+' · '+a.pay+' coin · due T'+a.due
 const groups=Object.values(c.groups).map(g=>'<b>'+esc(g.name)+'</b> · '+esc(g.task)+' · '+g.coins+' coins<br>'+g.members.map(link).join(', '))
 const contracts=Object.entries(c.agreements).map(([pid,a])=>pact({...a,pid}))
 const posts=c.board.slice().reverse().map(n=>link(n.author)+' · '+label(n.town,w)+' · T'+n.tick+'<br>'+esc(n.text)+sourceCard(n.source))
 const scores=frame.people.filter(p=>p.reputation).map(p=>link(p.id)+' · '+Object.entries(p.reputation).map(([k,v])=>esc(k)+' '+signed(v)).join(' · '))
 main.innerHTML='<div class="title"><h1>'+tr('Society')+'</h1><a class="gold" href="#history/'+w.tick+'">Turn '+fmt(w.tick)+' ↗</a></div>'+
  '<p class="guide">Register opened T'+c.since+' · '+Object.keys(c.towns).length+' towns · '+c.outages.reduce((n,v)=>n+v,0)+' blackouts in '+c.outages.length+' shifts · '+(historical?'<a class="gold" href="#society">Return to live ↗</a>':'<a class="gold" href="#world/region">Freight map ↗</a>')+'</p>'+
  (w.agency?'<p class="guide">Resident-led activities · since T'+w.agency.since+' · A menu change uses no shift. Private reflections are withheld.</p>':'')+
  (w.agency?.version>=2?directoryLinks(historical?w.tick:null):'')+
  '<div class="civicGrid">'+civicPanel('Noticeboard · resident claims',posts)+civicPanel('Cooperatives',groups)+
  civicPanel('Open agreements',contracts)+civicPanel('Recent outcomes',c.recent.slice().reverse().map(pact))+
  civicPanel('Reputation',scores)+civicExtras(c,w,frame.people,link)+'</div>'
}
function civicExtras(c,w,people,link){
 const label=k=>esc(publicName(k,w))
 const f=w.foreign
 const foreign=f?civicPanel('International relations · '+esc(f.name),['Contacts: '+esc(f.contacts.join(', ')),'Allies: '+esc(f.allies.join(', ')),'Embargoes: '+esc(f.blocked.join(', ')),...Object.entries(f.market||{}).map(([name,o])=>'T'+o.at+' · proposed barter with '+esc(name)+' · send 4 '+esc(o.send)),...f.reports.map(esc)]):''
 const listings=Object.values(c.orders).map(o=>link(o.owner)+' · '+label(o.town)+' · '+esc(o.kind)+' · '+o.price+' coins · until T'+o.expires)
 const shops=Object.entries(c.shops).map(([id,s])=>esc(s.name)+' · '+label(s.town)+' · '+link(id)+' · '+s.shifts+' shifts · '+s.wage+' coin payroll')
 const debts=Object.entries(c.loans).map(([id,l])=>link(id)+' owes '+l.due_amount+' to '+(l.owner?link(l.owner):'treasury')+' by T'+l.due)
 const freight=s=>'<a class="gold" href="'+turnLink(s.carrier,s.start)+'">Dispatch ↗</a> · '+link(s.carrier)+' · '+label(s.origin)+' → '+label(s.dest)+' · '+s.amount+' '+esc(s.item)+' · '+esc(s.mode)+' · T'+s.start+'–'+(s.delivered||s.arrival)
 const towns=Object.entries(c.towns).map(([name,t])=>'<b>'+label(name)+'</b> · '+people.filter(p=>p.town===name).length+' residents · level '+w.lands[name].level+' · founded T'+w.lands[name].founded+'<br>'+t.forest+'% forest · '+t.battery+' backup<br>'+Object.entries(t.stock).map(([r,v])=>esc(r)+' '+v).join(' · ')+'<br>'+Object.entries(t.buildings).map(([b,x])=>facility(w,name,b)+' '+x.condition+'% · '+link(x.builder)).join('<br>'))
 const laws=Object.entries(c.councils).map(([name,g])=>'<b>'+label(name)+'</b> · '+g.funds+' coins · '+(g.steward?link(g.steward):'vacant')+' · election T'+g.next+'<br>Candidates · '+(g.candidates.map(link).join(', ')||'none')+' · '+Object.keys(g.ballots).length+' ballots'+'<br>'+['autonomy','grid_pay','conservation','open_trade','court'].filter(k=>g[k]).join(', ')+(g.motion?'<br>Motion: '+esc(g.motion.policy)+' → '+g.motion.value+' until T'+g.motion.end:''))
 const hearing=(id,r)=>{
  const votes=Object.values(r.votes||{})
  const tally=r.votes?'<br>Uphold '+votes.filter(v=>v==='uphold').length+' · dismiss '+votes.filter(v=>v==='dismiss').length+' · ruling T'+(r.filed+7):''
  return '<a class="gold" href="'+turnLink(r.actor,r.tick)+'">Case '+esc(id)+' · T'+r.tick+' ↗</a> · '+label(r.town)+'<br>'+link(r.actor)+' took '+esc(r.loss||'2 food')+' from '+link(r.victim)+'<br>'+esc(r.outcome||r.stage)+(r.closed?' · T'+r.closed:'')+(r.claim?'<br>Claim · '+esc(r.claim):'')+(r.defense?'<br>Reply · '+esc(r.defense):'')+tally
 }
 const claims=Object.entries(c.cases).map(([id,r])=>hearing(id,r))
 const legal=c.justice?civicPanel('Peer courts',Object.entries(c.councils).map(([name,g])=>label(name)+' · '+(g.court?'open':'not established')))+civicPanel('Closed cases',c.justice.closed.slice().reverse().map(r=>hearing(r.id,r))):''
 const deals=Object.values(c.treaties).map(d=>label(d.origin)+' ↔ '+label(d.partner)+(d.active?' · active':' · proposed'))
 const library=Object.values(c.library).map(b=>'<b>'+esc(b.kind)+'</b> by '+link(b.author)+' · T'+b.tick+' · '+b.readers+' readers<br>'+esc(b.text))
 const customs=Object.values(c.customs).map(b=>esc(b.name)+' · '+link(b.founder)+' · '+b.followers.length+' participants')
 const resolutions=c.resolutions.map(r=>esc(r.group)+' · '+esc(r.key)+' → '+esc(r.value)+' · '+(r.passed?'passed':'rejected'))
 const elections=(c.elections||[]).slice().reverse().map(e=>'T'+e.tick+' · '+label(e.town)+' · '+(e.winner?link(e.winner):'No winner')+' · '+Object.keys(e.ballots).length+' ballots')
 const votes=c.votes.slice().reverse().map(v=>'T'+v.end+' · '+label(v.town)+' · '+esc(v.policy)+' → '+v.value+' · '+(v.passed?'passed':'rejected'))
 const nature=c.wildlife?civicPanel('Wildlife',Object.entries(c.wildlife).map(([town,a])=>'<b>'+label(town)+'</b> · '+a.hare+' hares · '+a.dog+' dogs · '+a.horse+' horses · '+(a.goat||0)+' goats'))+
  civicPanel('Gardens, pets & work animals',people.filter(p=>household(p)).map(p=>link(p.id)+'<br>'+household(p))):''
 return foreign+nature+civicPanel('Elections',elections)+civicPanel('Legislation',votes)+civicPanel('Member resolutions',resolutions)+civicPanel('Resident publications',library)+civicPanel('Traditions',customs)+civicPanel('Councils',laws)+legal+civicPanel('Open claims',claims)+civicPanel('Trade treaties',deals)+civicPanel('Town reserves & infrastructure',towns)+civicPanel('In transit',c.freight.map(freight))+civicPanel('Delivered',c.deliveries.slice().reverse().map(freight))+civicPanel('Orders · two rations or a loan',listings)+civicPanel('Businesses',shops)+civicPanel('Loans',debts)+
  civicPanel('Trades · price per pair',c.sales.slice().reverse().map(s=>'T'+s.tick+' · '+label(s.town)+' · '+link(s.maker)+' ↔ '+link(s.taker)+' · '+s.price+' coins'))
}

const sections={press:'Newspapers',arts:'Arts & music',education:'Education',legacy:'History & museums',communications:'Digital & postal',clubs:'Clubs',faith:'Belief communities',politics:'Politics',finance:'Finance',events:'Events',homes:'Homes & possessions',care:'Care & habitat',law:'Justice',travel:'Transport',abroad:'Foreign relations'}
const routeTo=(key,t,id='')=>'#directory/'+key+'/'+(t||'live')+(id?'/'+encodeURIComponent(id):'')
function directoryLinks(t,selected=''){
 return '<div class="topics">'+Object.entries(sections).map(([k,name])=>'<a class="'+(selected===k?'gold':'')+'" href="'+routeTo(k,t)+'">'+name+'</a>').join('')+'</div>'
}
function personalLinks(p){
 const list=[]
 for(const [k,r] of Object.entries(state.world.names?.dedications||{})){
  if(r.honoree===p.id)list.push('Remembered by <a class="gold" href="'+registryLink(k)+'">'+esc(r.name)+'</a> · T'+r.tick)
 }
 if(p.passport)list.push('Origin · '+esc(p.passport)+' · Citizenship · '+esc(p.citizenship))
 if(p.unsheltered)list.push('Unsheltered since T'+p.unsheltered)
 if(p.vacation)list.push('Holiday through T'+p.vacation)
 if(p.partner)list.push(esc(p.union_status)+' · '+link(p.partner))
 if(p.adoptive_parent)list.push('Adoptive parent · '+link(p.adoptive_parent))
 for(const [key,name] of [['friends','Friends'],['best','Best friends'],['adopted_children','Adopted children']]){
  if(p[key]?.length)list.push(name+' · '+p[key].map(link).join(', '))
 }
 for(const [d,id] of Object.entries(p.affiliations||{})){
  const g=state.world.agency?.unions?.groups?.[id]
  if(g)list.push('<a class="gold" href="'+routeTo(d,null,id)+'">'+esc(g.name)+'</a>')
 }
 if(p.house)list.push('<a class="gold" href="'+routeTo('homes',null,p.house)+'">Home · '+esc(p.house)+'</a>')
 if(p.practice)list.push('Practice · '+esc(p.practice))
 if(p.techniques)list.push('Techniques · '+esc(p.techniques.join(', ')))
 return list.length?'<h3>Community ties</h3><p>'+list.join('<br>')+'</p>':''
}
async function directoryPage(token,key,t){
 const at=/^\d+$/.test(t)?+t:null
 const filter=decodeURIComponent(route()[3]||'')
 const frame=at===null?state:await fetchData('snapshot',{tick:at})
 if(epoch!==token)return
 const w=frame.world, a=w.agency||{}, u=a.unions||{}, h=a.households||{}, j=a.hearings||{}, r=a.transit||{}
 const who=id=>!id?'Unowned':at===null?link(id):'<a class="gold" href="'+turnLink(id,at)+'">#'+Number(id)+'</a>'
 const rows=[], group=(title,data)=>rows.push(civicPanel(title,data))
 const entry=(id,title)=>'<a class="gold" href="'+routeTo(key,at,id)+'">'+esc(title)+' ↗</a>'
 const match=id=>!filter||filter==='all'||String(id)===filter
 const title=sections[key]||'Directory'
 const domain=key==='press'?'news':key
 if(['arts','education','legacy','communications','news'].includes(domain)){
  const catalog=Object.values(a.works?.catalog||{}).filter(b=>b.domain===domain&&match(b.id))
  const card=b=>entry(b.id,b.title)+' · '+esc(b.kind)+'<br>'+who(b.author)+' · T'+b.tick+' · '+label(b.town,w)+'<br>'+esc(b.text)+(b.subject_pid?'<br>About · '+who(b.subject_pid):'')+(b.sources||[]).map(sourceCard).join('')+'<br>Owner · '+who(b.owner)+(b.fee?' · Fee '+b.fee:'')+(b.price?' · Price '+b.price:'')+(b.ref?'<br>Source · '+entry(b.ref,b.ref):'')+(b.outlet?'<br>Via '+entry(b.outlet,b.outlet):'')+(b.review?'<br>Review · '+esc(b.review.text):'')
  if(key==='legacy')group('Infrastructure dedications',Object.entries(w.names?.dedications||{}).map(([k,b])=>'<a class="gold" href="'+registryLink(k)+'">'+esc(b.name)+'</a> · T'+b.tick+'<br>In memory of '+who(b.honoree)+' · proposed by '+who(b.proposer)+'<br>'+esc(b.reason)+sourceCard(b.source)))
  if(key==='legacy'&&a.version>=4&&(!filter||filter==='all')){
   const data=await fetchData('snapshot',{tick:w.tick,records:1,before:route()[4]})
   if(epoch!==token)return
   group('Public archive',data.rows.map(sourceCard))
   if(data.more)rows.push('<a class="more" href="'+routeTo(key,at)+'/all/'+data.rows.at(-1).id+'">Earlier public records</a>')
  }
  group('Venues & publishers',catalog.filter(b=>b.venue).map(card))
  group(key==='press'?'Resident-authored articles':'Published works',catalog.filter(b=>!b.venue).map(card))
  if(filter&&filter!=='all'){
   const data=await fetchData('snapshot',{tick:w.tick,work:filter,before:route()[4]})
   if(epoch!==token)return
   group('Publication history',data.rows.map(e=>'<a class="gold" href="'+turnLink(e.author,e.tick)+'">T'+e.tick+' · '+esc(e.kind)+'</a> · '+who(e.author)+'<br>'+esc(e.text)+(e.sources||[]).map(sourceCard).join('')))
   if(data.more)rows.push('<a class="more" href="'+routeTo(key,at,filter)+'/'+data.rows.at(-1).sequence+'">Older records</a>')
  }
 }else if(['clubs','faith','politics','finance'].includes(key)){
  group('Institutions',Object.entries(u.groups||{}).filter(([id,g])=>g.domain===key&&match(id)).map(([id,g])=>entry(id,g.name)+' · '+esc(g.kind)+' · '+label(g.town,w)+'<br>Founded T'+g.since+' by '+who(g.founder)+'<br>'+esc(g.purpose)+'<br>'+esc(g.rules)+'<br>Leader · '+who(g.leader)+'<br>'+g.coins+' coins · '+g.food+' rations<br>'+g.members.map(who).join(', ')))
  group('Activity',(u.recent||[]).slice().reverse().filter(e=>filter?e.group===filter:u.groups?.[e.group]?.domain===key).map(e=>'T'+e.tick+' · '+who(e.actor)+'<br>'+esc(e.detail)))
  if(key==='finance'){
   group('Credit & payroll',Object.entries(u.groups||{}).filter(([id,g])=>g.domain==='finance'&&match(id)).map(([id,g])=>entry(id,g.name)+' · '+Object.keys(g.debts||{}).length+' debts · '+Object.keys(g.shares||{}).length+' shareholders · '+Object.keys(g.quotes||{}).length+' note offers'+(g.wage?'<br>Wage offer · '+g.wage:'')+(g.floor?'<br>Wage agreement in effect':'')))
  }
  if(key==='politics'){
   group('Referendums',Object.entries(u.polls||{}).map(([name,b])=>label(name,w)+' · '+esc(b.policy)+' · T'+b.end+'<br>'+esc(b.statement)))
   group('Town decisions',Object.entries(u.laws||{}).map(([name,b])=>label(name,w)+' · '+Object.entries(b.adopted||{}).map(([k,tick])=>esc(k)+' '+esc(b[k])+' T'+tick).join(' · ')))
  }
 }else if(key==='events'){
  group('Team competitions',[...Object.values(h.meets||{}),...(h.results||[])].map(m=>esc(m.name)+' · '+label(m.town,w)+' · T'+m.end+'<br>Red '+m.red+' · Blue '+m.blue+' · '+esc(m.outcome||'In progress')))
  group('Gatherings',Object.values(u.meetings||{}).map(m=>esc(m.name)+' · T'+m.start+'–'+m.end+'<br>'+label(m.town,w)+' · '+who(m.host)+'<br>'+m.attendees.length+' participants · '+m.spectators.length+' spectators'))
  group('Recorded events',(u.recent||[]).filter(e=>e.meeting).map(e=>'T'+e.tick+' · '+esc(e.detail)))
 }else if(key==='homes'){
  group('Housing requests',Object.entries(h.requests||{}).map(([pid,town])=>who(pid)+' · '+label(town,w)))
  group('Family reunions',Object.values(h.circles||{}).map(c=>who(c.host)+' · '+label(c.town,w)+' · T'+c.end+'<br>'+c.attendance.map(who).join(', ')))
  group('Homes',Object.entries(h.homes||{}).filter(([id])=>match(id)).map(([id,b])=>entry(id,b.plot)+' · '+label(b.town,w)+'<br>Title · '+who(b.owner)+' · '+b.condition+'%<br>'+b.occupants.map(who).join(', ')+'<br>'+esc(b.features?.join(', '))))
  group('Collections',Object.values(h.items||{}).map(b=>esc(b.name)+' · '+who(b.owner)+'<br>Created by '+who(b.creator)+' · T'+b.created))
  group('Shared history',(h.stories||[]).slice().reverse().map(e=>'T'+e.tick+' · '+esc(e.detail)))
 }else if(key==='care'){
  group('Practitioners',frame.people.filter(p=>p.practice).map(p=>who(p.id)+' · '+esc(p.practice)+' · '+label(p.town,w)))
  group('Public facilities',Object.entries(a.services||{}).flatMap(([name,x])=>Object.entries(x.built||{}).map(([k,b])=>label(name,w)+' · '+facility(w,name,k)+' · '+who(b.builder)+' · T'+b.tick)))
  group('Environment',Object.entries(a.services||{}).map(([name,x])=>label(name,w)+' · water '+(x.water||0)+' · waste '+(x.waste||0)+' · fire '+(x.fire||0)))
  group('Animals',frame.people.filter(p=>p.animal&&match(p.animal.id)).map(p=>entry(p.animal.id,p.animal.name||p.animal.species)+' · '+who(p.id)+'<br>'+household(p)))
 }else if(key==='law'){
  group('Conduct codes',Object.entries(j.codes||{}).map(([name,c])=>label(name,w)+' · T'+c.adopted+'<br>'+esc(c.text)))
  group('Allegations & rulings',[...Object.values(j.cases||{}),...(j.closed||[])].map(c=>label(c.town,w)+' · '+esc(c.charge)+' · '+esc(c.outcome||c.stage)+'<br>'+who(c.reporter)+' → '+who(c.actor)+'<br>'+esc(c.claim)+'<br>'+esc(c.defense)))
 }else if(key==='travel'){
  const leg=b=>who(b.pid)+' · '+esc(b.mode)+' · '+esc(b.status)+'<br>'+label(b.origin,w)+' → '+label(b.dest,w)+' · T'+b.arrival+' · '+b.fare+' coins'
  group('Journeys',Object.values(r.passengers||{}).map(leg))
  group('Arrivals',(r.recent||[]).slice().reverse().map(leg))
  group('Passenger lines',Object.values(r.lines||{}).map(b=>label(b.origin,w)+' ↔ '+label(b.dest,w)+' · '+who(b.owner)+' · '+b.condition+'%'))
  group('Ports',Object.entries(r.ports||{}).map(([town,b])=>label(town,w)+' · '+facility(w,town,'Port')+' · '+who(b.owner)+' · '+b.condition+'%'))
 }else if(key==='abroad'){
  group('Citizenship',frame.people.filter(p=>p.passport).map(p=>who(p.id)+' · '+esc(p.passport)+' · '+esc(p.citizenship)))
  group('Foreign missions',Object.entries(w.foreign?.relations||{}).map(([country,b])=>esc(country)+' · '+esc(b.status||'independent')+' · '+esc(b.language)+(b.dispute?'<br>Dispute pending':'')))
 }
 const live=routeTo(key,null,filter)
 main.innerHTML='<div class="title"><h1>'+esc(title)+'</h1><a class="gold" href="#society'+(at===null?'':'/'+at)+'">Society ↗</a></div>'+
  '<div class="topics"><a href="'+routeTo(key,w.tick,filter)+'">T'+w.tick+' · permalink</a>'+(w.tick?'<a href="'+routeTo(key,w.tick-1,filter)+'">← Previous</a>':'')+(at!==null?'<a href="'+live+'">Live ↗</a>':'')+
  (filter?'<a href="'+routeTo(key,at)+'">Show all</a>':'')+'</div>'+directoryLinks(at,key)+
  (a.version>=2?'<div class="civicGrid">'+rows.join('')+'</div>':'<p class="pad">The register was not active on this turn.</p>')
}

async function render(){
 if(!state)return
 const token=++epoch, [view,id,t]=route()
 try{
  if(view==='history')await historyPage(token,id)
  else if(view==='directory')await directoryPage(token,id,t)
  else if(view==='society')await societyPage(token,id)
  else if(view==='people')directory()
  else if(view==='live')livePage()
  else if(view==='lands')landsPage()
  else if(view==='names')await registry(token)
  else if(view==='progress')science()
  else if(view==='invention')await invention(id,token)
  else if(view==='resident'&&roster.has(+id))await resident(+id,token)
  else if(view==='log')await logPage(token)
  else if(view==='chronicle')await chronicle(token)
  else if(view==='turn'&&roster.has(+id))await turnPage(+id,+t,token)
  else dashboard()
  showStream()
 }catch(e){
  if(token===epoch)main.innerHTML='<p class="pad">This record is unavailable. <a class="gold" href="#world">Return to world</a></p>'
  console.error(e)
 }
}
function go(){
 clearTimeout(playbackTimer)
 pageBefore=undefined
 mapView?.destroy()
 mapView=null
 main.innerHTML=''
 window.scrollTo(0,0)
 document.title=home()+' · '+tr(tabs[route()[0]]?.[1]||'Observer')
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
 if(!d||!state||!state.people.length||d.tick<state.world.tick+1)return
 const total=d.total??turnTotal()
 const [view,id,t]=route()
 if(view==='live'){
  if(!$('#slots'))return
  $('#working').textContent=d.slots.length===0&&state.health?.note==='Settled'?'Turn settled · Preparing the next calls':d.slots.length+' generating · '+d.ready+' decided · '+Math.max(0,total-d.slots.length-d.ready)+' waiting · '+fmt(total)+' total'
  if(state.speed==='pause')$('#working').textContent=tr('Paused')+' · '+d.ready+'/'+total+' decided · '+d.slots.length+' finishing'
  $('#turnCount').textContent='Turn '+fmt(d.tick)
  $('#slotBar i').style.width=pc(d.ready,total)+'%'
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
    if(+slot.dataset.id!==s.id||slot.dataset.name!==person(s.pid).name){
      slot.dataset.id=s.id
      slot.dataset.name=person(s.pid).name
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
  if(!s){box.textContent=d.ready===total?'Settling all decisions…':'Preparing the next model calls…';return}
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
  main.innerHTML=`<div class="title"><h1>${tr('Live inference')}</h1><span class="muted">${modelLabel()}</span></div>
  <div class="card watch"><div class="row"><b class="gold" id="turnCount"></b><span id="working">Connecting to the live stream…</span></div><div id="slotBar">${bar(0,turnTotal())}</div></div>
  <div id="slots">${Array.from({length:16},(_,i)=>`<div data-slot="${i}" class="card slot idle">Waiting</div>`).join('')}</div>
  <div class="title"><h2>${icon('book')}Last settlement</h2><a href="#chronicle" class="more">${tr('Chronicle')} ${icon('arrow',16)}</a></div><div id="settlement"></div><div class="title"><h2>${icon('pulse')}Latest decisions</h2><a class="more" href="#log">Full log ${icon('arrow',16)}</a></div><section class="card" id="recent"></section>`
 }
 $('#slots').hidden=!state.people.length
 if(!state.people.length){
  $('#working').textContent=emptyWorld
  $('#turnCount').textContent='Turn '+fmt(state.world.tick)
  $('#slotBar i').style.width='0%'
 }
 $('#settlement').innerHTML=eraStrip(state.world)+`<div class="card pad"><b class="gold">${tr('Turn')} ${fmt(state.world.tick)}</b> · ${when(state.world)}
 ${lifeEvents(state.world)}${jobReport(state.world,null,$('.jobBreakdown')?.open)}${state.events.map(e=>`<p>${esc(e)}</p>`).join('')}<a class="more" href="#log/turn/${state.world.tick}">Inspect outcomes ${icon('arrow',16)}</a></div>`
 if(!$('#recent').matches(':hover')||!$('#recent').children.length)$('#recent').innerHTML=liveRows()
 showStream()
}
function connectStream(){
 const connection=new EventSource('/api/live')
 connection.onmessage=e=>{
  const next=JSON.parse(e.data), prev=streamData
  streamData=next
  showStream()
  if(!prev||next.tick!==prev.tick||next.total!==prev.total||next.ready!==prev.ready||next.slots.map(s=>s.id).join()!=prev.slots.map(s=>s.id).join()){
   pulseFlag=true
  }
 }
 connection.onerror=()=>{if($('#working')&&state?.people.length)$('#working').textContent='Reconnecting to inference…'}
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
  document.documentElement.lang=state.language==='es'?'es':'en'
  if(state.world.community&&!tabs.society){
   tabs.society=['people','Society']
   for(const key of state.civicActions||[])actions[key]=key.replaceAll('_',' ')
   if(last)navigation()
  }
  state.deceased??=[]
  roster.clear()
  for(const p of [...state.people,...state.deceased])roster.set(p.id,p)
  headingName()
  const paused=state.speed==='pause'
  const healthy=!paused&&state.health&&state.now-state.health.updated<30&&!state.health.note.startsWith('Paused')&&!state.health.note.startsWith('Retrying')
  $('#live').textContent=tr(!state.people.length?'Ended':healthy?'Live':state.health?.note.startsWith('Retrying')?'Retrying':'Paused')
  if(paused)$('#live').textContent=tr('Paused')
  else if(state.speed){
   const mode={full:'Full',half:'Half',quarter:'Quarter'}[state.speed]
   $('#live').textContent+=' · '+tr(mode)+' '+({full:'1×',half:'½×',quarter:'¼×'}[state.speed])
  }
  $('#live').className=state.people.length&&healthy?'live':''
  if(!healthy&&$('#working'))$('#working').textContent=state.health?.note||'Waiting for simulator'
  if(!last)go()
  else{
   const [view,id,t]=route()
   const advanced=state.world.tick!==last.world.tick
   if(view==='world')dashboard()
   else if(view==='directory'&&advanced&&t==='live')await directoryPage(epoch,id,t)
   else if(view==='society'&&advanced&&!id)await societyPage(epoch)
   else if(view==='live')livePage()
   else if(view==='resident') {
    if(advanced&&!pageBefore)await render()
    else if(roster.has(+id))intent(person(+id))
   }else if(view==='turn'&&+t>last.world.tick&&(advanced||person(+id)?.status!==last.people.find(p=>p.id===+id)?.status)){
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
 if(cmd==='follow')followPerson(+button.dataset.id,button)
 if(cmd==='stage')$('#era'+button.dataset.id).scrollIntoView({block:'start'})
 if(cmd==='expand')expand()
 if(cmd==='layers')mapView?.toggle()
 if(cmd==='in'||cmd==='out')mapView?.zoom(cmd==='in'?1.4:1/1.4)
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
