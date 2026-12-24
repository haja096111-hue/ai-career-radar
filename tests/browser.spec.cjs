const {test,expect}=require('@playwright/test');
const fs=require('node:fs');
const base={source:'검증용 테스트 기관',start:'2026-12-01',eligibility:'대한민국 국민 누구나, 개인 참가',region:'전국·지역 제한 미기재',verified:true,first_seen:'2026-12-03T09:00:00+09:00',last_seen:'2026-12-03T09:00:00+09:00'};
const items=[
 {...base,id:'test-one',title:'AI 제조 자동화 대회',url:'https://example.org/one',deadline:'2026-12-10',category:'AI 개발·데이터',description:'온라인 참가',prize:'총상금 500만 원'},
 {...base,id:'test-two',title:'AI 영상 제작 공모전',url:'https://example.org/two',deadline:'2026-12-20',category:'AI 영상·숏폼',region:'부울경 언급',description:'온라인 참가',prize:'총상금 100만 원'},
 {...base,id:'test-old',title:'AI 종료 대회',url:'https://example.org/old',start:'2026-11-01',deadline:'2026-12-01',category:'공모전'},
 {...base,id:'test-news',title:'AI 뉴스',url:'https://example.org/news',deadline:'2026-12-20',category:'공모전',verified:false}
];
const payload={items,sources:[{name:'테스트 기관',url:'https://example.org'}],results:[{name:'테스트 기관',ok:true,count:2,error:''}],updated:'2026-12-03T09:00:00+09:00',last_success:'2026-12-03T09:00:00+09:00',added:2};
const nav=(page,tab)=>page.locator('[data-tab="'+tab+'"]');
async function init(page){await page.clock.setFixedTime(new Date('2026-12-03T12:00:00+09:00'));await page.route('**/data.json',r=>r.fulfill({json:payload}));await page.goto('/#discover');await expect(page.locator('#cards .card')).toHaveCount(2);}
test('search, category, region, order, card and list view',async({page})=>{
 await init(page);
 await expect(page.locator('#cards')).not.toContainText('AI 종료 대회');await expect(page.locator('#cards')).not.toContainText('AI 뉴스');
 await page.locator('#q').fill('제조 자동화');await expect(page.locator('#cards .card')).toHaveCount(1);
 await page.locator('#reset').click();await page.locator('#region').selectOption('local');await expect(page.locator('#cards')).toContainText('AI 영상 제작 공모전');
 await page.locator('#reset').click();await page.locator('#sort').selectOption('prize');await expect(page.locator('#cards .card').first()).toContainText('AI 제조 자동화 대회');
 await page.locator('#listview').click();await expect(page.locator('#cards')).toHaveClass(/list/);
 await page.locator('#chips').getByRole('button',{name:/AI 영상·숏폼/}).click();await expect(page.locator('#cards .card')).toHaveCount(1);
});
test('detail, favorites, comparison and recommendation',async({page})=>{
 await init(page);const card=page.locator('#cards .card').first();
 await card.getByRole('button',{name:'상세 보기',exact:true}).click();await expect(page.locator('#detail')).toBeVisible();
 await expect(page.locator('#detailbody')).toContainText('대한민국 국민 누구나');
 await page.locator('#detailbody').getByRole('button',{name:'☆ 관심 등록',exact:true}).click();
 await expect(page.locator('#detailbody')).toContainText('준비 체크리스트');await page.locator('#close').click();
 await page.locator('#cards .card').first().getByRole('button',{name:'+ 비교',exact:true}).click();
 await page.locator('#cards .card').nth(1).getByRole('button',{name:'+ 비교',exact:true}).click();
 await nav(page,'compare').click();await expect(page.locator('#comparetable')).toContainText('AI 제조 자동화 대회');await expect(page.locator('#comparetable')).toContainText('AI 영상 제작 공모전');
 await nav(page,'recommend').click();await expect(page.locator('#recommendcards .card')).toHaveCount(2);
});
test('activity, checklist, note, calendar, persistence and deletion protection',async({page})=>{
 await init(page);await page.locator('#cards .card').first().getByRole('button',{name:'관심 등록',exact:true}).click();
 await nav(page,'saved').click();await page.locator('#savedcards .card').first().getByRole('button',{name:'상세 보기',exact:true}).click();
 await page.locator('#detailbody textarea').fill('작품 준비 메모');
 await page.locator('#detailbody').getByRole('button',{name:'메모 저장',exact:true}).click();
 await page.locator('#detailbody .taskrow input').first().check();
 await expect(page.locator('#detailbody')).toContainText('1/6 완료');
 await page.locator('#detailbody input[type=date]').fill('2026-12-08');await page.locator('#detailbody input[type=date]').dispatchEvent('change');
 await page.locator('#close').click();
 await page.locator('#savedboard').click();await expect(page.locator('#board')).toContainText('AI 제조 자동화 대회');
 await nav(page,'calendar').click();await expect(page.locator('#callist')).toContainText('나의 제출 목표일');
 await page.reload();await nav(page,'saved').click();await page.locator('#savedlist').click();
 await expect(page.locator('#savedcards')).toContainText('작품 준비 메모');
 await page.locator('#savedcards .card').first().getByRole('button',{name:'관심 해제',exact:true}).click({trial:true});
 page.once('dialog',d=>d.dismiss());await page.locator('#savedcards .card').first().getByRole('button',{name:'관심 해제',exact:true}).click();
 await expect(page.locator('#savedcards .card')).toHaveCount(1);
});
test('backup download and restore, calendar and CSV exports',async({page})=>{
 await init(page);await page.locator('#cards .card').first().getByRole('button',{name:'관심 등록',exact:true}).click();await nav(page,'saved').click();
 const downloadPromise=page.waitForEvent('download');await page.locator('#backup').click();const backup=await downloadPromise;const parsed=JSON.parse(fs.readFileSync(await backup.path(),'utf8'));expect(parsed.my['test-one'].item.title).toBe('AI 제조 자동화 대회');
 await page.evaluate(()=>localStorage.clear());await page.reload();await nav(page,'saved').click();await expect(page.locator('#savedcards .card')).toHaveCount(0);
 page.once('dialog',d=>d.accept());await page.locator('#restorefile').setInputFiles({name:'backup.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(parsed))});await expect(page.locator('#savedcards .card')).toHaveCount(1);
 const csvPromise=page.waitForEvent('download');await page.locator('#csv').click();const csv=await csvPromise;expect(fs.readFileSync(await csv.path(),'utf8')).toContain('AI 제조 자동화 대회');
 const icsPromise=page.waitForEvent('download');await page.locator('#allics').click();const ics=await icsPromise;expect(fs.readFileSync(await ics.path(),'utf8')).toContain('DTSTART;VALUE=DATE:20261210');
});
test('real snapshot loads and all menus work without uncaught errors',async({page})=>{
 const errors=[];page.on('pageerror',e=>errors.push(e.message));await page.goto('/#discover');await expect(page.locator('#updated')).not.toContainText('확인 중');
 for(const tab of ['home','discover','calendar','saved','recommend','compare','report','archive','sources']){await nav(page,tab).click();await expect(page.locator('#'+tab)).toBeVisible();}
 expect(errors).toEqual([]);
 const w=await page.evaluate(()=>({client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));expect(w.scroll).toBeLessThanOrEqual(w.client+2);
});
test('bad dataset gives explicit error instead of crash',async({page})=>{
 await page.route('**/data.json',r=>r.fulfill({json:{items:null}}));await page.goto('/#discover');await expect(page.locator('#updated')).toContainText('공고 데이터 형식 오류');
});

test('archive shows stale and cancelled records, preserves aliases and separates active list',async({page})=>{
 const historical={...items[0],status:'open',freshness:'unconfirmed',alias_ids:['old-alias'],source_urls:[{source:'검증용 테스트 기관',url:items[0].url,state:'missing',last_checked:'2026-12-03T10:00:00+09:00'}],history:[{type:'recovered',at:'2026-12-03T09:00:00+09:00',changes:{origin:'backup'}}]};
 const cancelled={...items[1],status:'cancelled',freshness:'confirmed',alias_ids:[],history:[],source_urls:[]};
 const ended={...items[2],status:'closed',freshness:'unconfirmed',alias_ids:[],history:[],source_urls:[]};
 await page.clock.setFixedTime(new Date('2026-12-03T12:00:00+09:00'));
 await page.addInitScript(({item})=>{localStorage.setItem('radar-my-v2',JSON.stringify({'old-alias':{item:{...item,id:'old-alias'},status:'준비 중',note:'보존할 활동 기록'}}))},{item:historical});
 await page.route('**/data.json',r=>r.fulfill({json:{...payload,schema_version:2,items:[historical,cancelled,ended]}}));
 await page.goto('/#discover');await expect(page.locator('#cards .card')).toHaveCount(1);
 await expect(page.locator('#cards')).toContainText('재확인 필요');await expect(page.locator('#cards')).not.toContainText(cancelled.title);
 await nav(page,'archive').click();await expect(page.locator('#archivecards .card')).toHaveCount(3);
 await page.locator('#archivestatus').selectOption('cancelled');await expect(page.locator('#archivecards .card')).toHaveCount(1);await expect(page.locator('#archivecards')).toContainText('취소·중단');
 await page.locator('#archivestatus').selectOption('unconfirmed');await expect(page.locator('#archivecards .card')).toHaveCount(1);
 await page.locator('#archivecards .card').getByRole('button',{name:'상세 보기',exact:true}).click();await expect(page.locator('#detailbody')).toContainText('백업 복구');await expect(page.locator('#detailbody')).toContainText('원문 확인 상태');await page.locator('#close').click();
 await nav(page,'saved').click();await expect(page.locator('#savedcards')).toContainText('보존할 활동 기록');
 expect(await page.evaluate(()=>JSON.parse(localStorage.getItem('radar-my-v2'))['test-one'].note)).toBe('보존할 활동 기록');
});

test('global filters, KST instant, rules evidence and review queue',async({page})=>{
 const global={...items[0],id:'global-one',title:'Global AI Hackathon',scope:'global',region:'해외·온라인',online:true,freshness:'confirmed',start_at:'2026-12-01T10:00:00+09:00',deadline_at:'2026-12-03T13:00:00+09:00',deadline:'2026-12-03',deadline_original:'December 2, 2026 8:00 pm Pacific Time',rules_url:'https://example.org/rules',eligibility_evidence:'Individuals worldwide',online_evidence:'Online',eligibility:'개인 참가 및 글로벌 허용 범위 확인'};
 const stale={...global,id:'global-stale',title:'Stale Global AI',freshness:'unconfirmed'};
 const ended={...global,id:'global-ended',title:'Ended Global AI',deadline_at:'2026-12-03T11:00:00+09:00'};
 await page.clock.setFixedTime(new Date('2026-12-03T12:00:00+09:00'));
 await page.route('**/data.json',r=>r.fulfill({json:{...payload,items:[items[0],global,stale,ended],global_reviews:[{title:'Pending AI',url:'https://example.org/pending',source:'Fixture',reason:'시간대 미확인',status:'review'}]}}));
 await page.goto('/#discover');await expect(page.locator('#cards .card')).toHaveCount(2);
 await page.locator('#region').selectOption('global');await expect(page.locator('#cards .card')).toHaveCount(1);
 await expect(page.locator('#cards')).toContainText('Global AI Hackathon');
 await page.locator('#cards .card').getByRole('button',{name:'상세 보기',exact:true}).click();
 await expect(page.locator('#detailbody')).toContainText('2026-12-03 13:00:00 KST');
 await expect(page.locator('#detailbody')).toContainText('Individuals worldwide');
 await expect(page.locator('#detailbody').getByRole('link',{name:'원문 규정 ↗'})).toHaveAttribute('href','https://example.org/rules');
 await page.locator('#close').click();
 await nav(page,'sources').click();await expect(page.locator('#globalreviews')).toContainText('Pending AI');await expect(page.locator('#globalreviews')).toContainText('시간대 미확인');
});

test('notice evidence is shown with original links and missing fields are unknown',async({page})=>{
 await page.clock.setFixedTime(new Date('2026-12-03T12:00:00+09:00'));
 const enriched={...items[0],notice_details:{organizer:{text:'검증용 기관',label:'주최',url:'https://example.org/one'},publication:{text:'심사 종료 후 공개 가능',label:'결과물 공개',url:'https://example.org/rules'}}};
 await page.route('**/data.json',r=>r.fulfill({json:{...payload,items:[enriched]}}));
 await page.goto('/#discover');await expect(page.locator('#cards .card')).toHaveCount(1);
 await page.locator('#cards .card').getByRole('button',{name:'상세 보기',exact:true}).click();
 await expect(page.locator('#detailbody')).toContainText('공고 세부 정보 및 근거');
 await expect(page.locator('#detailbody')).toContainText('검증용 기관');
 await expect(page.locator('#detailbody')).toContainText('심사 종료 후 공개 가능');
 await expect(page.locator('#detailbody')).toContainText('미확인');
 await expect(page.locator('#detailbody').getByRole('link',{name:'원문 확인 ↗'}).nth(1)).toHaveAttribute('href','https://example.org/rules');
});

test('career evidence scoring sorts separately and shows provenance and uncertainty',async({page})=>{
 await page.clock.setFixedTime(new Date('2026-12-03T12:00:00+09:00'));
 const f=(text)=>({text,label:'fixture',url:'https://example.org/rules'});
 const rich={...items[0],title:'AI 결과물 평가 공모전',ai_evidence:'AI 모델 개발',freshness:'confirmed',notice_details:{submission:f('프로토타입 및 시연 영상'),judging:f('기술성 50%'),certificate:f('상장 제공'),publication:f('결과물 공개 금지'),organizer:f('테스트기관')}};
 const sparse={...items[0],id:'sparse-career',title:'AI 미확인 공모전',notice_details:{},freshness:'confirmed'};
 await page.route('**/data.json',r=>r.fulfill({json:{...payload,items:[sparse,rich]}}));
 await page.goto('/#discover');await expect(page.locator('#cards .card')).toHaveCount(2);
 await page.locator('#sort').selectOption('career');
 await expect(page.locator('#cards .card').first()).toContainText(rich.title);
 await expect(page.locator('#cards .card').first()).toContainText('43 / 100점 근거');
 await page.locator('#cards .card').first().getByRole('button',{name:'상세 보기',exact:true}).click();
 await expect(page.locator('#detailbody')).toContainText('커리어 활용 평가');
 await expect(page.locator('#detailbody')).toContainText('결과물 공개 조건 주의');
 await expect(page.locator('#detailbody')).toContainText('실제 난도·채용·수상 가능성은 예측하지 않습니다');
 await expect(page.locator('#detailbody').getByRole('link',{name:'평가 근거 ↗'}).first()).toHaveAttribute('href',/https:/);
 await page.locator('#close').click();
 await page.locator('#cards .card').last().getByRole('button',{name:'상세 보기',exact:true}).click();
 await expect(page.locator('#detailbody')).toContainText('미확인 항목을 포함한 상한 100점');
});

test('home dashboard and upcoming browse preserve existing discovery state',async({page})=>{
 const upcoming={...items[0],id:'upcoming',title:'AI 접수 예정 공모전',start:'2026-12-12',deadline:'2026-12-28',freshness:'confirmed'};
 await page.clock.setFixedTime(new Date('2026-12-03T12:00:00+09:00'));
 await page.route('**/data.json',r=>r.fulfill({json:{...payload,items:[...items,upcoming]}}));
 await page.goto('/');await expect(page.locator('#home')).toBeVisible();await expect(nav(page,'home')).toHaveAttribute('aria-current','page');
 await expect(page.locator('#homenext')).toContainText(upcoming.title);
 await expect(page.locator('#homehealth')).toContainText('공고 추출 성공');
 await page.locator('#homeupcoming').click();
 await expect(page.locator('#lifecycle')).toHaveValue('upcoming');
 await expect(page.locator('#cards .card')).toHaveCount(1);
 await expect(page.locator('#cards')).toContainText(upcoming.title);
 await page.locator('#activefilters').getByRole('button',{name:'접수 예정 필터 제거'}).click();
 await expect(page.locator('#cards .card')).toHaveCount(2);
 await page.goBack();await expect(page.locator('#home')).toBeVisible();
});
test('career, source freshness, evidence keyword and removable filters',async({page})=>{
 const f=(text)=>({text,label:'fixture',url:'https://example.org/rules'});
 const rich={...items[0],freshness:'confirmed',notice_details:{organizer:f('테스트기관'),submission:f('프로토타입 및 시연 영상'),judging:f('기술성 50%'),certificate:f('상장 제공'),publication:f('결과물 공개 가능')}};
 const stale={...items[1],freshness:'unconfirmed'};
 await page.clock.setFixedTime(new Date('2026-12-03T12:00:00+09:00'));
 await page.route('**/data.json',r=>r.fulfill({json:{...payload,items:[rich,stale]}}));
 await page.goto('/#discover');await expect(page.locator('#cards .card')).toHaveCount(2);
 await page.locator('#q').fill('프로토타입');await expect(page.locator('#cards .card')).toHaveCount(1);
 await page.locator('#activefilters').getByRole('button',{name:'검색: 프로토타입 필터 제거'}).click();
 await page.locator('#freshfilter').selectOption('pending');await expect(page.locator('#cards')).toContainText(stale.title);
 await page.locator('#reset').click();await page.locator('#mincareer').selectOption('40');await expect(page.locator('#cards .card')).toHaveCount(1);
 await page.locator('#filterpanel summary').click();await expect(page.locator('#mincareer')).not.toBeVisible();
 await page.locator('#filterpanel summary').click();await expect(page.locator('#mincareer')).toBeVisible();
});
test('large catalog pagination, reset, theme and navigation accessibility',async({page})=>{
 const many=Array.from({length:29},(_,i)=>({...items[0],id:'p'+i,title:'AI 제조 대회 '+String(i).padStart(2,'0')}));
 await page.clock.setFixedTime(new Date('2026-12-03T12:00:00+09:00'));
 await page.route('**/data.json',r=>r.fulfill({json:{...payload,schema_version:2,items:many}}));
 await page.goto('/#discover');await expect(page.locator('#cards .card')).toHaveCount(24);
 await page.locator('#resultpages').getByRole('button',{name:'다음'}).click();await expect(page.locator('#cards .card')).toHaveCount(5);
 await page.locator('#q').fill('대회 00');await expect(page.locator('#cards .card')).toHaveCount(1);
 await page.locator('#reset').click();await expect(page.locator('#cards .card')).toHaveCount(24);
 await page.locator('#theme').click();await expect(page.locator('body')).toHaveClass(/dark/);
 await expect(page.locator('#theme')).toHaveAttribute('aria-pressed','true');
 await page.reload();await expect(page.locator('body')).toHaveClass(/dark/);
 await expect(nav(page,'discover')).toHaveAttribute('aria-current','page');
 await page.locator('#listview').click();await expect(page.locator('#listview')).toHaveAttribute('aria-pressed','true');
 const w=await page.evaluate(()=>({client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));expect(w.scroll).toBeLessThanOrEqual(w.client+2);
});

test('detail jump navigation, primary actions and keyboard focus restoration',async({page})=>{
 await init(page);
 const opener=page.locator('#cards .card').first().getByRole('button',{name:'상세 보기',exact:true});
 await opener.focus();await opener.click();
 await expect(page.locator('#detail')).toHaveAttribute('aria-labelledby','detailheading');
 await expect(page.locator('#detailheading')).toContainText(items[0].title);
 await expect(page.locator('.detail-primary').getByRole('link',{name:'모집 원문 / 신청 안내 ↗'})).toHaveAttribute('href',items[0].url);
 await page.locator('#detailnav').getByRole('button',{name:'평가 보기'}).click();
 await expect(page.locator('#detailbody h3').filter({hasText:'커리어 활용 평가'})).toBeFocused();
 await page.keyboard.press('Escape');await expect(page.locator('#detail')).not.toBeVisible();
 await expect(opener).toBeFocused();
 await page.locator('#filterpanel summary').click();
 await expect(page.locator('#q')).toBeVisible();
});
test('source filters and mobile menu route',async({page})=>{
 await page.clock.setFixedTime(new Date('2026-12-03T12:00:00+09:00'));
 const results=[{name:'공고 추출',ok:true,count:1,group:'국내'},{name:'접근만 성공',ok:true,count:0,group:'국내'},{name:'차단된 사이트',ok:false,count:0,group:'해외'}];
 await page.route('**/data.json',r=>r.fulfill({json:{...payload,results}}));
 await page.goto('/#sources');await expect(page.locator('#sourcegrid .sourceitem')).toHaveCount(3);
 await page.locator('#sourcehealth').selectOption('failed');await expect(page.locator('#sourcegrid .sourceitem')).toHaveCount(1);
 await expect(page.locator('#sourcegrid')).toContainText('차단된 사이트');
 await page.locator('#sourcehealth').selectOption('');await page.locator('#sourcequery').fill('접근만');await expect(page.locator('#sourcegrid .sourceitem')).toHaveCount(1);
 if(await page.locator('#mobilenav').isVisible()){await page.locator('#mobilenav').selectOption('home');await expect(page.locator('#home')).toBeVisible();}
});
test('240-record catalog limits hidden rendering and supports archive expansion',async({page})=>{
 const many=Array.from({length:240},(_,i)=>({...items[0],id:'large'+i,title:'AI 공고 '+String(i).padStart(3,'0')}));
 await page.clock.setFixedTime(new Date('2026-12-03T12:00:00+09:00'));
 await page.route('**/data.json',r=>r.fulfill({json:{...payload,schema_version:2,items:many}}));
 await page.goto('/#discover');await expect(page.locator('#cards .card')).toHaveCount(24);
 await expect(page.locator('#archivecards .card')).toHaveCount(0);
 await expect(page.locator('#recommendcards .card')).toHaveCount(0);
 await nav(page,'archive').click();await expect(page.locator('#archivecards .card')).toHaveCount(24);
 await page.locator('#archivepages').getByRole('button',{name:'24건 더 보기'}).click();await expect(page.locator('#archivecards .card')).toHaveCount(48);
 await page.locator('#archiveq').fill('239');await expect(page.locator('#archivecards .card')).toHaveCount(1);
 await nav(page,'recommend').click();await expect(page.locator('#recommendcards .card')).toHaveCount(24);
});
test('actual catalog visual snapshots, responsive layout and accessible labels',async({page},testInfo)=>{
 await page.clock.setFixedTime(new Date('2026-12-03T20:10:00+09:00'));
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('/');await expect(page.locator('#loadstate')).not.toBeVisible();
 await expect(page.locator('#home')).toBeVisible();
 for(const mode of ['light','dark']){
  if(mode==='dark')await page.locator('#theme').click();
  for(const name of ['home','discover']){
   await nav(page,name).click();await expect(page.locator('#'+name)).toBeVisible();
   const size=await page.evaluate(()=>({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));expect(size.scroll).toBeLessThanOrEqual(size.width+2);
   const shot=await page.screenshot({fullPage:true});await testInfo.attach(mode+'-'+name,{body:shot,contentType:'image/png'});
  }
 }
 await page.locator('#cards .card').first().getByRole('button',{name:'상세 보기',exact:true}).click();
 await testInfo.attach('detail',{body:await page.screenshot(),contentType:'image/png'});
 await expect(page.locator('#detailnav')).toBeVisible();
 expect(errors).toEqual([]);
});

test('project lifecycle, task planning and legacy checklist preservation',async({page})=>{
 await init(page);await page.locator('#cards .card').first().getByRole('button',{name:'관심 등록',exact:true}).click();
 await nav(page,'saved').click();await page.locator('#savedcards .card').first().getByRole('button',{name:'상세 보기',exact:true}).click();
 await page.locator('#detailbody .taskrow input').first().check();await page.locator('#detailbody input[type=date]').fill('2026-12-08');await page.locator('#detailbody input[type=date]').dispatchEvent('change');
 await page.locator('.projectpanel').getByRole('button',{name:'프로젝트 시작'}).click();
 await expect(page.locator('.projectpanel')).toContainText('1/6 작업 완료');
 await page.getByLabel('프로젝트 단계',{exact:true}).selectOption('제작');
 await page.getByLabel('프로젝트 목표',{exact:true}).fill('현장 안전 AI 제작');
 await page.getByLabel('프로젝트 목표',{exact:true}).dispatchEvent('change');
 await page.getByLabel('작업 상태',{exact:true}).nth(1).selectOption('완료');
 await expect(page.locator('.projectpanel')).toContainText('2/6 작업 완료');
 await page.getByLabel('작업 기한',{exact:true}).nth(2).fill('2026-12-02');await page.getByLabel('작업 기한',{exact:true}).nth(2).dispatchEvent('change');
 await expect(page.locator('.projectpanel')).toContainText('지연 1건');
 await page.getByLabel('새 제출물 이름').fill('시연 영상');await page.locator('.projectsection').filter({has:page.getByRole('heading',{name:'제출물 및 결과물',exact:true})}).getByRole('button',{name:'추가',exact:true}).click();
 await page.getByLabel('제출물 링크',{exact:true}).fill('https://example.org/demo');await page.getByLabel('제출물 링크',{exact:true}).dispatchEvent('change');
 await page.getByLabel('제출물 상태',{exact:true}).selectOption('검토 완료');
 await page.getByLabel('새 위험요소').fill('공개 승인');await page.locator('.projectsection').filter({has:page.getByRole('heading',{name:'위험요소 및 대응',exact:true})}).getByRole('button',{name:'추가',exact:true}).click();
 await page.getByLabel('접수번호',{exact:true}).fill('receipt-1');await page.getByLabel('접수번호',{exact:true}).dispatchEvent('change');
 await page.getByLabel('새 작업 일지').fill('기능 검증 완료');await page.locator('.projectsection').filter({has:page.getByRole('heading',{name:'작업 일지 및 회고',exact:true})}).getByRole('button',{name:'추가',exact:true}).click();
 await page.locator('#close').click();await page.locator('#savedprojects').click();await expect(page.locator('#projectlist')).toContainText('2/6 작업 완료');
 await page.locator('#projectfilter').selectOption('overdue');await expect(page.locator('#projectlist .projectcard')).toHaveCount(1);
 await nav(page,'calendar').click();await expect(page.locator('#callist')).toContainText('프로젝트 작업·목표 일정');await page.locator('#nextmonth').click();await page.locator('#prevmonth').click();await expect(page.locator('#callist')).toContainText('프로젝트 작업·목표 일정');
 await nav(page,'saved').click();await page.reload();await expect(page.locator('#projectworkspace')).toBeVisible();await page.locator('#projectlist').getByRole('button',{name:'프로젝트 열기'}).click();
 await expect(page.getByLabel('프로젝트 목표',{exact:true})).toHaveValue('현장 안전 AI 제작');await expect(page.getByLabel('접수번호',{exact:true})).toHaveValue('receipt-1');await expect(page.locator('.projectpanel')).toContainText('기능 검증 완료');
 const saved=await page.evaluate(()=>JSON.parse(localStorage.getItem('radar-my-v2'))['test-one']);expect(saved.tasks[0].done).toBe(true);expect(saved.tasks[1].done).toBe(false);expect(saved.project.artifacts[0].url).toBe('https://example.org/demo');
});
test('project backup restoration, legacy merge and exports',async({page})=>{
 await init(page);await page.locator('#cards .card').first().getByRole('button',{name:'관심 등록',exact:true}).click();await nav(page,'saved').click();await page.locator('#savedprojects').click();await page.locator('#projectlist').getByRole('button',{name:'프로젝트 시작'}).click();
 await page.getByLabel('개인 목표일',{exact:true}).fill('2026-12-09');await page.getByLabel('개인 목표일',{exact:true}).dispatchEvent('change');
 await page.locator('#close').click();let promise=page.waitForEvent('download');await page.locator('#backup').click();let backup=JSON.parse(fs.readFileSync(await (await promise).path(),'utf8'));expect(backup.my['test-one'].project.target).toBe('2026-12-09');
 const old=structuredClone(backup);delete old.my['test-one'].project;old.my['test-one'].note='이전 형식 메모';
 page.once('dialog',d=>d.accept());await page.locator('#restorefile').setInputFiles({name:'legacy.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(old))});await expect(page.locator('#toast')).toContainText('백업 복원을 완료');
 expect(await page.evaluate(()=>JSON.parse(localStorage.getItem('radar-my-v2'))['test-one'].project.target)).toBe('2026-12-09');
 await page.evaluate(()=>localStorage.clear());await page.reload();await page.locator('#savedprojects').click();page.once('dialog',d=>d.accept());await page.locator('#restorefile').setInputFiles({name:'backup.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(backup))});await expect(page.locator('#projectlist')).toContainText('개인 목표 2026-12-09');
 promise=page.waitForEvent('download');await page.locator('#projectexport').click();expect(fs.readFileSync(await (await promise).path(),'utf8')).toContain('AI 제조 자동화 대회');
 promise=page.waitForEvent('download');await page.locator('#projectics').click();expect(fs.readFileSync(await (await promise).path(),'utf8')).toContain('DTSTART;VALUE=DATE:20261209');
});

test('portfolio editing, selection and private-field exclusion in exports',async({page})=>{
 await init(page);await page.locator('#cards .card').first().getByRole('button',{name:'관심 등록',exact:true}).click();
 await nav(page,'report').click();await page.locator('#portlist').getByRole('button',{name:'실적 작성',exact:true}).click();
 await page.getByLabel('나의 담당 역할',{exact:true}).fill('AI 개발');await page.getByLabel('나의 담당 역할',{exact:true}).dispatchEvent('change');
 await page.getByLabel('실제 결과 및 성과',{exact:true}).fill('테스트 완료');await page.getByLabel('실제 결과 및 성과',{exact:true}).dispatchEvent('change');
 await page.getByLabel('실적 결과 상태',{exact:true}).selectOption('완료');
 await page.getByLabel('기업 제출용 포함',{exact:true}).check();
 await page.locator('#close').click();await expect(page.locator('#portpreview')).not.toContainText(items[0].title);
 await page.locator('#portlist').getByRole('button',{name:'실적 편집',exact:true}).click();
 await page.getByLabel('실적 공개 조건',{exact:true}).selectOption('공개 허용 확인');
 await page.getByLabel('공개 허용 확인 근거',{exact:true}).fill('본인 저작물');await page.getByLabel('공개 허용 확인 근거',{exact:true}).dispatchEvent('change');
 await page.getByLabel('새 증빙 이름').fill('demo');await page.getByRole('button',{name:'증빙 추가',exact:true}).click();
 await page.getByLabel('증빙 URL',{exact:true}).fill('https://example.org/demo');await page.getByLabel('증빙 URL',{exact:true}).dispatchEvent('change');
 await page.getByLabel('증빙 확인 상태',{exact:true}).selectOption('직접 확인');await page.getByLabel('증빙 공개 조건',{exact:true}).selectOption('공개 허용 확인');
 await page.getByLabel('증빙 개인 메모',{exact:true}).fill('SECRET_NOTE');await page.getByLabel('증빙 개인 메모',{exact:true}).dispatchEvent('change');
 await page.locator('#close').click();await expect(page.locator('#portpreview')).toContainText('https://example.org/demo');await expect(page.locator('#portpreview')).not.toContainText('SECRET_NOTE');
 for(const [id,ext] of [['portmd','md'],['porthtml','html']]){page.once('dialog',d=>d.accept());let promise=page.waitForEvent('download');await page.locator('#'+id).click();let download=await promise;expect(download.suggestedFilename()).toContain('.'+ext);let text=fs.readFileSync(await download.path(),'utf8');expect(text).toContain('테스트 완료');expect(text).not.toContain('SECRET_NOTE')}
 await page.reload();await expect(page.locator('#portpreview')).toContainText('테스트 완료');
});
test('portfolio backup survives old backup and restores after clearing local data',async({page})=>{
 await init(page);await page.locator('#cards .card').first().getByRole('button',{name:'관심 등록',exact:true}).click();await nav(page,'report').click();await page.locator('#portlist').getByRole('button',{name:'실적 작성',exact:true}).click();
 await page.getByLabel('공개용 제목',{exact:true}).fill('내 프로젝트');await page.getByLabel('공개용 제목',{exact:true}).dispatchEvent('change');await page.locator('#close').click();
 await nav(page,'saved').click();let promise=page.waitForEvent('download');await page.locator('#backup').click();let backup=JSON.parse(fs.readFileSync(await (await promise).path(),'utf8'));expect(backup.my['test-one'].portfolio.title).toBe('내 프로젝트');
 let legacy=structuredClone(backup);delete legacy.my['test-one'].portfolio;page.once('dialog',d=>d.accept());await page.locator('#restorefile').setInputFiles({name:'old.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(legacy))});await expect(page.locator('#toast')).toContainText('백업 복원을 완료');
 expect(await page.evaluate(()=>JSON.parse(localStorage.getItem('radar-my-v2'))['test-one'].portfolio.title)).toBe('내 프로젝트');
 await page.evaluate(()=>localStorage.clear());await page.reload();page.once('dialog',d=>d.accept());await page.locator('#restorefile').setInputFiles({name:'backup.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(backup))});await expect(page.locator('#toast')).toContainText('백업 복원을 완료');
 await nav(page,'report').click();await expect(page.locator('#portlist')).toContainText('내 프로젝트');
});

test('alert center read state, saved filters, private task and digest',async({page})=>{
 const feed={version:1,updated:payload.updated,health:{configured:1,accessible:1,extracted:1,failed:[]},events:[{id:'public-new',kind:'new',title:items[0].title,detail:'신규 공고',at:payload.updated,item_id:items[0].id},{id:'public-change',kind:'changed',title:items[1].title,detail:'마감 변경',at:payload.updated,item_id:items[1].id}]};
 await page.route('**/alerts.json',r=>r.fulfill({json:feed}));
 await init(page);
 await page.locator('#cards .card').first().getByRole('button',{name:'관심 등록',exact:true}).click();
 await nav(page,'alerts').click();await expect(page.locator('#alertlist')).toContainText('신규 공고');await expect(page.locator('#alertlist')).toContainText('마감 변경');
 await page.locator('#alertsaved').check();await expect(page.locator('#alertlist')).not.toContainText('마감 변경');
 await expect(page.locator('#alertlist')).toContainText('관심 공고 마감');
 await page.locator('#alertreadall').click();await page.locator('#alertunread').check();await expect(page.locator('#alertlist')).toContainText('표시할 알림이 없습니다');
 await page.locator('#alertunread').uncheck();await page.reload();await expect(page.locator('#alertsaved')).toBeChecked();await expect(page.locator('#alerttotal')).toContainText('읽지 않음 0');
 page.once('dialog',d=>d.accept());let download=page.waitForEvent('download');await page.locator('#alertdigest').click();let body=fs.readFileSync(await (await download).path(),'utf8');expect(body).toContain('개인 알림 브리핑');expect(body).not.toContain('마감 변경');
 await nav(page,'saved').click();await page.locator('#savedprojects').click();await page.locator('#projectlist').getByRole('button',{name:'프로젝트 시작'}).click();
 await page.getByRole('button',{name:'기본 작업 템플릿 적용',exact:true}).click();
 await expect(page.getByLabel('작업 기한',{exact:true})).toHaveCount(6);
 await page.getByLabel('작업 기한',{exact:true}).first().fill('2026-12-02');await page.getByLabel('작업 기한',{exact:true}).first().dispatchEvent('change');await page.locator('#close').click();
 await nav(page,'alerts').click();await expect(page.locator('#alertlist')).toContainText('2026-12-02 · 지연');
});
test('feed failure leaves local reminders and last successful feed visible',async({page})=>{
 let fail=false;const feed={version:1,updated:payload.updated,health:{configured:1,accessible:1,extracted:1,failed:[]},events:[{id:'health',kind:'source',title:'수집처 검사',detail:'접근 복구',at:payload.updated,item_id:''}]};
 await page.route('**/alerts.json',r=>fail?r.fulfill({status:503,body:'unavailable'}):r.fulfill({json:feed}));
 await init(page);await nav(page,'alerts').click();await expect(page.locator('#alertlist')).toContainText('접근 복구');
 fail=true;await page.locator('#alertrefresh').click();await expect(page.locator('#alerthealth')).toContainText('공개 알림을 불러오지 못했습니다');await expect(page.locator('#alertlist')).toContainText('접근 복구');
});

test('official API status and review links are separate from verified notices',async({page})=>{
 await page.clock.setFixedTime(new Date('2026-12-03T12:00:00+09:00'));
 await page.route('**/data.json',r=>r.fulfill({json:{...payload,official_apis:{checked_at:'2026-12-03T09:00:00+09:00',results:[{id:'02',name:'K-Startup',state:'ok',rows:20,role:'opportunity',review:20}],pending:[{id:'04',name:'온통청년'}],candidates:[{id:'02',title:'AI 검토 후보',url:'https://www.k-startup.go.kr/view?pbancSn=123',source:'K-Startup',reason:'참가 자격 미확인'}],verified_count:0,detail_checked:0}}}));
 await page.goto('/#sources');await expect(page.locator('#officialsummary')).toContainText('실제 응답 1/1개');
 await expect(page.locator('#officialgrid')).toContainText('온통청년');await expect(page.locator('#officialreviews')).toContainText('AI 검토 후보');
 await page.goto('/#discover');await expect(page.locator('#cards .card')).toHaveCount(2);await expect(page.locator('#cards')).not.toContainText('AI 검토 후보');
});

test('youth policy personal screening is conservative and does not store profile',async({page})=>{
 await page.clock.setFixedTime(new Date('2026-12-03T12:00:00+09:00'));
 await page.route('**/data.json',r=>r.fulfill({json:{...payload,official_apis:{checked_at:'2026-12-03T09:00:00+09:00',results:[{id:'04',name:'온통청년 청년정책',state:'ok',rows:200,role:'discovery',review:200}],pending:[],candidates:[{id:'04',title:'청년 자격증 지원',url:'https://www.youthcenter.go.kr/youthPolicy/ythPlcyTotalSearch/ythPlcyDetail/20261101005400214673',source:'온통청년',status:'review',reason:'원문 확인',conditions:{age:[19,34],jobCd:['0013001'],schoolCd:['0049010'],regions:['26000'],extra_review:true}}],verified_count:0,detail_checked:0}}}));
 await page.goto('/#sources');await expect(page.locator('#youthmatch')).toBeVisible();
 const before=await page.evaluate(()=>JSON.stringify(localStorage));
 await page.locator('#youthmatch input').fill('40');
 await expect(page.locator('#youthmatchresults')).toContainText('명시 조건 불일치');
 await page.locator('#youthmatch input').fill('25');
 await expect(page.locator('#youthmatchresults')).toContainText('일부 조건 일치');
 await expect(page.locator('#youthmatchresults')).toContainText('소득·세부 제한·증빙');
 expect(await page.evaluate(()=>JSON.stringify(localStorage))).toBe(before);
});

test('youth policy original closure overrides preliminary profile match',async({page})=>{
 await page.clock.setFixedTime(new Date('2026-12-03T12:00:00+09:00'));
 await page.route('**/data.json',r=>r.fulfill({json:{...payload,official_apis:{checked_at:'2026-12-03T09:00:00+09:00',results:[{id:'04',name:'온통청년',state:'ok',rows:1,role:'discovery',review:1}],pending:[],candidates:[{id:'04',title:'청년 자격증 지원',url:'https://www.youthcenter.go.kr/youthPolicy/ythPlcyTotalSearch/ythPlcyDetail/20261101005400214673',source:'온통청년',status:'review',detail_status:'closed',reason:'원문 접수 종료 확인',conditions:{age_unrestricted:true,period:'rolling',extra_review:true}}],verified_count:0,detail_checked:1,verification_outcomes:{closed:1}}}}));
 await page.goto('/#sources');await expect(page.locator('#youthmatchresults')).toContainText('원문 접수 종료 · 신청 불가');
 await expect(page.locator('#youthmatchresults')).toContainText('원문 접수 종료 확인');
 await expect(page.locator('#youthmatchresults')).not.toContainText('일부 조건 일치 · 원문 확인');
});
