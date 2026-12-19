| Container | Symptom | Evidence | Root cause | Fix |
|---|---|---|---|---|
| nw-report | Healthy status but HTTP 503 on `/` | `REDIS_HOST=redis-db`; `nslookup redis-db` NXDOMAIN | Wrong Redis hostname | Set `REDIS_HOST=redis` |
| nw-batch | Exited (137), empty logs | `exit=137 oom=true` | 32 MB limit too low for ~100 MB payload | Raise memory limit to `256m` |
| nw-admin | Stuck in `Created` | Bind for `127.0.0.1:8080` failed | Port conflict with `proxy` | Publish on `127.0.0.1:8082:8000` |
| nw-worker | Stuck in `Created`, exit 127 | `exec: "gunicron": executable file not found` | Typo in command override | Remove broken `gunicron` override |
