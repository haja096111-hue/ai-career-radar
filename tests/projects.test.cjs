const {test}=require('node:test');
const assert=require('node:assert/strict');
const P=require('../site/assets/projects.js');
test('legacy checklist and personal date migrate without mutating source',()=>{
 const old={targetDate:'2026-12-08',tasks:[{text:'old task',done:true},{text:'next task',done:false}],note:'memo'};
 const clone=structuredClone(old),p=P.create(old,'2026-12-03');
 assert.deepEqual(old,clone);assert.equal(p.target,old.targetDate);assert.equal(p.tasks[0].status,'완료');assert.equal(p.tasks[1].title,'next task');assert.equal(P.summary(p,'2026-12-03').percent,50);
});
test('progress, overdue, due soon, risk, hours and conflicting deadlines',()=>{
 const p=P.normalize({start:'2026-12-04',target:'2026-12-11',tasks:[{title:'A',status:'완료',due:'2026-12-01',estimate:2,actual:3},{title:'B',due:'2026-12-02',estimate:4},{title:'C',due:'2026-12-06',actual:1}],risks:[{title:'one'},{title:'two',status:'해결'}],artifacts:[{title:'demo',status:'검토 완료'}]});
 assert.deepEqual(P.summary(p,'2026-12-03','2026-12-10'),{total:3,done:1,percent:33,overdue:1,dueSoon:1,risks:1,artifacts:1,estimated:6,actual:4,scheduleConflict:true});
});
test('template never replaces work',()=>{const p=P.create({},'2026-12-03');assert.equal(P.template(p),true);assert.equal(p.tasks.length,6);assert.equal(P.template(p),false);assert.equal(p.tasks.length,6)});
test('valid dates and safe URLs only; numeric limits',()=>{const p=P.normalize({start:'2026-02-31',target:'2026-12-10',budget:-50,tasks:[{title:'a',estimate:-1,actual:1e20}],artifacts:[{url:'javascript:alert(1)'},{url:'https://user:pw@example.org'},{url:'https://example.org/a'}]});assert.equal(p.start,'');assert.equal(p.target,'2026-12-10');assert.equal(p.budget,0);assert.equal(p.tasks[0].estimate,0);assert.equal(p.tasks[0].actual,10000);assert.equal(p.artifacts[0].url,'');assert.equal(p.artifacts[1].url,'');assert.equal(p.artifacts[2].url,'https://example.org/a')});
test('backup roundtrip and limit validation',()=>{const p=P.create({tasks:[{text:'one',done:true}]},'2026-12-03');p.logs.push({id:P.id(),date:'2026-12-03',text:'record'});assert.ok(P.validateImport(p));assert.deepEqual(P.normalize(JSON.parse(JSON.stringify(p))),p);assert.throws(()=>P.validateImport({...p,version:2}));assert.throws(()=>P.validateImport({...p,tasks:Array(201).fill({})}))});
test('unique identifiers and unknown states normalize',()=>{const p=P.normalize({tasks:[{id:'same',status:'unknown'},{id:'same',status:'완료'}]});assert.equal(new Set(p.tasks.map(t=>t.id)).size,2);assert.equal(p.tasks[0].status,'대기')});
