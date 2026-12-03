"""Independent per-site descriptors; transport and parsers shared."""
from .source_types import Source

SITES=[
    Source('AI 라운지','https://www.ai-lounge.co.kr/support/c/contest',r'^/support/\d+/?(?:\?|$)'),
    Source('위비티','https://www.wevity.com/?c=find',r'[?&]gbn=view(?:ok)?(?:&|$)'),
    Source('지콘테스트','https://gcontest.co.kr/front/index',r'/front/(?:m/)?comp/view/\d+'),
    Source('486 STUDIO','https://contest.486studio.com/?q=&sort=deadline&status=open&type=',r'^/contests/\d{4}/[^/?]+/?(?:\?|$)'),
    Source('콘테스트코리아','https://www.contestkorea.com/sub/list.php?int_gbn=1',r'/sub/view\.php\?.*str_no='),
    Source('올콘','https://www.all-con.co.kr/',r'/view/contest/\d+'),
    Source('씽굿','https://www.thinkcontest.com/thinkgood/index.do',r'/thinkgood/user/contest/view\.do\?'),
]

from .domestic import DOMESTIC
SITES += DOMESTIC

from .global_sources import GLOBAL
SITES += GLOBAL
