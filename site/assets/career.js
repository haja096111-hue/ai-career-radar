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
const api={assess,rubric};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.RadarCareer=api;
})(typeof globalThis!=='undefined'?globalThis:this);
