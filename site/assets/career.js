/* Evidence-based portfolio suitability, not a hiring prediction or award prestige ranking. */
(function(root){
'use strict';
const rubric=[
 ['ai','AI 활용 근거',20],
 ['deliverable','검증 가능한 결과물',25],
 ['judging','심사·평가 기준',15],
 ['recognition','외부 성과 증빙',15],
 ['publication','포트폴리오 공개 조건',15],
 ['organizer','주최기관 확인',10]
];
const usable=f=>f&&typeof f.text==='string'&&f.text.trim()&&/^https?:\/\//i.test(f.url||'');
function assess(x){
 const d=x.notice_details||{},dims=[],flags=[];
 const field=k=>usable(d[k])?d[k]:null;
 const add=(key,state,evidence,reason)=>{const def=rubric.find(r=>r[0]===key);dims.push({key,label:def[1],max:def[2],points:state==='supported'?def[2]:0,state,evidence:evidence?.text||'',url:evidence?.url||'',reason})};
 const raw=(text,url=x.url)=>typeof text==='string'&&text.trim()&&/^https?:\/\//i.test(url||'')?{text,url}:null;
 const ai=field('ai_policy'),aiText=raw(x.ai_evidence);
 const banned=/(?:AI|인공지능).{0,30}(?:금지|불가)|(?:AI|artificial intelligence).{0,45}(?:prohibited|not permitted|not allowed)/i;
 const positive=/(?:AI|인공지능|ChatGPT|LLM|machine learning|artificial intelligence).{0,45}(?:활용|사용|개발|제작|모델|연구|허용|필수|agent|model|build|develop|use|generat|research)|(?:use|build|develop|submit).{0,40}(?:AI|LLM|machine learning)|AI\s*(?:해커톤|경진대회|공모전)/i;
 if((ai&&banned.test(ai.text))||(aiText&&banned.test(aiText.text))){add('ai','caution',ai&&banned.test(ai.text)?ai:aiText,'AI 사용 제한 확인');flags.push('AI 사용 제한');}
 else if(ai&&positive.test(ai.text))add('ai','supported',ai,'AI 활용 조건 명시');
 else if(aiText&&positive.test(aiText.text)&&!/제목 또는 원문 AI 활용 명시/.test(aiText.text)&&!banned.test(aiText.text))add('ai','supported',aiText,'수집된 AI 활용 근거');
 else add('ai','unknown',ai||aiText,'구체적 활용 조건 재확인');
 const sub=field('submission');
 const deliverable=/(소스\s*코드|프로그램|프로토타입|모델|데이터\s*분석|보고서|기획서|제안서|시연|영상|이미지|작품|웹사이트|앱|서비스|포스터|source code|working demo|prototype|model|research report|proposal|video|website|application|project report|dataset|image)/i;
 if(sub&&deliverable.test(sub.text))add('deliverable','supported',sub,'제출할 결과물 명시');
 else add('deliverable','unknown',sub,'구체적 제출물 확인 필요');
 const judge=field('judging');
 if(judge&&/(기술성|창의성|실현|완성도|활용성|적합성|평가|배점|점수|심사위원|혁신|innovation|feasibility|usability|technical|accuracy|score|metric|impact|judg)/i.test(judge.text))add('judging','supported',judge,'평가 항목 또는 방식 명시');
 else add('judging','unknown',judge,'평가 방식 확인 필요');
 const cert=field('certificate'),prizes=field('prizes');
 const neg=/(미발급|발급하지 않|제공하지 않|없음|not (?:issued|provided|awarded)|no (?:certificate|award))/i;
 const award=/(상장|인증서|수료증|참가\s*확인서|대상|최우수상|우수상|장려상|certificate|trophy|winner|award|medal)/i;
 const proof=cert&&award.test(cert.text)&&!neg.test(cert.text)?cert:prizes&&award.test(prizes.text)&&!neg.test(prizes.text)?prizes:null;
 if(proof)add('recognition','supported',proof,'상장·수상 구분 등 외부 증빙 단서');
 else add('recognition','unknown',cert||prizes,'상금만으로 증빙 인정하지 않음');
 const pub=field('publication'),rights=field('rights');
 const restrict=/(공개\s*(?:금지|불가|제한)|공개.{0,25}(?:않|금지|불가)|공개\s*가능하지\s*않|활용\s*불가|공개.{0,25}(?:승인|허가|동의|심사)|(?:승인|허가|동의|심사).{0,25}공개|비밀유지|confidential|do not publish|must not publish|not (?:publish|disclose)|(?:prior|written) (?:approval|consent)|(?:before|until|after).{0,40}review|infohazard)/i;
 const allow=/(?:포트폴리오|결과물|작품).{0,30}(?:공개\s*가능|공개\s*허용|활용\s*가능)|(?:may|can|permitted to) (?:publicly )?(?:publish|share|display).{0,30}(?:work|submission|project|portfolio)/i;
 if((pub&&restrict.test(pub.text))||(rights&&restrict.test(rights.text))){add('publication','caution',pub&&restrict.test(pub.text)?pub:rights,'공개 제한 또는 사전 승인 조건');flags.push('결과물 공개 조건 주의');}
 else if(pub&&allow.test(pub.text))add('publication','supported',pub,'공개 허용 표현 확인; 범위는 원문 확인');
 else add('publication','unknown',pub||rights,'저작권 보유만으로 외부 공개 허용을 추정하지 않음');
 const org=field('organizer');
 if(org&&!/^(?:미정|미확인|추후|unknown\b|TBD\b|N\/A)/i.test(org.text))add('organizer','supported',org,'주최기관 명시 (기관 권위 평가 아님)');
 else add('organizer','unknown',org,'공고 출처를 주최기관으로 간주하지 않음');
 const score=dims.reduce((s,v)=>s+v.points,0),unknown=dims.filter(v=>v.state==='unknown').reduce((s,v)=>s+v.max,0);
 const freshness=x.freshness==='confirmed'?'현재 수집에서 확인':x.verification_method==='manual'?'별도 검토 기록 — 재확인 필요':'원문 재확인 필요';
 if(x.freshness!=='confirmed')flags.push('원문 최신성 확인 필요');
 if(['cancelled','restricted','closed_explicit','closed'].includes(x.status))flags.push('현재 접수 대상 아님');
 return {version:1,score,possible:score+unknown,coverage:100-unknown,dimensions:dims,flags,freshness};
}

/* V2 separates evidence completeness from a weighted, conservative career suitability estimate. */
const reviews=typeof module!=='undefined'&&module.exports?require('./career-reviewed.js'):(root.RadarCareerReviewed||[]);
const axes=[['authority','주최기관 공신력 근거',15],['technical','기술적 요구 수준',25],['practice','기업 실무 연관성',25],['artifact','결과물·성과 증빙',20],['rights','외부 공개 조건',10],['scale','대회 규모 근거',5]];
function reviewFor(x,asOf){
 return reviews.find(r=>r.ids.includes(x.id)&&r.urls.includes(x.url)&&String(x.title).includes(r.titlePattern)&&r.reviewed<=asOf&&asOf<r.expires)||null;
}
function evaluate(x,asOf=new Date(Date.now()+9*3600000).toISOString().slice(0,10)){
 const base=assess(x),r=reviewFor(x,asOf),d=x.notice_details||{},dimensions=[],flags=[...base.flags];
 const field=k=>usable(d[k])?d[k]:null;
 const ev=(text,url=r?.url)=>typeof text==='string'&&text.trim()&&/^https?:\/\//i.test(url||'')?{text,url}:null;
 const add=(key,points,reason,evidence,state=points===null?'unknown':'supported')=>{
  const a=axes.find(a=>a[0]===key);
  dimensions.push({key,label:a[1],max:a[2],points:points??0,state,reason,evidence:evidence?.text||'',url:evidence?.url||''});
 };
 const org=field('organizer');
 if(r?.identityUrl&&r.org) add('authority',15,'기관 식별 자료와 해당 행사 주최 근거 대조; 사회적 명성·수상 인정도를 보장하지 않음',ev(r.org+' · '+r.kind+' · '+r.note,r.identityUrl));
 else if(org&&!/^(미정|미확인|추후|unknown|TBD)/i.test(org.text))add('authority',5,'공고상 명칭만 확인; 독립적 기관 확인 미완료',org);
 else add('authority',null,'실제 주최기관 미확인',org);
 const tech=r?.technical?ev(r.technical):field('submission');
 const t=tech?.text||'';
 if(/구현 필수 여부 미확인/.test(t)||(/(?:아이디어 공모|기획서|proposal)/i.test(t)&&!/구현|MVP|prototype|working demo|source code|개발/i.test(t)))add('technical',5,'아이디어·기획 단계의 요구 수준',tech);
 else if(/(?:본선 진출|본선.*MVP)/i.test(t))add('technical',10,'예선 기획 및 본선 조건부 구현; 모든 참가자의 구현이 아님',tech);
 else if(/코딩 경험 불필요|자연어 설명 기반/.test(t))add('technical',10,'노코드·자연어 앱 제작; 전문 코딩 요구 미확인',tech);
 else if(/(?:에이전트 개발|AI 에이전트|에이전트 식별|모델 학습|알고리즘 구현|벤치마크 구현|평가·벤치마크|model training|benchmark implementation)/i.test(t))add('technical',25,'AI 시스템 또는 평가 구현 요구; 실제 소요시간·난도는 미확인',tech);
 else if(/(?:프로토타입|앱 제작|MVP|source code|working demo|웹서비스 구현|prototype|프로그램 개발)/i.test(t))add('technical',18,'동작하는 구현물 요구',tech);
 else if(/(?:영상|이미지|음악|작품|video|image|1080p)/i.test(t))add('technical',10,'콘텐츠 제작 요구; 코딩·모델 개발 필수로 보지 않음',tech);
 else if(/(?:연구 보고서|research report|보고서)/i.test(t))add('technical',12,'연구·보고서 제출 요구; 구현 여부 미확인',tech);
 else add('technical',null,'제출 요건으로 기술 수준 판별 불가',tech);
 const work=r?.work?ev(r.work):null;
 if(work)add('practice',/산업현장|전력설비|AI 안전성 연구|월렛 기반|상호운용성/.test(work.text)?25:15,'실제 공고의 적용 분야 기반 실무 연관성; 채용 수요나 합격 가능성 아님',work);
 else if(field('submission')&&/상업적 이용 가능한 생성형 AI|commercial use/i.test(field('submission').text))add('practice',10,'상업 사용 가능한 제작물 요구; 실제 기업 업무 적용은 미확인',field('submission'));
 else add('practice',null,'구체적인 업무·산업 문제 확인 필요',null);
 const sub=r?.deliverable?ev(r.deliverable):field('submission');
 const judge=r?.judging?ev(r.judging):field('judging');
 const recognition=base.dimensions.find(v=>v.key==='recognition');
 const proof=!!sub&&/(앱 제작|웹사이트|에이전트 개발|MVP|보고서|도구|코드|시연|프로토타입|영상|이미지|작품|기획서|1080p|source code|research report|prototype|demo|model)/i.test(sub.text);
 const evaluation=!!judge&&/기술성|창의성|평가|심사|배점|혁신성|실행 품질|innovation|metric|score/i.test(judge.text);
 if(proof||evaluation||recognition.state==='supported')add('artifact',(proof?12:0)+(evaluation?5:0)+(recognition.state==='supported'?3:0),'결과물 12점, 평가 5점, 외부 증빙 3점 중 확인분; 수상 여부는 별개',sub||judge||ev(recognition.evidence,recognition.url));
 else add('artifact',null,'실제 제출물 및 평가·성과 증빙 미확인',sub||judge);
 const artifact=dimensions.find(v=>v.key==='artifact');artifact.sources=[...(proof?[{label:'제출물',...sub}]:[]),...(evaluation?[{label:'평가',...judge}]:[]),...(recognition.state==='supported'?[{label:'성과 증빙',text:recognition.evidence,url:recognition.url}]:[])];
 const rights=base.dimensions.find(v=>v.key==='publication');
 if(r?.publication||rights.state==='caution'){add('rights',0,'외부 공개 조건 또는 사전 승인 제한 확인',r?.publication?ev(r.publication):ev(rights.evidence,rights.url),'caution');flags.push('외부 공개 전 공식 규정 확인');}
 else if(rights.state==='supported')add('rights',10,'공개 허용 표현 확인; 범위·권리 조건 별도 확인',ev(rights.evidence,rights.url));
 else add('rights',null,'저작권 보유만으로 공개 허용 추정 금지',field('rights'));
 // Competition scale cannot be inferred from prize pool, institution name or edition number.
 if(r?.scale&&r.scaleUrl)add('scale',3,'본선 선발 규모만 확인; 참가자 수·경쟁률 미확인',ev(r.scale,r.scaleUrl));
 else add('scale',null,'실제 참가자 수·본선 선발 규모·경쟁률 등 검증 자료 부족',null);
 if(r?.duplicate)flags.push(r.duplicate);
 if(r?.caution)flags.push(r.caution);
 const score=dimensions.reduce((s,v)=>s+v.points,0);
 // Partial criteria leave the remaining points unresolved; restrictions are explicit zero.
 const possible=dimensions.reduce((s,v)=>s+(v.state==='caution'?v.points:v.max),0);
 const coverage=dimensions.filter(v=>v.state!=='unknown').reduce((s,v)=>s+v.max,0);
 return {version:2,score,possible,coverage,dimensions,flags:[...new Set(flags)],review:r?{url:r.url,identityUrl:r.identityUrl||'',reviewed:r.reviewed,expires:r.expires,note:r.note}:null,base};
}
const api={assess,rubric,evaluate,axes};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.RadarCareer=api;
})(typeof globalThis!=='undefined'?globalThis:this);
