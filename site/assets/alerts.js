/* Public feed + private, browser-local reminders. No personal data sent to a server. */
(function(root){
'use strict';
const kinds=['new','changed','deadline','source','health','personal','task'];
const labels={new:'신규',changed:'공고 변경',deadline:'마감',source:'수집처 상태',health:'수집 상태',personal:'개인 일정',task:'프로젝트 작업'};
const done=new Set(['제출 완료','결과 대기','수상·완료']);
const terminal=new Set(['closed','closed_explicit','cancelled','restricted']);
const days=(a,b)=>Math.round((Date.parse(a)-Date.parse(b))/86400000);
const clean=(x,n=500)=>typeof x==='string'?x.slice(0,n):'';
function settings(x={}){return {days:[1,3,7,14].includes(Number(x.days))?Number(x.days):7,kinds:Array.isArray(x.kinds)?[...new Set(x.kinds.filter(k=>kinds.includes(k)))]:[...kinds],savedOnly:x.savedOnly===true,min:[0,40,60,80].includes(Number(x.min))?Number(x.min):0,desktop:x.desktop===true}}
function validFeed(x){return !!x&&x.version===1&&typeof x.updated==='string'&&Number.isFinite(Date.parse(x.updated))&&Array.isArray(x.events)&&x.events.length<=500&&x.health&&Array.isArray(x.health.failed)}
function feedEvents(x){if(!validFeed(x))return [];return x.events.filter(e=>e&&kinds.slice(0,5).includes(e.kind)&&['id','title','detail','at','item_id'].every(k=>typeof e[k]==='string')&&Number.isFinite(Date.parse(e.at))).map(e=>({id:clean(e.id,100),kind:e.kind,title:clean(e.title),detail:clean(e.detail),at:e.at,item_id:clean(e.item_id,200)}))}
function localEvents(items,my,day,now,window){
 const index=new Map();for(const x of items)for(const id of [x.id,...(x.alias_ids||[])])index.set(id,x);
 let events=[];
 const add=(kind,id,title,detail,at,item_id)=>events.push({id:kind+':'+id+':'+at,kind,title,detail,at:at+'T00:00:00+09:00',item_id});
 for(const [id,z] of Object.entries(my)){
  const x=index.get(id)||z?.item;if(!x?.title)continue;const canonical=x.id||id;
  if(!done.has(z.status)&&!terminal.has(x.status)){
   let n=days(x.deadline,day);
   if(Number.isFinite(n)&&n>=0&&n<=window&&(!x.deadline_at||Date.parse(x.deadline_at)>now))add('personal',canonical+':deadline',x.title,'관심 공고 마감 '+x.deadline+(x.freshness==='confirmed'?'':' · 원문 재확인 필요'),x.deadline,canonical);
   if(z.targetDate&&days(z.targetDate,day)<=window&&Number.isFinite(days(z.targetDate,day)))add('personal',canonical+':target',x.title,'개인 제출 목표 '+z.targetDate+(z.targetDate<day?' · 지연':''),z.targetDate,canonical);
  }
  const p=z.project;if(!p||z.status==='수상·완료')continue;
  if(p.target&&Number.isFinite(days(p.target,day))&&days(p.target,day)<=window)add('personal',canonical+':project',x.title,'프로젝트 목표 '+p.target+(p.target<day?' · 지연':''),p.target,canonical);
  for(const t of Array.isArray(p.tasks)?p.tasks:[])if(t.status!=='완료'&&t.due&&Number.isFinite(days(t.due,day))&&days(t.due,day)<=window)add('task',canonical+':'+t.id,x.title,clean(t.title)+' · '+t.due+(t.due<day?' · 지연':''),t.due,canonical);
 }
 return [...new Map(events.map(e=>[e.id,e])).values()];
}
function filter(events,prefs,my,items,score,hidden=[]){
 const s=settings(prefs),index=new Map(),skip=new Set(hidden);for(const x of items)for(const id of [x.id,...(x.alias_ids||[])])index.set(id,x);
 return events.filter(e=>{if(!s.kinds.includes(e.kind))return false;const x=index.get(e.item_id);if(e.item_id&&(skip.has(e.item_id)||skip.has(x?.id)))return false;if(e.kind==='source'||e.kind==='health')return true;
 if(['personal','task'].includes(e.kind))return true;
 if(s.savedOnly&&!my[e.item_id]&&!my[x?.id]&&!(x?.alias_ids||[]).some(a=>my[a]))return false;
 return !s.min||(x&&score(x)>=s.min);
 }).sort((a,b)=>{let al=['personal','task'].includes(a.kind),bl=['personal','task'].includes(b.kind);return al!==bl?al?-1:1:al?a.at.localeCompare(b.at):b.at.localeCompare(a.at)});
}
function mergeRead(a,b){return [...new Set([...a,...b].filter(x=>typeof x==='string'&&x.length<=500))].slice(-2000)}
const api={kinds,labels,settings,validFeed,feedEvents,localEvents,filter,mergeRead};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.RadarAlerts=api;
})(typeof globalThis!=='undefined'?globalThis:this);
