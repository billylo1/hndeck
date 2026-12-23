# HN Deck Deployment

Production runs on host `fu1` as a systemd-managed Flask app backed by CSV files refreshed on a cron schedule. It is not deployed on GCP Cloud Run (`billylo-ca`).

## Production Configuration (`fu1`)

- **App path:** `/home/billylo/python/hndeck`
- **Git remote:** `origin` (`https://github.com/billylo1/hndeck.git`, branch `master`)
- **Python venv:** `/home/billylo/python/hndeck/bin/python3` (installed directly in the repo directory)
- **Listen address:** `0.0.0.0:5000`
- **Auto-refresh:** Browser reloads every 10 minutes (`PAGE_REFRESH_SECONDS = 10 * 60` in `app.py`), deferred while the user is actively moving/scrolling.

### systemd Service

File: `/etc/systemd/system/hndeck.service`

```ini
[Unit]
Description=HNDeck Flask Web App
After=network.target

[Service]
Type=simple
User=billylo
WorkingDirectory=/home/billylo/python/hndeck
ExecStart=/home/billylo/python/hndeck/bin/python3 /home/billylo/python/hndeck/app.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### Cron Jobs (`billylo` user crontab)

```cron
*/5 * * * * cd /home/billylo/python/hndeck && /home/billylo/python/hndeck/bin/python3 fetch_data.py > /tmp/hndeck-fetch.log 2>&1
0 4 * * * find /home/billylo/python/hndeck/static/assets -type f -mtime +7 -delete
```

## Feeds & Data Files

`fetch_data.py` writes one CSV per column under `data/` (30 items each):

| Column | CSV | Source |
| :--- | :--- | :--- |
| Active | `data/active.csv` | Story IDs scraped from `https://news.ycombinator.com/active`, items via HN Firebase API |
| New | `data/new.csv` | `https://hacker-news.firebaseio.com/v0/newstories.json` |
| Ask HN | `data/ask.csv` | `https://hacker-news.firebaseio.com/v0/askstories.json` |
| Show HN | `data/show.csv` | `https://hacker-news.firebaseio.com/v0/showstories.json` |
| Interesting | `data/pool.csv` | Story IDs scraped from `https://news.ycombinator.com/pool`, items via HN Firebase API |

> Note: The HN Firebase API does not expose `activestories.json` or `poolstories.json` (returns HTTP `401`), so `fetch_html_story_ids()` parses the story IDs from the HN HTML pages before hydrating each item via `/v0/item/{id}.json`.

## Deploy Steps

1. **Test and commit locally:**
   ```bash
   ./venv/bin/python3 fetch_data.py
   git add <files>
   git commit -m "<message>"
   git push origin master
   ```
   If `requirements.txt` changed, also install the updated packages in the venv on `fu1`.

2. **Pull, refresh data, and restart on `fu1`:**
   ```bash
   ssh fu1 'cd ~/python/hndeck \
     && git pull --ff-only origin master \
     && /home/billylo/python/hndeck/bin/python3 fetch_data.py > /tmp/hndeck-fetch.log 2>&1 \
     && sudo systemctl restart hndeck.service'
   ```

3. **Verify:**
   ```bash
   ssh fu1 'systemctl is-active hndeck.service \
     && curl -sS -o /tmp/hndeck_page.html -w "http_status=%{http_code}\n" http://127.0.0.1:5000/ \
     && grep -o "<h1 class=\"col-header\">[^<]*</h1>" /tmp/hndeck_page.html \
     && rm -f /tmp/hndeck_page.html'
   ```
   Expected: `active`, `http_status=200`, and the 5 headers (`Active`, `New`, `Ask HN`, `Show HN`, `Interesting`).

## Useful Diagnostics

- **Service status/logs:**
  ```bash
  ssh fu1 'sudo systemctl status hndeck.service'
  ssh fu1 'sudo journalctl -u hndeck.service -n 50 --no-pager'
  ```
- **Latest fetch log:**
  ```bash
  ssh fu1 'tail -n 30 /tmp/hndeck-fetch.log'
  ```
- **Data timestamps:**
  ```bash
  ssh fu1 'ls -lh ~/python/hndeck/data/'
  ```
