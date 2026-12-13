"""Domestic notice sources. Discovery hosts are explicit, never inferred from untrusted links."""
from .source_types import Source
DOMESTIC=[
 Source('DACON','https://dacon.io/competitions',r'^/competitions/(?:official|open)/\d+(?:/overview(?:/(?:description|schedule|rules))?)?/?(?:\?|$)',max_pages=1,max_details=15,known_limit=8,discovery_urls=('https://deck.dacon.io/landing','https://dacon.io/en/competitions'),broad=True,render_js=True),
 Source('DAKER','https://daker.ai/public/hackathons?status=published',r'^/public/hackathons/[^/?]+/?(?:\?|$)',max_pages=1,max_details=15,known_limit=8,discovery_urls=('https://deck.dacon.io/landing',),seed_links=(('https://daker.ai/public/hackathons/dacon-human-in-the-loop-2026','월간 해커톤 HUMAN IN THE LOOP'),('https://daker.ai/public/hackathons/2026-hai-hecto-ai-challenge','2026 HAI(하이)! Hecto AI × Wallet Service Challenge'),),broad=True,render_js=True),
 Source('AI Factory','https://aifactory.space/ko/competition',r'^/ko/competitions/\d+/?(?:\?|$)',max_pages=1,max_details=12,known_limit=6,seed_links=(('https://aifactory.space/ko/competitions/9320','2026 서울 야간경제 활성화 해커톤 (Dopamine Seoul 24)'),),broad=True,render_js=True),
 Source('링커리어','https://linkareer.com/list/contest',r'^/activity/\d+(?:\?|$)',max_pages=2,max_details=12,known_limit=6,broad=True),
 Source('NIA 공지사항','https://www.nia.or.kr/site/nia_kor/ex/bbs/List.do?cbIdx=99835',r'/site/nia_kor/ex/bbs/View\.do\?.*bcIdx=',max_pages=2,max_details=8,known_limit=4,broad=True,group='정부·공공기관'),
 Source('NIPA 사업공고','https://nipa.kr/home/2-2',r'^/home/2-2/\d+(?:\?|$)',max_pages=2,max_details=8,known_limit=4,broad=True,group='정부·공공기관'),
 Source('소통24 공모전','https://modu.go.kr/front/epilogue/epilogueBbsList.do',r'/front/epilogue/epilogueBbsViewPage\.do\?.*bbs_id=',max_pages=2,max_details=12,known_limit=6,broad=True,group='정부·공공기관'),
 Source('서울시 공모전','https://mediahub.seoul.go.kr/competition/competitionListAjax.do',r'^/gongmo/\d+(?:\?|$)',max_pages=2,max_details=8,known_limit=4,broad=True,group='지자체'),
 Source('경기도 통합공모','https://www.gg.go.kr/gongmo/bbs/board.do?bsIdx=923&menuId=4433',r'/gongmo/bbs/boardView\.do\?.*bIdx=',max_pages=2,max_details=8,known_limit=4,broad=True,group='지자체'),
 Source('부산시 통합공지','https://www.busan.go.kr/nbnews',r'^/nbnews/\d+(?:\?|$)',max_pages=2,max_details=8,known_limit=4,broad=True,group='지자체'),
 Source('부산정보산업진흥원','https://bipa.kr/board/business/list',r'/board/business/view\?.*seq=',max_pages=2,max_details=8,known_limit=4,group='지자체'),
 Source('공공데이터포털','https://www.data.go.kr/main/selectDivNoticeDataListView.do',r'/main/selectNotice\.do\?.*|/main/selectDivNoticeDataView\.do\?.*',max_pages=1,max_details=8,known_limit=4,group='정부·공공기관'),
 Source('전국민 AI 경진대회','https://aichallenge4all.or.kr/competitions',r'^/competitions/[^/?]+(?:\?|$)',max_pages=1,max_details=8,known_limit=4,render_js=True,group='정부·공공기관'),
 Source('국토안전관리원 공모전','https://bigtori.kalis.or.kr/contest/list',r'^/contest/(?!list(?:/|$))[\w-]+/?(?:\?|$)',max_pages=1,max_details=8,known_limit=4,seed_links=(('https://bigtori.kalis.or.kr/contest/ai-idea-contest','국토안전관리원 AI·공공데이터·정보공개 대국민 혁신 아이디어 공모전'),),broad=True,group='정부·공공기관'),
 Source('한전KPS 공지사항','https://www.kps.co.kr/web/communication/kpsnews/notice.do?pageIndex=1',r'/web/communication/kpsnews/(?:noticeView|noticeDetail|notice)\.do\?.*(?:nttId|seq|boardSeq)=',max_pages=1,max_details=6,known_limit=3,broad=True,group='기업·공기업'),
 Source('경남 빅데이터 허브','https://bigdata.gyeongnam.go.kr/board/list.gn?boardId=BBS_0000004&menuCd=DOM_000000111003000000&paging=ok&startPage=1',r'/board/view\.gn\?.*dataSid=',max_pages=2,max_details=6,known_limit=3,broad=True,group='지자체'),
 Source('전북도 공지사항','https://www.jeonbuk.go.kr/board/list.jeonbuk?boardId=BBS_0000005&menuCd=DOM_000000102001001000',r'/board/view\.jeonbuk\?.*dataSid=',max_pages=2,max_details=6,known_limit=3,broad=True,group='지자체'),
 Source('충남청년포털','https://youth.chungnam.go.kr/web/main/bbs/cnyouth_notice/list',r'^/web/main/bbs/cnyouth_notice/\d+(?:\?|$)',max_pages=2,max_details=6,known_limit=3,broad=True,group='지자체'),
 Source('대전 공공디자인 공모전','https://www.daejeon.go.kr/dsi/DsiNoticeList.do?menuSeq=3278',r'/dsi/DsiNoticeView\.do\?.*ntatcSeq=',max_pages=1,max_details=6,known_limit=3,broad=True,group='지자체'),
]

# Additional confirmed public notice boards, not claimed as operational until live test.
DOMESTIC += [
 Source('제주콘텐츠진흥원','https://www.ofjeju.kr/communication/notifications.htm?category=5',r'/communication/notifications\.htm\?.*act=view.*seq=',max_pages=2,max_details=6,known_limit=3,broad=True,group='지자체'),
 Source('전남정보문화산업진흥원','https://www.jcia.or.kr/cf/information/notice/business.do',r'^/cf/Board/\d+/detailView\.do(?:\?|$)',max_pages=2,max_details=6,known_limit=3,broad=True,group='지자체'),
 Source('광주정보문화산업진흥원','https://www.gicon.or.kr/board.es?mid=a10204000000&bid=0003',r'/board\.es\?.*act=view.*list_no=',max_pages=1,max_details=6,known_limit=3,broad=True,group='지자체'),
 Source('충북과학문화거점센터','https://csi.chungbuk.kr/notice/',r'/notice/?\?.*bmode=view.*idx=',max_pages=1,max_details=6,known_limit=3,broad=True,group='지자체'),
]

# Official support announcements; only general individual applicants with a dated application and AI evidence are accepted.
DOMESTIC += [
 Source('기업마당 AI 지원사업','https://www.bizinfo.go.kr/sii/siia/selectSIIA200View.do',r'/sii/siia/selectSIIA200Detail\.do\?.*pblancId=',max_pages=2,max_details=10,known_limit=4,broad=True,render_js=True,group='정부·공공기관'),
]

DOMESTIC += [
 Source('AICE 자격시험','https://aice.study/board/notice/list',r'^/board/notice/detail/\d+/?(?:\?|$)',max_pages=1,max_details=10,known_limit=4,discovery_urls=('https://aice.study/certi/examSchedule',),seed_links=(('https://aice.study/board/notice/detail/14641','2026년 AICE 정기시험(Professional) 일정 변경 및 필독 안내'),),broad=True,render_js=True,group='자격증 공식기관'),
]

# PHASE 14 first increment: verified public listing/detail URL structures.
# No seed records; active eligibility, AI and application evidence gates are unchanged.
PHASE14_BOARDS=[
 Source('인천시 공식 공모전','https://www.incheon.go.kr/IC020901',r'^/IC020901/viewPssrpGuidance\?(?:[^&]+&)*pssrpSn=[1-9]\d*(?:&|$)',max_pages=2,max_details=6,known_limit=3,broad=True,group='지자체'),
 Source('강원도 공식 고시공고','https://state.gwd.go.kr/portal/bulletin/notification',r'^/portal/bulletin/notification\?(?:[^&]+&)*articleSeq=[1-9]\d*(?:&|$)',max_pages=2,max_details=6,known_limit=3,broad=True,group='지자체'),
]
DOMESTIC += PHASE14_BOARDS
