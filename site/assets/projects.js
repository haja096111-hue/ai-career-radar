/* Local project model: additive to radar-my-v2, no remote storage. */
(function(root){
'use strict';
const phases=['조사·기획','설계','제작','검증','제출','결과 정리'];
const priorities=['높음','보통','낮음'];
const taskStates=['대기','진행 중','완료'];
const artifactStates=['계획','작성 중','검토 완료','제출 완료'];
const riskStates=['미해결','대응 중','해결'];
const text=(v,n=2000)=>typeof v==='string'?v.slice(0,n):'';
const date=v=>{if(typeof v!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(v))return '';const t=Date.parse(v);return Number.isFinite(t)&&new Date(t).toISOString().slice(0,10)===v?v:''};
const url=v=>{try{const u=new URL(v);return ['https:','http:'].includes(u.protocol)&&!u.username&&!u.password?u.href:''}catch{return ''}};
const choice=(v,list,def)=>list.includes(v)?v:def;
const id=()=>typeof crypto!=='undefined'&&crypto.randomUUID?crypto.randomUUID():Date.now().toString(36)+'-'+Math.random().toString(36).slice(2);
const finite=(v,max)=>typeof v==='number'&&Number.isFinite(v)?Math.max(0,Math.min(max,v)):0;
const rows=(v,fn,max)=>Array.isArray(v)?v.slice(0,max).filter(x=>x&&typeof x==='object'&&!Array.isArray(x)).map(fn):[];
const unique=(arr)=>{let ids=new Set();return arr.map(x=>{if(!x.id||ids.has(x.id))x.id=id();ids.add(x.id);return x})};
function normalize(p={}){
 if(!p||typeof p!=='object'||Array.isArray(p))p={};
 return {version:1,phase:choice(p.phase,phases,phases[0]),priority:choice(p.priority,priorities,'보통'),goal:text(p.goal),start:date(p.start),target:date(p.target),budget:finite(p.budget,1e9),
 tasks:unique(rows(p.tasks,t=>({id:text(t.id,100),title:text(t.title,250),phase:choice(t.phase,phases,phases[0]),status:choice(t.status,taskStates,'대기'),priority:choice(t.priority,priorities,'보통'),due:date(t.due),estimate:finite(t.estimate,10000),actual:finite(t.actual,10000),note:text(t.note)}),200)),
 artifacts:unique(rows(p.artifacts,t=>({id:text(t.id,100),title:text(t.title,250),status:choice(t.status,artifactStates,'계획'),url:url(t.url),note:text(t.note)}),100)),
 risks:unique(rows(p.risks,t=>({id:text(t.id,100),title:text(t.title,250),priority:choice(t.priority,priorities,'보통'),status:choice(t.status,riskStates,'미해결'),mitigation:text(t.mitigation)}),100)),
 logs:unique(rows(p.logs,t=>({id:text(t.id,100),date:date(t.date),text:text(t.text,4000)}),200)),
 submission:{date:date(p.submission?.date),receipt:text(p.submission?.receipt,500),url:url(p.submission?.url),note:text(p.submission?.note)},
 created:date(p.created)};
}
function create(entry,day){
 return normalize({created:day,target:entry.targetDate,tasks:(Array.isArray(entry.tasks)?entry.tasks:[]).map((t,i)=>({id:id(),title:t.text,phase:phases[Math.min(i,5)],status:t.done?'완료':'대기',priority:'보통'}))});
}
function summary(p,day,deadline=''){
 const tasks=p.tasks||[],done=tasks.filter(t=>t.status==='완료').length,open=tasks.filter(t=>t.status!=='완료');
 return {total:tasks.length,done,percent:tasks.length?Math.round(100*done/tasks.length):0,
 overdue:open.filter(t=>t.due&&t.due<day).length,
 dueSoon:open.filter(t=>t.due&&t.due>=day&&Date.parse(t.due)-Date.parse(day)<=3*86400000).length,
 risks:(p.risks||[]).filter(r=>r.status!=='해결').length,
 artifacts:(p.artifacts||[]).filter(a=>['검토 완료','제출 완료'].includes(a.status)).length,
 estimated:tasks.reduce((s,t)=>s+t.estimate,0),actual:tasks.reduce((s,t)=>s+t.actual,0),
 scheduleConflict:!!(p.start&&p.target&&p.start>p.target||p.target&&deadline&&p.target>deadline||tasks.some(t=>t.due&&deadline&&t.due>deadline))};
}
function task(title,phase=phases[0]){return {id:id(),title:text(title,250),phase,status:'대기',priority:'보통',due:'',estimate:0,actual:0,note:''}}
function template(p){if(p.tasks.length)return false;for(let [i,title] of ['공고 요강과 자격 확인','요구사항과 설계 정리','작품·프로토타입 제작','검증 및 제출물 검토','최종 제출 및 접수 확인','결과와 회고 기록'].entries())p.tasks.push(task(title,phases[i]));return true}
function validateImport(p){if(!p||typeof p!=='object'||Array.isArray(p)||p.version!==1)throw Error('지원하지 않는 프로젝트 형식');for(let [key,max] of [['tasks',200],['artifacts',100],['risks',100],['logs',200]]){if(!Array.isArray(p[key])||p[key].length>max)throw Error('프로젝트 '+key+' 형식 또는 한도 오류')}return true}
const api={validateImport,phases,priorities,taskStates,artifactStates,riskStates,normalize,create,summary,task,template,id,date,url};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.RadarProjects=api;
})(typeof globalThis!=='undefined'?globalThis:this);
