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
