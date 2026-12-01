# MoonDark
Family command center

## Run the LAN service

MoonDark serves a read-only status page for an existing PostgreSQL database and Hermes gateway. Use Python 3.10 or later. From this checkout:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp deploy/moondark.env.example .env
chmod 600 .env
```

Edit `.env` for your machine. Set `DATABASE_URL` to a PostgreSQL connection URI (percent-encode special characters in credentials). Set `HERMES_BASE_URL` to the API for the dedicated `moondark` profile, including `/v1`. For a multiplexed gateway this may be `http://127.0.0.1:8642/p/moondark/v1`. Set `HERMES_API_KEY` if the gateway requires a bearer token. Quote values containing shell metacharacters when sourcing the file.

```sh
set -a
. ./.env
set +a
.venv/bin/python moondark.py
```

Open `http://<machine-LAN-IP>:8787/` from another device on your trusted LAN. Allow inbound TCP on that port from your LAN if your host firewall requires it. The default bind address is `0.0.0.0`. Set `MOONDARK_HOST` to a specific interface and `MOONDARK_PORT` to change the port. The status page is unauthenticated.

### Run on boot with Linux systemd

Place the source at `/opt/moondark` and create the virtual environment **at that location** using the first two commands above. The service uses a dynamic account that needs read and execute access to the app and virtual environment. Keep credentials in the root-owned environment file. On first install:

```sh
sudo install -m 600 .env /etc/moondark.env
sudo install -m 644 deploy/moondark.service /etc/systemd/system/moondark.service
sudo systemctl daemon-reload
sudo systemctl enable --now moondark
```

Check `systemctl status moondark` or `journalctl -u moondark`. Restart the service after editing `/etc/moondark.env`.

### Health checks

- `GET /health/live` returns HTTP 200 while the app is serving.
- `GET /health/ready` returns HTTP 200 when PostgreSQL answers an authenticated `SELECT 1` and Hermes serves its model list. It returns HTTP 503 with a per-service hint while either check is pending or failing.
- Each dependency is checked at startup and again ten seconds after its previous check finishes. The status page stays available during outages and refreshes every fifteen seconds.

## Planned family features
* Local Postgres database for all data
* Shared calendar
* ToDo lists / chores
* Chore assignment and claiming
* Use local Hermes agent- dedicated `moondark` profile
* Use local home-assistant?
* Interfaces
  * fun & engaging (all ages)
  * PWA webapp
  * wall-mount TV/touchscreen/desktop app
* Google Oauth login
  * admin whitelists accounts either prior or after a requested login
* Marauder's map
  * map of one or more houses and surrounding areas
  * member's location
  * control connected devices
* grocery list(s)
* MoonDark presents as the character "Julian" to users
  * app gives a chat interface to Julian (text & voice)
 
