"""Public policy metadata only, never applicant data or raw provider text.
Structured conditions are screening hints; never a final eligibility decision.
"""
import re,datetime as dt
from .official_collect import sensitive
FIELDS={'jobCd':('00130',10),'schoolCd':('00490',10)}
def code_list(value,prefix,max_code):
    if not isinstance(value,str) or sensitive(value):return []
    parts=[x.strip() for x in value.split(',')]
    if not parts or not all(re.fullmatch(prefix+r'\d{2}',x) and 1<=int(x[-2:])<=max_code for x in parts):return []
    return sorted(set(parts))
def age(value):
    if type(value) is int:return value if 0<=value<=120 else None
    if isinstance(value,str) and re.fullmatch(r'\d{1,3}',value) and not sensitive(value):
        n=int(value);return n if 0<=n<=120 else None
    return None
def day(s):
    if not isinstance(s,str) or not re.fullmatch(r'20\d{6}',s):return ''
    try:return dt.date(int(s[:4]),int(s[4:6]),int(s[6:])).isoformat()
    except ValueError:return ''
def conditions(row):
    out={}
    if row.get('sprtTrgtAgeLmtYn')=='Y':
        lo,hi=age(row.get('sprtTrgtMinAge')),age(row.get('sprtTrgtMaxAge'))
        if lo is not None and hi is not None and 0<lo<=hi:out['age']=[lo,hi]
    elif row.get('sprtTrgtAgeLmtYn')=='N':out['age_unrestricted']=True
    for key,(prefix,n) in FIELDS.items():
        val=code_list(row.get(key),prefix,n)
        if val and (prefix+'10' not in val or len(val)==1):out[key]=val
    # Regional codes are hints only: residence/work location and district
    # exceptions require the actual notice. Never infer national from missing.
    zipcd=row.get('zipCd')
    if isinstance(zipcd,str) and not sensitive(zipcd):
        vals=[x.strip() for x in zipcd.split(',')]
        if vals and len(vals)<=250 and all(re.fullmatch(r'\d{5}',x) for x in vals):out['regions']=sorted(set(vals))
    period=row.get('aplyPrdSeCd')
    if period=='0057003':out['period']='closed'
    elif period=='0057002':out['period']='rolling'
    elif period=='0057001':
        raw=row.get('aplyYmd')
        m=re.fullmatch(r'\s*(20\d{6})\s*~\s*(20\d{6})\s*',raw) if isinstance(raw,str) and not sensitive(raw) else None
        if m:
            a,b=map(day,m.groups())
            if a and b and a<=b:out.update(period='dated',start=a,end=b)
    # No raw free text, names or contact fields in a public snapshot.
    out['extra_review']=True
    return out
def valid_conditions(value):
    if not isinstance(value,dict) or set(value)-{'age','age_unrestricted','jobCd','schoolCd','regions','period','start','end','extra_review'}:return False
    if value.get('extra_review') is not True:return False
    if 'age' in value and (not isinstance(value['age'],list) or len(value['age'])!=2 or not all(type(x)is int for x in value['age']) or not 0<value['age'][0]<=value['age'][1]<=120):return False
    if 'age_unrestricted' in value and (value['age_unrestricted'] is not True or 'age' in value):return False
    for k,(p,n) in FIELDS.items():
        if k in value and (not isinstance(value[k],list) or not all(isinstance(x,str) for x in value[k]) or code_list(','.join(value[k]),p,n)!=value[k] or (p+'10' in value[k] and len(value[k])!=1)):return False
    if 'regions' in value and (not isinstance(value['regions'],list) or not 1<=len(value['regions'])<=250 or not all(isinstance(x,str) and re.fullmatch(r'\d{5}',x) for x in value['regions'])):return False
    if 'period' in value and value['period'] not in ('closed','rolling','dated'):return False
    if value.get('period')=='dated':
        a,b=value.get('start'),value.get('end')
        if not isinstance(a,str) or not isinstance(b,str) or day(a.replace('-',''))!=a or day(b.replace('-',''))!=b or a>b:return False
    elif 'start' in value or 'end' in value:return False
    return True
