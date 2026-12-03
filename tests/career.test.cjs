const {test}=require('node:test');
const assert=require('node:assert/strict');
const {assess}=require('../site/assets/career.js');
const url='https://example.org/notice';
const f=text=>({text,url,label:'fixture'});
const base={url,title:'AI 공모전',freshness:'confirmed',status:'open'};
test('missing evidence is unknown, not low inherent value',()=>{
 const a=assess(base);assert.equal(a.score,0);assert.equal(a.possible,100);assert.equal(a.coverage,0);
});
test('six dimensions require explicit evidence',()=>{
 const a=assess({...base,ai_evidence:'AI 모델 개발',notice_details:{submission:f('프로토타입 및 시연 영상'),judging:f('기술성 50%'),certificate:f('상장 제공'),publication:f('결과물 공개 가능'),organizer:f('테스트기관')}});
 assert.equal(a.score,100);assert.equal(a.coverage,100);assert.equal(a.possible,100);
});
test('publication restriction overrides permission and ownership',()=>{
 const a=assess({...base,notice_details:{publication:f('결과물 공개 가능하나 사전 승인 필요'),rights:f('저작권은 참가자에게 귀속; 공개 금지')}});
 assert.equal(a.dimensions.find(d=>d.key==='publication').state,'caution');
 assert.ok(a.flags.includes('결과물 공개 조건 주의'));
});
test('prize alone and source brand do not establish award credentials or organizer',()=>{
 const a=assess({...base,source:'Kaggle',prize:'1000000 USD',notice_details:{prizes:f('총상금 100만원'),organizer:f('미확인')}});
 assert.equal(a.score,0);
});
test('generic AI evidence or unsafe URL cannot earn points',()=>{
 const a=assess({...base,ai_evidence:'제목 또는 원문 AI 활용 명시',notice_details:{organizer:{text:'기관',url:'javascript:alert(1)'}}});
 assert.equal(a.score,0);
});
test('AI prohibition overrides positive AI evidence',()=>{
 const a=assess({...base,ai_evidence:'AI 모델 개발',notice_details:{ai_policy:f('AI 사용 금지')}});
 assert.equal(a.dimensions.find(d=>d.key==='ai').state,'caution');
});
test('stale records and restrictions stay visible as flags',()=>{
 const a=assess({...base,freshness:'unconfirmed',status:'restricted'});
 assert.ok(a.flags.includes('원문 최신성 확인 필요'));assert.ok(a.flags.includes('현재 접수 대상 아님'));
});

const {evaluate}=require('../site/assets/career.js');
const reviewed=require('../site/assets/career-reviewed.js');
const date='2026-12-03';
const entry=id=>reviewed.find(r=>r.ids.includes(id));
const row=id=>{const r=entry(id);return {...base,id,title:r.titlePattern,url:r.urls[r.ids.indexOf(id)]||r.urls[0]}};
const axis=(a,k)=>a.dimensions.find(d=>d.key===k);
test('full evidence review applies only to matching event and date',()=>{
 const x=row('25bcf275597997ca4e5bf80c');
 assert.equal(axis(evaluate(x,date),'authority').points,15);
 assert.equal(axis(evaluate(x,date),'technical').points,25);
 assert.equal(axis(evaluate({...x,url:'https://example.org/fake'},date),'authority').points,0);
 assert.equal(evaluate(x,'2026-12-17').review,null);
});
test('idea, no-code, and engineering must differ',()=>{
 assert.equal(axis(evaluate(row('9be1ef197bb6739655f7750c'),date),'technical').points,5);
 assert.equal(axis(evaluate(row('8af752c8bedcefbd97ff628d'),date),'technical').points,10);
 assert.equal(axis(evaluate(row('25bcf275597997ca4e5bf80c'),date),'technical').points,25);
});
test('conditional finals and documented scale',()=>{
 const a=evaluate(row('686cf8f56f4e6285475f56af'),date);
 assert.equal(axis(a,'technical').points,10);
 assert.equal(axis(a,'scale').points,3);
 assert.ok(a.flags.some(f=>f.includes('현장 교육')));
});
test('public research output restrictions are carried into evaluation',()=>{
 const a=evaluate(row('f3a93adca3d65787764cc914'),date);
 assert.equal(axis(a,'rights').state,'caution');
 assert.equal(axis(a,'rights').points,0);
});
test('unknowns and named organizer are not verified prestige',()=>{
 const a=evaluate({...base,source:'Google',prize:'USD 1000000',notice_details:{organizer:f('테스트 기관')}},date);
 assert.equal(axis(a,'authority').points,5);
 assert.equal(axis(a,'scale').state,'unknown');
 assert.equal(a.score,5);assert.equal(a.possible,100);
});
test('reviewed duplicate IDs retain evidence and warnings',()=>{
 const ids=['25bcf275597997ca4e5bf80c','60f55bf2c6f474b91e10544f'];
 for(const id of ids)assert.ok(evaluate(row(id),date).flags.some(f=>f.includes('공고 2건')));
});
test('reviewed records have explicit evidence provenance',()=>{
 const ids=new Set();
 for(const r of reviewed){assert.ok(r.reviewed<r.expires);assert.match(r.url,/^https:\/\//);assert.equal(r.ids.length,r.urls.length);for(const id of r.ids){assert.ok(!ids.has(id));ids.add(id)}}
});

test('Cognizant website implementation counts as a deliverable without overriding stale flags',()=>{
 const a=evaluate({...row('manual-cognizant-agenticweb-2026'),freshness:'unconfirmed'},date);
 assert.equal(axis(a,'artifact').points,12);
 assert.equal(axis(a,'artifact').sources[0].label,'제출물');
 assert.ok(a.flags.includes('원문 최신성 확인 필요'));
});
