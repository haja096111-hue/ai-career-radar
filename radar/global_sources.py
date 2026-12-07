"""Official international competition discovery endpoints and bounded live probes."""
from .source_types import Source
GLOBAL=[
 Source('Apart Research','https://apartresearch.com/sprints',r'^/sprints/(?!all/?$|projects/)[a-z0-9-]+/?$',max_details=6,known_limit=3,global_kind='apart',group='글로벌·연구기관',seed_links=(('https://apartresearch.com/sprints/agent-attribution-2026','Agent Attribution Hackathon'),)),
 Source('Devpost AI','https://devpost.com/c/artificial-intelligence',r'^/$',max_pages=1,max_details=14,known_limit=8,global_kind='devpost',group='글로벌·기업 해커톤',seed_links=(
 ('https://cognizant-agenticweb.devpost.com/','Open Agentic Web Challenge'),
 ('https://twilio.devpost.com/','Twilio Voice AI Hackathon'),
 ('https://kiroween.devpost.com/','Kiroween 2026'),
 ('https://learn-specs.devpost.com/','Learn AR with SPECS'),
 ('https://codegeist2026.devpost.com/','Codegeist 2026'),
 ('https://relate.devpost.com/','Relate by Neo4j Hackathon'),
 ('https://aws-agentic-msp.devpost.com/','AWS MSP AI Hackathon'),
 ('https://ugreenhackathon.devpost.com/','UGREEN Hackathon 2026 on AI NAS'),
 ('https://ai-openbuild.devpost.com/','AI OpenBuild'),
 ('https://frontier26.devpost.com/','FRONTIER//26'),
 ('https://zyrelyx-global-ai-hackathon.devpost.com/','Zyrelyx Global AI Hackathon'),
 )),
 Source('DrivenData','https://www.drivendata.org/competitions/',r'^/competitions/\d+/[^/]+/?$',max_details=8,known_limit=4,global_kind='driven',group='글로벌·데이터 경진대회'),
 Source('AIcrowd','https://www.aicrowd.com/challenges',r'^/challenges/[^/]+/?$',max_details=8,known_limit=4,global_kind='aicrowd',group='글로벌·데이터 경진대회'),
 Source('Kaggle','https://www.kaggle.com/competitions',r'^/competitions/[^/]+/?$',max_details=6,known_limit=3,global_kind='generic',group='글로벌·데이터 경진대회',render_js=True,seed_links=(('https://www.kaggle.com/competitions/name-that-llm/','Name That LLM'),)),
 Source('Zindi','https://zindi.world/competitions',r'^/competitions/[^/]+/?,
 Source('Hugging Face Competitions','https://huggingface.co/competitions',r'^/spaces/competitions/[^/]+/?$',max_details=6,known_limit=3,global_kind='generic',group='글로벌·연구기관'),
 Source('EvalAI','https://eval.ai/web/challenges',r'^/web/challenges/challenge-page/\d+(?:/overview)?/?$',max_details=6,known_limit=3,global_kind='generic',group='글로벌·연구기관'),
 Source('NASA Space Apps','https://www.spaceappschallenge.org/',r'^/20\d{2}/?$',max_details=2,known_limit=1,global_kind='generic',group='글로벌·국제기관'),
]
,max_details=6,known_limit=3,global_kind='generic',render_js=True,group='글로벌·데이터 경진대회'),
 Source('Hugging Face Competitions','https://huggingface.co/competitions',r'^/spaces/competitions/[^/]+/?$',max_details=6,known_limit=3,global_kind='generic',group='글로벌·연구기관'),
 Source('EvalAI','https://eval.ai/web/challenges',r'^/web/challenges/challenge-page/\d+(?:/overview)?/?$',max_details=6,known_limit=3,global_kind='generic',group='글로벌·연구기관'),
 Source('NASA Space Apps','https://www.spaceappschallenge.org/',r'^/20\d{2}/?$',max_details=2,known_limit=1,global_kind='generic',group='글로벌·국제기관'),
]
