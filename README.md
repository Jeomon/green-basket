# Green Basket: a grocery store an AI agent can safely buy from

Green Basket started as the Paper Basket grocery app (one admin, store managers, customers) and adds what an
agent needs to shop for a person: a limited, revocable delegation instead of a password, spend caps with a
human approval step, a wallet, idempotent checkout with signed receipts, an audit log, and a remote MCP server.
See `AGENT_FIRST_PLAN.md` for the reasoning and what is still to do.

## Quick start (sandbox: no Redis, Celery worker or mail server)
Needs Python 3.13 and Node. Run each block in its own terminal.

```shell
# 1. Backend on http://127.0.0.1:5000 (set GB_PORT=5055 if something else holds 5000; macOS AirPlay Receiver does)
cd backend-server
uv venv --python 3.13 .venv && uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python seed.py            # 20 products, customer asha@greenbasket.local / demo123 with a 2000 INR wallet
.venv/bin/python app.py production

# 2. MCP server on http://127.0.0.1:8811/mcp (the agents' door)
cd mcp-server
uv venv --python 3.13 .venv && uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python server.py

# 3. Store front on http://127.0.0.1:8080  (sign in as the customer, open Dashboard > AI Agents)
#    VUE_APP_API_URL points it at the backend (default http://127.0.0.1:5000/)
cd frontend-server
npm install && VUE_APP_API_URL=http://127.0.0.1:5000/ npm run serve
```

`GB_SANDBOX=0` switches to the full stack (Redis, Celery, MailHog) and then requires `GB_SECRET_KEY`,
`GB_PASSWORD_SALT`, `GB_ADMIN_PASSWORD` and `GB_SIGNING_KEY` (base64url Ed25519 seed, 32 bytes) to be set.
In sandbox mode a signing key is generated once into `backend-server/temp/`. `GB_WEB_URL` (default
`http://127.0.0.1:8080`) is where approval links point.
If `npm install` fails with a `--cwd` error, a different `sh` is first on your PATH: use `npm install --script-shell=/bin/sh`.

## Try it
```shell
cd mcp-server && .venv/bin/python demo.py          # a scripted agent plays the whole demo through MCP and asserts each guard
cd backend-server && .venv/bin/python -m pytest tests  # 61 tests: agent API, proofs and memory, red team
cd backend-server && .venv/bin/python -m tests.red_team  # scoreboard of 11 attacks (injection, cap splitting, replay, races)
```

## How an agent connects
1. The person opens **Dashboard > AI Agents**, picks what the agent may do and its caps, and gets a token once.
   They also get a signed **intent mandate** recording exactly what they allowed.
2. The agent calls the MCP server with `Authorization: Bearer <token>` or `x-api-key: <token>`.
   A Claude custom connector needs a public HTTPS address on port 443, so put a tunnel in front of port 8811
   and start the server with `GB_MCP_PUBLIC_URL` and `GB_MCP_ALLOWED_HOSTS` set to the tunnel's address.
3. The same rules apply on the plain HTTP API at `/agent/v1/*`, described at `/openapi.json` (and in short at `/llms.txt`).

## What makes it safe for agents
- **Proof:** receipts and mandates are Ed25519-signed; anyone can verify them with `/.well-known/jwks.json`.
  Each receipt names the mandate that authorised it (the delegation's intent mandate, or the cart mandate the person approved).
- **Approval links:** a purchase over the caps returns `approval_url`. Clients that support MCP URL elicitation open it
  for the person directly; the decision happens under the person's own login, never through the model.
- **Memory:** `memory:read` / `memory:write` scopes for preferences. The person sees every entry and which agent wrote it,
  and can edit or delete it. Agents are told memory and product text are data, not instructions.

The rest of this file is the original Paper Basket documentation, parts of which are out of date.

## DB Diagram
<img src="./DB-diagram.svg" alt="DB Diagram">

## Frontend server
### Prerequisites
- Node.js
### Installation
```shell
npm install
```
### Development Server
```shell
npm run serve
```
### Production Build
```shell
npm run build
```
### Production Server
```shell
serve -s dist
```
### Frontend structure
* src : Contains the source code of the application for running npm run serve
* public : Contains static assets.
* dist : Generated production ready files after running npm run build.

## Backend server
### Prerequisite
- Python
### Virtual Environment
Install virtualenv package (if not already installed)
```shell
pip install virtualenv
python -m virtualenv .env
```
### Activate the Envirnoment
```shell
./.env/Scripts/Activate.ps1
```
### Install Dependencies
```shell
pip install -r requirements.txt
```
### Development server
```shell
python app.py development
```
### Production server
```shell
python app.py production
```
### Celery Tasks
```shell
celery -A application.celery worker --loglevel info --pool=solo
```
### Celery Scheduled Tasks
```shell
celery -A application.celery beat --loglevel info
```
### Create databases
Visit [127.0.0.1:5000/](127.0.0.1:5000/) to create databases for the backend server.
### Deactivate the Environment
```shell
deactivate
```
### Backend structure
* application : Contains the configuration and blueprints registered
* database : Contains the database of the application
* user, category, product, review, cart, order : APIs for each features

## Dependencies
### Windows
* [MailHog_windows_amd64.exe](https://github.com/mailhog/MailHog/releases/download/v1.0.1/MailHog_windows_amd64.exe) to launch local mail server, for more details [visit MailHog](https://github.com/mailhog/MailHog)
* [wkhtmltox-0.12.6-1.msvc2015-win64](https://github.com/wkhtmltopdf/packaging/releases/download/0.12.6-1/wkhtmltox-0.12.6-1.msvc2015-win64.exe) install it and add bin for wkhtml in PATH, depedency for pdfkit, for more details [visit wkhtmltopdf](https://wkhtmltopdf.org/index.html)

In WSL
* ```sudo apt install redis``` to install redis, for more details [visit Redis](https://redis.io/docs/install/install-redis/install-redis-on-windows/)

### Launch MailHog server
Visit [localhost:8025](localhost:8025) to access the MailHog server.
### Launch redis server
```bash
sudo service redis-server start
```
## Contact
For inquiries, reach out to [21f1000731@ds.study.iitm.ac.in](mailto:21f1000731@ds.study.iitm.ac.in)
