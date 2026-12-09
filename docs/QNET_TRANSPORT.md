# Legacy Q-Net transport recovery

Production run 48425738889: 15 APIs responded; four legacy Q-Net services (03,13,14,15) timed out on the same host. The public API documentation lists HTTP URLs, which are not safe for transmitting credentials; retain HTTPS and do not invent replacement endpoints.

This isolated patch retries a timeout once (15s then 25s) only on the four affected HTTPS services, classifies direct socket timeouts consistently, and never retries HTTP authentication errors. No changes to catalog, secret names, provider URLs, successful-source request policy, or publication criteria. Live preflight must show real authenticated responses before merge. If the endpoint remains unavailable, investigate an officially documented HTTPS replacement or provider support; reference data is not a confirmed recruitment notice.
