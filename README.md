# Green Basket: a grocery store an AI agent can safely buy from

Green Basket started as the Paper Basket grocery app (one admin, store managers, customers) and adds what an
agent needs to shop for a person: a limited, revocable delegation instead of a password, spend caps with a
human approval step, a wallet, idempotent checkout with signed receipts, an audit log, and a remote MCP server.
See `AGENT_FIRST_PLAN.md` for the reasoning and what is still to do.

## Demo
[![Green Basket demo video, 2:58](docs/video-thumbnail.png)](docs/green-basket-presentation.mp4)

<!-- To play the video inline on GitHub: edit this file on github.com, drag docs/green-basket-presentation.mp4
     onto this line, and commit. GitHub replaces it with a player. -->

A 3-minute walkthrough (with subtitles: [`.srt`](docs/green-basket-presentation.srt)): Asha gives an agent capped
access, real Claude shops through the store's MCP connector, a purchase over the limit waits for her approval, and
she revokes access and reads the activity log.

Slides: [PDF](docs/Green-Basket-Gradient-AI-Labs.pdf) · [PowerPoint](docs/Green-Basket-Gradient-AI-Labs.pptx)

**Team: Gradient AI Labs**: Jeomon George, Maria Paul T, Mohammed Rishal C, Rasia Naseem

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
In sandbox mode a signing key is generated once into `backend-server/temp/`.
If `npm install` fails with a `--cwd` error, a different `sh` is first on your PATH: use `npm install --script-shell=/bin/sh`.

| Setting | Default | What it is |
|---|---|---|
| `GB_PUBLIC_URL` | `http://127.0.0.1:<GB_PORT>` | The API's public address; the OAuth issuer |
| `GB_WEB_URL` | `http://127.0.0.1:8080` | The web app; approval links and the OAuth consent page |
| `GB_MCP_PUBLIC_URL` | `http://127.0.0.1:8811` | The MCP server (set the same value for the backend and the MCP server) |
| `GB_ISSUER_URL` (MCP server) | `GB_API_URL` | Must equal the backend's `GB_PUBLIC_URL` |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` | unset | Razorpay keys (`rzp_test_…` for test mode). Unset in sandbox: top-ups credit directly |
| `RAZORPAY_WEBHOOK_SECRET` | unset | Webhook secret; point a Razorpay webhook (`payment.captured`) at `/payments/razorpay/webhook` |

## Try it
```shell
cd mcp-server && .venv/bin/python demo.py          # a scripted agent plays the whole demo through MCP and asserts each guard
cd backend-server && .venv/bin/python -m pytest tests  # 88 tests: agent API, proofs, memory, payments, OAuth, red team
cd backend-server && .venv/bin/python -m tests.red_team  # scoreboard of 11 attacks (injection, cap splitting, replay, races)
```

### Try it with Claude
`presentation/chat` is a small chat page where Claude shops for Asha through the MCP server, with a capped
delegation it gets on first use (₹500 per order, ₹600 in total). Tool calls, the basket, receipts and approval
requests show as cards, beside a panel with Claude's limits. It needs the backend and MCP server running, and
Claude credentials: run `ant auth login`, or set `ANTHROPIC_API_KEY` in the shell that starts it (never commit it).
```shell
cd presentation/chat
uv venv --python 3.13 .venv && uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python server.py          # http://127.0.0.1:8090
```
Try "Buy 1.5 kg tomatoes and 2 litres of milk", then "Get me 15 kg of tomatoes": the second is over the
per-order cap, so checkout waits for approval on **Dashboard > AI Agents**.

### Rebuilding the video
`presentation/script.md` has the narration. With a freshly seeded backend and the servers above running,
`presentation/record2.py` records the footage, `sfx_times.py` finds the moments for the sound effects, and
`assemble.py <ffmpeg>` cuts it to the voiceover and adds subtitles and music into `docs/`. The voiceover, music and
sound effects (in `presentation/build/`, not committed) were made with ElevenLabs.

## How an agent connects
- **Sign in (OAuth):** add the MCP address as a custom connector and click "Sign in". Green Basket shows its consent page:
  the person picks what the agent may do, its spend caps and how long access lasts. The connector gets an access token
  (1 hour, bound to this MCP server) and a refresh token (rotated on use). It is an ordinary delegation: same caps,
  audit log and "Revoke access".
- **Token:** the person opens **Dashboard > AI Agents**, creates access and gives the agent the token
  (`Authorization: Bearer <token>` or `x-api-key: <token>`, for connectors with a fixed header).
- Either way the person gets a signed **intent mandate** recording exactly what they allowed.
- A Claude custom connector needs public HTTPS on port 443: put a tunnel in front of port 8811 (MCP) and of the API, and
  set `GB_MCP_PUBLIC_URL`, `GB_MCP_ALLOWED_HOSTS`, `GB_PUBLIC_URL` and `GB_WEB_URL` to the public addresses.
- The same rules apply on the plain HTTP API at `/agent/v1/*`, described at `/openapi.json` (and in short at `/llms.txt`).

## What makes it safe for agents
- **Proof:** receipts and mandates are Ed25519-signed; anyone can verify them with `/.well-known/jwks.json`.
  Each receipt names the mandate that authorised it (the delegation's intent mandate, or the cart mandate the person approved).
- **Approval links:** a purchase over the caps returns `approval_url`. Clients that support MCP URL elicitation open it
  for the person directly; the decision happens under the person's own login, never through the model.
- **Basket card (MCP Apps):** chat apps that support MCP Apps show cart, approval and receipt results as a card. Its
  Approve and Reject buttons open the store's approval page; the card itself can only display and re-check.
- **Payments:** the wallet is funded through Razorpay Checkout. The wallet is credited only after Razorpay's signature
  (checkout callback or webhook) is verified, once, for the amount the store recorded. Agents only spend the wallet.
- **Memory:** `memory:read` / `memory:write` scopes for preferences. The person sees every entry and which agent wrote it,
  and can edit or delete it. Agents are told memory and product text are data, not instructions.
- **Agent in the browser (WebMCP):** on the AI Agents page the person can let the browser's built-in agent shop in that
  tab. The page registers the shopping tools with `document.modelContext`; they run under the tab agent's own capped
  delegation, never the person's login. Needs Chrome 149 (origin trial or `chrome://flags/#enable-webmcp-testing`) or Edge 150.
- **Quantities:** products sold per Kg or Litre take quarter steps (0.25); everything else whole units.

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
