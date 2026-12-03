"""Apart Research official sprint FAQ adapter: exact cutoff, date-only event start."""
import datetime as dt,re
from .global_parser import clean,AI,to_kst
from .parser import ident

def inspect_apart(page,title,source,url,today):
    body=clean(' '.join(page.lines()))
    if 'hackathon' not in title.lower() and 'sprint' not in title.lower():return None,'행사 제목 미확인'
    if re.search(r'this sprint has ended|this (?:hackathon|event) (?:has been|is) cancelled',body[:2000],re.I):return None,'종료·취소 표시'
    if not AI.search(body) or not re.search(r'\bsubmit\b.{0,180}\bresearch report\b',body,re.I):return None,'AI 연구 제출물 근거 부족'
    solo=re.search(r'\b(?:work solo|solo is fine|enter solo or as a team)\b',body,re.I)
    global_scope=re.search(r'\b(?:open globally|open worldwide|open to (?:participants from )?any country)\b',body,re.I)
    online=re.search(r'\b(?:all talks, collaboration, and submissions happen online|runs online|happen online through Discord and Zoom)\b',body,re.I)
    if not solo or not global_scope or not online:return None,'글로벌 개인·온라인 참가 근거 부족'
    if re.search(r'\b(?:students only|must be a student|in-person attendance is mandatory|must attend in person|excluding South Korea|excluding the Republic of Korea)\b',body,re.I):return None,'소속·학생·팀 또는 현장 참가 제한'
    start=re.search(r'\bStarts\s+([A-Za-z]{3,9}\s+\d{1,2},\s+20\d{2})',body,re.I)
    if not start:return None,'행사 시작일 미확인'
    try:
        day=None
        for fmt in ('%b %d, %Y','%B %d, %Y'):
            try:day=dt.datetime.strptime(start[1],fmt).date();break
            except ValueError:pass
        if day is None:raise ValueError()
        end=re.search(r'\b(?:Submissions close|Submissions are due(?: end of day)?)\s+(?:on\s+)?(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s+([A-Za-z]{3,9}\s+\d{1,2})(?:,\s*(20\d{2}))?,?\s+at\s+(\d{1,2}:\d{2}\s*[AP]M)\s+(Anywhere on Earth|AoE)',body,re.I)
        if not end:return None,'제출 마감 시간대 미확인'
        year=int(end[2] or day.year)
        original=f'{end[1]}, {year} {end[3]} {end[4]}'
        deadline=to_kst(original)
        if not 0<=(deadline.date()-day).days<=10 or deadline.date().isoformat()<today:return None,'마감 경과 또는 기간 불일치'
    except ValueError:return None,'행사 날짜 해석 실패'
    return dict(id=ident(title),title=title,source=source,url=url,start=day.isoformat(),deadline=deadline.date().isoformat(),start_precision='date',category='해커톤',eligibility='공식 FAQ에서 전 세계 개인 참가 및 원격 제출 허용 확인. 세부 조건은 공식 페이지 확인.',region='해외·온라인',verified=True,description='AI 연구 보고서 제출 및 심사. 시작일은 행사 날짜이며 시작 시각은 미확인.',prize='',scope='global',online=True,korean_eligibility='supported_by_rules',eligibility_evidence=solo[0]+'; '+global_scope[0],online_evidence=online[0],ai_evidence='AI 연구 보고서 제출',application_evidence=start[0]+'; '+end[0],deadline_original=original,deadline_at=deadline.isoformat(),rules_url=url,verification_method='automatic'), ''
