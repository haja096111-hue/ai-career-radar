"""Verify official public schedule references without claiming restored legacy APIs."""
from radar.network import Client
from radar.source_types import html_page
import re
PLAN='https://www.q-net.or.kr/man004.do?ARTL_SEQ=5283125&BOARD_ID=Q001&gSite=Q&id=man00402&notiType=10'
DETAIL='https://www.q-net.or.kr/crf005.do?id=crf00503s02&jmCd=2101'
def check(url,required):
    raw,enc,actual=Client(url,budget=30,attempts=2).get(url)
    assert actual==url,'unexpected final URL'
    body=' '.join(html_page(raw,enc).lines())
    assert all(re.search(p,body) for p in required),'required schedule evidence absent'
    print('Q-Net reference PASS',url,flush=True)
check(PLAN,[r'2027년도\s*국가기술자격검정\s*시행계획',r'국가기술자격법'])
check(DETAIL,[r'필기원서접수',r'실기원서접수',r'20\d{2}\.\d{2}\.\d{2}'])
