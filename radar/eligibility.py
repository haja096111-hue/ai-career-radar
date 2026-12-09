"""Explicit exclusions, shared by collectors and archived records."""
import re
NO_GENERAL=re.compile(r'(?:현직자|직장인|일반인)\s*(?:등\s*일반인\s*)?(?:참여|참가|응모|지원)?\s*(?:불가|제외)|(?:개인|1\s*인)\s*(?:참가|참여|응모|지원)\s*불가|팀\s*(?:필수|으로만|단위로만)|(?:만\s*)?\d{1,2}\s*[~～\-]\s*(?:만\s*)?\d{1,2}\s*세|만\s*\d+\s*세\s*(?:이하|미만)|(?:대학(?:원)?생|재학생|학생|청소년|임직원)\s*(?:만|한정|전용)|(?:강좌|과정)\s*(?:를|을)?\s*이수한\s*(?:누구나|사람)|(?:기존|이전)\s*취득자\s*(?:대상|한정)')
STUDENT=re.compile(r'학부생|대학(?:원)?생|재학생|고등학생|중학생|초등학생|대학생|학생')
GENERAL=re.compile(r'국민\s*누구나|전\s*국민|대한민국\s*국민|일반인|직장인|제한\s*없음|자격\s*제한\s*없음')
def clean_evidence(s):
    # Related cards on contest portals must not contribute eligibility or dates.
    return re.split(r'(?:▶\s*)?접수\s*\d{1,2}[.]\d{1,2}\s*[~～]\s*\d{1,2}[.]\d{1,2}\s*심사|(?:관련|추천|인기|다른|최근 본)\s*(?:공모전|대회|활동)',s or '',maxsplit=1)[0].strip()
# Explicit narrower conditions override a generic listing badge.
CONDITION_RULES=(
 (re.compile(r'사학연금\s*(?:가입\s*고객|가입자|가입\s*교직원)|(?:재직\s*교직원|연금\s*수급자)\s*(?:대상|한정|만)'), '사학연금 가입·재직·수급 요건 확인 필요'),
 (re.compile(r'(?:\d\s*순위|[일이삼]\s*순위)\s*[^/\n]{0,60}(?:재학생|청년|지역\s*주민|거주자)'), '재학·지역·연령 우선선발 조건 확인 필요'),
 (re.compile(r'(?:팀당|팀\s*구성|팀원\s*수|팀\s*인원)\s*[:：]?\s*(?:[2-9]|두|세|네)\s*(?:[~～\-]\s*[2-9]\s*)?(?:명|인)(?!\s*(?:이하|이내|미만))'), '최소 팀원 요건 확인 필요'),
)
def conditional_reason(text):
    text=clean_evidence(text)
    for pattern,reason in CONDITION_RULES:
        if pattern.search(text):return reason
    return ''
def restriction_reason(text):
    text=clean_evidence(text)
    if conditional_reason(text):return conditional_reason(text)
    if NO_GENERAL.search(text):return '명시된 연령·소속·개인 참가 또는 이수 요건 확인 필요'
    # Generic portal badges must not override a narrower actual eligibility sentence.
    for section in text.split(' / '):
        s=section.strip()
        if STUDENT.search(s) and not GENERAL.search(s) and re.search(r'누구나|개인\s*또는|개인\s*참가|참가\s*가능|지원\s*가능',s):
            if not re.search(r'만\s*14\s*세\s*이상|만\s*19\s*세\s*이상',s):return '학생 중심 참가 자격 — 일반인 허용 근거 없음'
    return ''
def item_restriction(row):
    if row.get('scope')=='global':return ''
    details=row.get('notice_details') or {}
    return restriction_reason(row.get('eligibility','')) or restriction_reason(details.get('eligibility',{}).get('text','')) or conditional_reason(details.get('team',{}).get('text',''))
