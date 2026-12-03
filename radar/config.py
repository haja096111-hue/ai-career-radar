"""Collector configuration and matching patterns."""
import re
UA='AI-Career-Radar'
SOURCES=[
 ('AI 라운지','https://www.ai-lounge.co.kr/support/c/contest',r'^/support/\d+/?$'),
 ('위비티','https://www.wevity.com/?c=find',r'[?&]gbn=view(?:ok)?(?:&|$)'),
 ('지콘테스트','https://gcontest.co.kr/front/index',r'/front/(?:m/)?comp/view/\d+'),
 ('486 STUDIO','https://contest.486studio.com/?q=&sort=deadline&status=open&type=',r'^/contests/\d{4}/[^/]+/?$'),
 ('콘테스트코리아','https://www.contestkorea.com/sub/list.php?int_gbn=1',r'/sub/view\.php\?.*str_no='),
 ('올콘','https://www.all-con.co.kr/',r'/view/contest/\d+'),
 ('씽굿','https://www.thinkcontest.com/thinkgood/index.do',r'/thinkgood/user/contest/view\.do\?'),
]
SEEDS=[
 dict(title='제2회 저상버스 인식개선 사진·AI 이미지 공모전',source='부산뇌병변복지관',url='https://www.ai-lounge.co.kr/support/198',start='2026-11-04',deadline='2026-12-04',eligibility='부산 거주 시민 누구나, 1인 최대 2점',region='부울경 언급',category='AI 이미지·디자인',description='저상버스와 교통약자 이동권을 주제로 AI 이미지 출품. 12월 4일 18시 마감.'),
 dict(title='2026 부산 미래 직업·평생교육 AI 영상 공모전',source='부산과학기술대학교·KNN',url='https://gcontest.co.kr/front/m/comp/view/38312',start='2026-11-09',deadline='2026-12-23',eligibility='부산의 미래 직업과 평생교육에 관심 있는 누구나, 개인 또는 팀',region='부울경 언급',category='AI 영상·숏폼',description='생성형 AI 활용 영상 1작품 제출.'),
 dict(title='2026 전 국민 AI 공모전 AI 불씨',source='세종사이버대학교',url='https://www.all-con.co.kr/view/contest/545236?device=pc',start='2026-11-23',deadline='2026-12-20',eligibility='대한민국 국민 누구나, 개인 또는 3인 이내 팀',region='전국·지역 제한 미기재',category='공모전',description='AI 창작물 및 일상 속 AI 활용 사례 출품.'),
]
AI=re.compile(r'(?<![A-Za-z])AI(?![A-Za-z])|인공지능|생성형|머신러닝|딥러닝|LLM|바이브\s*코딩',re.I)
EVENT=re.compile(r'공모전|경진대회|해커톤|콘테스트|챌린지|창작대회|아이디어톤|hackathon|challenge|자격시험|지원사업',re.I)
BAD_TITLE=re.compile(r'수상자\s*(발표|공개)|수상작\s*(발표|공개|전시)|성료|개최\s*결과|팀원\s*모집|교육생\s*모집|서포터즈|후기|보도자료|공모전\s*준비\s*중|교정\s*서비스')
PUBLIC=re.compile(r'누구나|제한\s*없음|일반인|전\s*국민|대한민국\s*국민|성인|직장인|개인\s*(?:또는|및|참가|응모|지원|접수)|1\s*인\s*(?:참가|응모|출품)')
SOLO=re.compile(r'개인|1\s*인|단독|누구나|제한\s*없음|일반인|전\s*국민|성인')
RESTRICT=re.compile(r'만\s*\d+\s*세\s*(?:이하|미만)|청소년\s*(?:만|대상|한정)|(?:대학(?:원)?생|재학생|초등학생|중학생|고등학생|학생|미성년자|임직원|회원|청년|예비창업자|기업|장애인|취업준비생|구직자|졸업생|외국인)\s*(?:만|한정|대상|이어야)|팀\s*(?:필수|단위로만|으로만)|(?:2|두|3|세|4|네)\s*(?:명|인)\s*이상|현직자\s*(?:제외|불가)|개인\s*(?:참가|응모)\s*불가')
LOCAL=re.compile(r'서울|경기|인천|대전|대구|광주|세종|충북|충남|전북|전남|강원|경북|제주|충청|전라|경상북도')
REGION=re.compile(r'부산|울산|경남|경상남도|부울경')
LABEL=re.compile(r'^(?:[●■◆▶○※\-]\s*)?(?:참가\s*(?:대상|자격|형태)|응모\s*(?:대상|자격|형태)|공모\s*(?:대상|자격)|지원\s*(?:대상|자격)|출품\s*자격|모집\s*대상|대상|응시\s*자격)\s*[:：]?\s*(.*)$')
NEXT=re.compile(r'^(?:[●■◆▶○※]\s*)?(?:접수\s*(?:기간|방법|일정)|공모\s*(?:주제|기간|일정|분야)|시상|상금|제출|심사|주최|문의|참가\s*방법|신청\s*(?:방법|기간)|홈페이지|유의사항)')
DATE=r'(20\d{2})\s*[.\-/년]\s*(\d{1,2})\s*[.\-/월]\s*(\d{1,2})\s*(?:일|\.)?'
END=r'(?:(20\d{2})\s*[.\-/년]\s*)?(\d{1,2})\s*[.\-/월]\s*(\d{1,2})\s*(?:일|\.)?'
RANGE=re.compile(DATE+r'\s*(?:\([^)]*\))?\s*(?:오전|오후)?\s*(?:\d{1,2}\s*[:시]\s*\d{0,2}(?:분)?)?\s*(?:~|～|–|—|부터| - )\s*'+END)
BLOCK=set('p div li tr td th h1 h2 h3 h4 h5 h6 br section article dl dt dd ul ol main header footer nav'.split())
