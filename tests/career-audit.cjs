const fs=require('node:fs');
const assert=require('node:assert/strict');
const {evaluate,axes}=require('../site/assets/career.js');
const data=JSON.parse(fs.readFileSync(process.argv[2]||'site/data.json','utf8'));
const previous=process.argv[3]?JSON.parse(fs.readFileSync(process.argv[3],'utf8')):data;
const ids=x=>new Set(x.items.flatMap(r=>[r.id,...(r.alias_ids||[])]));
const actual=ids(data);
assert.ok(data.items.length>0,'empty catalog');
for(const id of ids(previous))assert.ok(actual.has(id),'lost historical ID '+id);
const rows=data.items.map(x=>{
 const a=evaluate(x);
 assert.equal(a.dimensions.length,axes.length,x.id);
 assert.equal(a.score,a.dimensions.reduce((n,d)=>n+d.points,0));
 assert.ok(a.score>=0&&a.score<=a.possible&&a.possible<=100);
 assert.ok(a.coverage>=0&&a.coverage<=100);
 for(const d of a.dimensions){
  assert.ok(d.points>=0&&d.points<=d.max);
  if(d.points>0)assert.ok(d.evidence&&/^https?:\/\//.test(d.url),x.id+' '+d.key);
  if(d.state==='unknown'||d.state==='caution')assert.equal(d.points,0);
 }
 return {id:x.id,title:x.title,status:x.status,score:a.score,coverage:a.coverage,reviewed:!!a.review,unknown:a.dimensions.filter(d=>d.state==='unknown').map(d=>d.key),flags:a.flags};
});
console.log('Career full-catalog audit PASS',JSON.stringify({updated:data.updated,count:rows.length,historicalIds:ids(previous).size,reviewed:rows.filter(r=>r.reviewed).length,zeroEvidence:rows.filter(r=>r.coverage===0).length,rows:rows.sort((a,b)=>b.score-a.score)}));
