"""Domestic public notice endpoints; access is tested by the existing policy-aware client."""
from .source_types import Source
DOMESTIC=[
 Source('DACON','https://dacon.io/competitions',r'^/competitions/(?:official|open|practice)/\d+/(?:overview|rules|description)(?:/|$|\?)',max_pages=1,max_details=15,known_limit=8),
 Source('DAKER','https://daker.ai/public/hackathons',r'^/public/hackathons/[^/?]+(?:/)?(?:\?|$)',max_pages=1,max_details=15,known_limit=8),
 Source('AI Factory','https://aifactory.space/ko/competition',r'^/ko/(?:competition|task)/\d+(?:/[^?]*)?(?:\?|$)',max_pages=1,max_details=12,known_limit=6),
 Source('링커리어','https://linkareer.com/list/contest',r'^/activity/\d+(?:\?|$)',max_pages=2,max_details=12,known_limit=6),
 Source('NIA 공지사항','https://www.nia.or.kr/site/nia_kor/ex/bbs/List.do?cbIdx=99835',r'/site/nia_kor/ex/bbs/View\.do\?.*bcIdx=',max_pages=2,max_details=8,known_limit=4),
 Source('NIPA 사업공고','https://nipa.kr/home/2-2',r'^/home/2-2/\d+(?:\?|$)',max_pages=2,max_details=8,known_limit=4),
 Source('소통24 공모전','https://modu.go.kr/front/epilogue/epilogueBbsList.do',r'/front/epilogue/epilogueBbsViewPage\.do\?.*bbs_id=',max_pages=2,max_details=12,known_limit=6),
 Source('서울시 공모전','https://mediahub.seoul.go.kr/competition/competitionListAjax.do',r'^/gongmo/\d+(?:\?|$)',max_pages=2,max_details=8,known_limit=4),
 Source('경기도 통합공모','https://www.gg.go.kr/gongmo/bbs/board.do?bsIdx=923&menuId=4433',r'/gongmo/bbs/boardView\.do\?.*bIdx=',max_pages=2,max_details=8,known_limit=4),
 Source('부산시 통합공지','https://www.busan.go.kr/nbnews',r'^/nbnews/\d+(?:\?|$)',max_pages=2,max_details=8,known_limit=4),
 Source('부산정보산업진흥원','https://bipa.busanit.or.kr/board/business',r'/board/business/view\?.*seq=',max_pages=2,max_details=8,known_limit=4),
 Source('공공데이터포털','https://www.data.go.kr/main/selectDivNoticeDataListView.do',r'/main/selectNotice\.do\?.*|/main/selectDivNoticeDataView\.do\?.*',max_pages=1,max_details=8,known_limit=4),
 Source('전국민 AI 경진대회','https://aichallenge4all.or.kr/competitions',r'^/competitions/[^/?]+(?:\?|$)',max_pages=1,max_details=8,known_limit=4),
]
