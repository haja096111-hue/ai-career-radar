# Legacy Q-Net transport recovery

Production run 48425738889: 15 APIs responded; four legacy Q-Net services (03,13,14,15) timed out on the same host. The public API documentation lists HTTP URLs, which are not safe for transmitting credentials; retain HTTPS and do not invent replacement endpoints.

This isolated patch retries a timeout once (15s then 25s) only on the four affected HTTPS services, classifies direct socket timeouts consistently, and never retries HTTP authentication errors. No changes to catalog, secret names, provider URLs, successful-source request policy, or publication criteria. Live preflight must show real authenticated responses before merge. If the endpoint remains unavailable, investigate an officially documented HTTPS replacement or provider support; reference data is not a confirmed recruitment notice.

2026-12-10: legacy DNS succeeds but TCP/TLS times out. c.q-net.or.kr succeeds through TLS 1.3 and HTTP 200; its process-evaluation API is not equivalent. Public annual plan and subject schedule pages are verified reference candidates (no credentials, no new qualification rows). Official URLs: https://www.q-net.or.kr/man004.do?ARTL_SEQ=5283125&BOARD_ID=Q001&gSite=Q&id=man00402&notiType=10 and https://www.q-net.or.kr/crf005.do?id=crf00503s02&jmCd=2101 . Do not label legacy API as restored.
