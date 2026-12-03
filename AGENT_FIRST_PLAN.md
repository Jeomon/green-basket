# Green Basket for Agents: Hackathon Plan

## Problem statement

> **Software built for agents.** The internet was built for people: forms, buttons, logins, CAPTCHAs, checkout pages. Agents are now becoming users of software too, and almost nothing is built for them. They break on interfaces designed for eyes and hands, they cannot prove who they act for, and they have no safe way to pay, sign or remember. We want the tools that make agents first-class users: interfaces, identity, permissions, payments, memory, sandboxes and testing built for agents rather than people. The companies that build the roads for agents will matter as much as the agents themselves.

## Pitch

**Green Basket is a grocery store an agent can safely buy from on a person's behalf.**

A person delegates a scoped, capped, revocable credential to an agent. The agent discovers the store through a clean API and a **remote MCP server** (a Claude custom connector), fills a cart, and pays within its budget. Anything over the budget needs the person's approval. Every action is logged and visible to the person. The same store also exposes **WebMCP** tools in the browser, so an agent working inside the person's signed-in page has a second, in-page way in.

Demo moment: an LLM agent is told "reorder my usual groceries under ₹500". It succeeds. Then it is told to go over budget and is blocked.

---

## What the starting project (Paper Basket) is today

Source: `Jeomon/Paper-Basket` on GitHub, copied to `~/Desktop/green-basket` with a fresh git history.

- **Backend** (`backend-server/`): Flask 2.3, Flask-Security-Too (token auth), SQLAlchemy over three SQLite files (`account`, `product`, `order`), Celery + Redis for scheduled and background jobs, Flask-Mail (MailHog) for email, Flask-Caching (Redis).
- **Frontend** (`frontend-server/`): Vue app with separate dashboards for each role.
- **Roles**: `Admin` (one seeded account), `Manager`, `Customer`.
  - Admin approves managers and category requests, and manages categories.
  - Manager adds and edits products and requests category changes.
  - Customer browses, carts, orders, reviews.
- **Feature APIs** (blueprints): `user`, `category`, `product`, `cart`, `order`, `review`.
- **Background jobs** (`application/tasks.py`): signup and reset emails, a daily customer reminder, a monthly PDF report, manager trend graphs and CSV.

### Endpoints an agent would care about

| Purpose | Endpoint | File |
|---|---|---|
| Sign in (returns token) | `POST /user/<role>/signin` | `user/routes.py` |
| Sign up | `POST /user/<role>/signup` | `user/routes.py` |
| List all products | `GET /product/all` | `product/routes.py` |
| One product | `GET /product/<id>` | `product/routes.py` |
| Cart contents | `GET /cart/products` | `cart/routes.py` |
| Add to cart | `POST /cart/add` | `cart/routes.py` |
| Remove from cart | `DELETE /cart/delete/<id>` | `cart/routes.py` |
| Place order | `DELETE /cart/order` | `cart/routes.py` |
| Order history | `GET /orders/all` | `order/routes.py` |
| Reviews | `GET /review/...`, `POST /review/add` | `review/routes.py` |

---

## Where it fails agents (gap analysis)

| Area from the problem statement | Gap in the current code |
|---|---|
| **Identity** | One token per human, issued at signin. The server cannot tell a person from an agent, and an agent needs the person's password to get a token. |
| **Permissions** | Whole roles only (`@roles_required('Customer')`). A Customer token can place any order of any size. |
| **Payments** | `place_order` writes `Order` rows and decrements inventory. There is no payment, spend limit, approval step or receipt. |
| **Human-only steps** | Customer signup needs an emailed confirmation link. Manager signup needs admin approval in the UI. |
| **Interface** | Errors come back as HTTP 200 with `{'message': ..., 'added': False}`. The 401/403/404 handlers in `application/__init__.py` return JSON without setting the status code. An agent cannot reliably tell success from failure. |
| **Discovery** | No OpenAPI spec, no tool manifest, no MCP server. `GET /product/all` returns every product with all its reviews in one response, with no filtering or pagination. |
| **Safety** | No stock check before decrementing inventory, so it can go negative. No idempotency key, so a retried order is placed twice. Cart and product live in different SQLite files, so a single commit cannot make an order atomic. `POST /review/sentiment` has no auth. |
| **Memory** | Nothing persists an agent's knowledge of a customer: preferences, diet, usual basket. |
| **Audit** | No record of who or what did what. |
| **Testing** | No sandbox mode and no agent-level tests. The app needs Redis, Celery and MailHog running, which makes it fragile in a demo. |

---

## Proposed features

Priority order. 1 to 4 plus 6 are the core for the demo. Feature 3 includes the remote MCP server, which is the main agent door. Feature 8 (WebMCP) is an optional second door.

### 1. Agent identity and delegation
- A person (Customer) creates a **delegation**: agent name, allowed scopes, spend cap, expiry.
- The delegation yields an **agent token**, separate from the human's token. The agent never sees the password.
- Every request made with it is tagged "agent X acting for user Y".
- The person can list and **revoke** delegations at any time.
- Possible approach: new `agent` blueprint plus `Delegation` and `AgentToken` models. Store only a hash of the token.

### 2. Fine-grained permissions
- Scopes such as `catalog:read`, `cart:write`, `order:place`, `memory:read`, `memory:write`.
- A per-delegation spend cap (per order and total).
- Above the cap, checkout does not fail silently. It returns `approval_required` and creates a pending approval the human can accept or reject.
- Possible approach: a decorator like `@agent_scope('order:place')` alongside the existing `@auth_token_required`.

### 3. Agent-native interface
- Correct HTTP status codes and a single structured error shape (`code`, `message`, `retryable`, `hint`).
- Filtered, paginated product search (`q`, `category`, `max_price`, `vegetarian`, `limit`, `cursor`) that returns compact items without embedded reviews.
- An **OpenAPI** spec served at `/openapi.json`.
- A **remote MCP server** (Streamable HTTP, OAuth 2.1 resource server) exposing tools such as `search_products`, `get_product`, `view_cart`, `add_to_cart`, `checkout`, `get_budget`, `list_orders`. It is what a Claude **custom connector** points at, so it must be served over public HTTPS on port 443 (a tunnel such as Cloudflare Tunnel or ngrok for the hackathon). Details in the research section at the end.
- OAuth: publish Protected Resource Metadata (RFC 9728), answer 401 with `WWW-Authenticate: Bearer resource_metadata="..."`, and reject tokens whose audience is not this server. The access token is the delegation token from feature 1, and its scopes are the scopes from feature 2. A 403 `insufficient_scope` is the answer to an out-of-scope tool call.
- Tools return structured results and structured errors (feature 3's error shape), and `checkout` returns `approval_required` instead of failing when the cap is exceeded.

### 4. Safe payments
- A mock **wallet** or payment rail with a balance per person.
- **Idempotency keys** on checkout so retries never double-charge.
- Checkout validates stock and budget **before** writing anything, and reserves stock so inventory cannot go negative.
- A signed **receipt** (HMAC) returned with each order that an agent can store as proof.

### 5. Memory (stretch)
- Per-customer preferences: diet, disliked items, brands, usual basket.
- Readable and writable by an agent only with `memory:*` scopes. The person can view and delete entries.

### 6. Audit log
- Append-only log of agent actions: time, agent, user, action, result, amount.
- A page in the Vue app where the person sees what each agent did and can revoke it.

### 7. Sandbox and testing (stretch)
- Sandbox mode with fake money and seeded products, running without Redis, Celery or MailHog (in-process cache, console mail).
- A small agent test harness that shops end to end and asserts the limits hold: over-cap is blocked, replayed idempotency key charges once, revoked token is rejected, out-of-scope call returns 403.

### 8. WebMCP in the Vue store (optional second door)
- Register the same shopping tools in the page with `document.modelContext.registerTool({ name, description, inputSchema, execute })` from the existing store code (`frontend-server/src/store/index.js`), so a browser agent acts inside the person's signed-in session and the cart visibly updates.
- Guard it: feature-detect `document.modelContext` (or load `@w3c/webmcp-polyfill` for testing), and have each `execute` call the same server endpoints so the delegation, scope and spend-cap checks still run server-side. The page session must not become a way around the cap.
- Needs Chrome 149 with the origin trial or `about:flags#enable-webmcp-testing`. Edge 150 has an origin trial. ChatGPT Desktop supports it. Firefox and Safari do not yet.
- It is not remote MCP and not a connector: there is no server endpoint. It complements the remote MCP server and does not replace it.

---

## Suggested build order

1. Fix the foundations: real status codes and structured errors, stock check, idempotency key on checkout, auth on `/review/sentiment`.
2. `Delegation` and agent token models, plus issue/list/revoke endpoints.
3. Scope and cap enforcement on cart and checkout, plus the approval flow.
4. Wallet and receipts.
5. Audit log, and an "Agents" page in the Vue app (delegations, approvals, activity).
6. Search endpoint and OpenAPI spec, then the **remote MCP server** (Streamable HTTP, OAuth 2.1 resource server backed by the delegation tokens), then expose it through an HTTPS tunnel on 443.
7. Add it as a custom connector in Claude and test the real transport and auth flow early. Then the demo agent script and the sandbox mode.
8. Stretch: **WebMCP** tools in the Vue store, then memory, then the test harness.
8. Stretch: memory, then the test harness.

## Demo script

1. Person signs in and creates a delegation for "GroceryBot": scopes `catalog:read`, `cart:write`, `order:place`, cap ₹500, expires in 24h.
2. The agent searches, builds a cart and checks out at ₹420. This succeeds, and a receipt comes back.
3. The agent retries the same checkout. The idempotency key returns the same receipt and does not charge twice.
4. The agent tries a ₹900 cart. This returns `approval_required`, and the person approves or rejects it in the UI.
5. The person revokes the delegation. The next agent call is rejected.
6. The audit page shows the whole sequence.
7. Second door (if feature 8 is built): in Chrome with WebMCP enabled, a browser agent on the store page lists the same tools, adds an item and the cart updates on screen. Pushing past the cap in the page is blocked by the same server check.

## Risks and tradeoffs

- **Scope**: the full list is too large for a hackathon. Build 1 to 4 and 6 first. Treat 5 and 7 as stretch.
- **Fragile demo setup**: the backend currently needs Redis, Celery and MailHog. A sandbox mode that runs without them is worth doing early.
- **Multi-database writes**: cart and orders live in one SQLite file and products in another. Stock reservation across the two is not atomic. Consider moving cart, order and stock into one database for the demo.
- **Existing quality issues**: `SECRET_KEY` and `SECURITY_PASSWORD_SALT` are placeholders in `application/configuration.py`, and the seeded admin password is `123`. Fix before showing anything publicly.

## Open decisions

1. Scope: core set (1 to 4 plus audit) or the full list?
2. Remote MCP server in Python (official MCP SDK or hand-rolled), living next to the Flask app, served through a public HTTPS tunnel? Connectors cannot reach `localhost` or non-443 ports.
3. Real payment provider in test mode, or a mock wallet? (Mock is faster and safer for a demo.)
4. Which agent drives the demo: Claude through a custom connector, another LLM client over MCP, or a scripted agent?
5. Build the optional WebMCP door (feature 8)? It depends on a preview feature in Chrome and Edge only, so it should not carry the core demo.
6. OAuth for the MCP server: hand-roll it on top of the delegation tokens, or use the SDK's auth support?

---

## WebMCP, remote MCP and connectors (researched)

### Connectors are remote MCP
- A Claude **custom connector** is a **remote MCP server**: a server hosted on the internet that Claude calls over HTTP (Claude support article "Get started with custom connectors using remote MCP").
- The server must be reachable over public **HTTPS on port 443**. Other ports such as `:8443` do not work. `localhost` will not work either, because Claude connects from Anthropic's cloud, not from the user's device.
- Auth options in the connector dialog: OAuth (Claude's published client identity, automatic registration, or your own client ID and secret) or fixed headers such as `x-api-key`.
- Local **stdio** servers are a separate mechanism (`claude_desktop_config.json` in Claude Desktop). They are not connectors and do not work in claude.ai.
- The support article does not state which transport a connector uses. The MCP spec (version 2026-07-28) defines two transports: **stdio** and **Streamable HTTP**. A remote server is a Streamable HTTP server.

### What the MCP spec requires of a remote server (version 2026-07-28)
- Authorization is optional, but HTTP servers should follow it. The server acts as an **OAuth 2.1 resource server**.
- The server must publish **Protected Resource Metadata (RFC 9728)**, and a 401 carries `WWW-Authenticate: Bearer resource_metadata="..."`.
- Clients register through Client ID Metadata Documents (preferred), pre-registration, or Dynamic Client Registration (deprecated).
- Clients send the `resource` parameter (RFC 8707), and the server must reject tokens not issued for it as audience.
- Status codes: 401 for missing or invalid token, 403 for insufficient scope.

This lines up with feature 1 and 2 above. The delegation token and its scopes can be the OAuth access token the MCP server validates, and the `approval_required` flow can be a 403 or a tool result that tells the agent to wait for the human.

### WebMCP is a different thing
- WebMCP (`webmachinelearning/webmcp`, a W3C Web Machine Learning Community Group report) lets a **web page** register tools in the browser with `document.modelContext.registerTool({ name, description, inputSchema, execute })`. The README uses `document.modelContext`, not `navigator.modelContext`.
- The tools run in the page's own JavaScript, in the user's logged-in session and live UI. A page is described as an "in-page MCP server". It complements MCP and does not replace it.
- It is **not remote MCP**: there is no server endpoint and no connector. A browser-side agent discovers the tools from the page.
- A declarative form-based API is explored but not yet specified. The README says the spec currently defines the imperative API.

Status (from `implementation-status.md` in the repo, read in this session; the date of the push was 2026-12-01):

| Browser or agent | Status |
|---|---|
| Chrome | Origin trial live in Chrome 149. For local development enable `about:flags#enable-webmcp-testing`. |
| Edge | Origin trial live in Edge 150. |
| Brave | Leo AI chat support expected in Brave 1.102.2 (January 5, 2027). |
| ChatGPT Desktop | Supported. |
| Firefox, Safari | Standards-position issues open, no implementation listed. |
| Polyfill | `@w3c/webmcp-polyfill` provides `document.modelContext`, but connecting a browser agent still needs native support. |

### How it applies to Green Basket
| Surface | Use | Cost |
|---|---|---|
| **Remote MCP server** (Streamable HTTP + OAuth) | Primary. Works from Claude and other connector-capable clients, headless, no browser. Backs the demo script above. | A hosted HTTPS endpoint on 443. For the hackathon use a tunnel (for example Cloudflare Tunnel or ngrok) to the local server. |
| **WebMCP in the Vue app** | Optional second surface. Register `search_products`, `add_to_cart`, `checkout` from the existing store so a browser agent acts inside the person's signed-in session, with the cart visibly updating. | Needs Chrome 149 with the flag or origin trial. The tools run with the person's session, so the delegation and spend cap in feature 2 must still be checked on the server. |

Recommendation: build the remote MCP server first (it covers the stated "identity, permissions, payments" story). Add WebMCP only if time allows, as a short "same store, two agent doors" demo. Do not rely on WebMCP for the core demo, because it depends on a preview feature in one browser.

### Open points to verify before building
- The exact transport and auth flow Claude's connector dialog uses with a given server (the support article does not say). Test with a real connector against a tunnel early.
- Whether to hand-roll OAuth or use the official MCP Python SDK's auth support.

### Sources
- https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp
- https://modelcontextprotocol.io/specification/latest/basic/transports
- https://modelcontextprotocol.io/specification/latest/basic/authorization
- https://modelcontextprotocol.io/docs/learn/architecture
- https://github.com/webmachinelearning/webmcp (README and `implementation-status.md`)
- https://developer.chrome.com/blog/webmcp-epp

---

## Build status

Built and verified (backend tests: 88 passing, including an 11-attack red-team suite; `mcp-server/demo.py` and an OAuth sign-in with the official MCP Python client run against the live servers; the AI Agents page, the OAuth consent page and the basket card driven in headless Chrome; the frontend production build compiles):

| Plan item | State |
|---|---|
| Foundations | Done. Real 401/403/404 status codes (and JSON instead of a login redirect), one database, secrets from environment, stock check, `/review/sentiment` needs a login, sandbox mode without Redis/Celery/MailHog, `seed.py`. |
| 1. Identity and delegation | Done. Per-agent token, only its hash stored, shown once, revocable, expiring. Endpoints under `/me/delegations`. Creating one issues a signed **intent mandate** (scopes, caps, expiry). **OAuth 2.1 sign-in** for connectors: the store is the authorization server (RFC 8414 metadata, PKCE S256 only, RFC 8707 resource binding, RFC 9207 `iss`, Client ID Metadata Documents with an SSRF guard, RFC 7591 registration kept for older clients, refresh-token rotation, RFC 7009 revocation). The consent page lets the person narrow scopes and set caps and duration; the result is an ordinary delegation. |
| 2. Permissions | Done. Scopes `catalog:read`, `cart:read`, `cart:write`, `order:place`, `order:read`, `memory:read`, `memory:write`; per-order and total caps; over-cap checkout returns `approval_required` with an `approval_url`. Approving issues a signed **cart mandate** for that exact cart. An approval is void if the cart changed after the agent asked. |
| 3. Agent interface | Done. Structured errors, filtered and paginated search without reviews, `/openapi.json` (a test checks every agent route is documented), `/llms.txt`, remote MCP server (Streamable HTTP, 15 tools). Over-cap checkout uses MCP URL elicitation (2026-07-28 `input_required` round trip). The MCP server refuses OAuth tokens issued for another resource. **MCP App** basket card (`ui://green-basket/basket.html`) for cart, checkout and approval results; its Approve/Reject open the store's approval page. |
| 4. Payments | Done. **Razorpay** funds the wallet: Orders API, Checkout on the AI Agents page, wallet credited only on a verified checkout signature or webhook, once, for the recorded amount. Sandbox without keys credits directly. Checkout: idempotency keys required, checks before any write, stock and balance guarded in SQL. Receipts are **Ed25519-signed**, verifiable with `/.well-known/jwks.json`, and cite the mandate that authorised them (AP2-style). Products sold per Kg or Litre take quarter-step quantities. |
| 5. Memory | Done. Preferences behind `memory:*` scopes, at most 50 entries of 500 characters; each records which agent wrote it; the person views, edits and deletes them on the AI Agents page; every write is audited. |
| 6. Audit log | Done. Denied and failed calls are recorded as well as successes; shown in the page. |
| 7. Test harness | Done. `tests/test_adversarial.py` and the `python -m tests.red_team` scoreboard: prompt injection in product text and in memory, cap splitting, approval replay and reuse, cart swap after asking, concurrent checkouts, privilege escalation, forged receipts. |
| Vue page | Done. Dashboard > AI Agents: wallet (Razorpay top-up), approvals (refreshes every 4 s; an approval link scrolls to and highlights its request, also after sign-in), create and revoke access, signed consent per agent, memory, activity. OAuth consent page at `/user/customer/oauth/consent`. |
| 8. WebMCP | Done. The web app registers 8 shopping tools with `document.modelContext.registerTool` (read-only, untrusted-content and consequential hints) for the browser's built-in agent. The person switches it on with limits on the AI Agents page; the tools use that tab agent's own delegation, never the person's login, so caps, approvals, mandates and the audit log apply. The basket on screen updates as the agent works. Turning it off, revoking it, or signing out unregisters the tools and revokes the access. Checked in Chrome with a stand-in for `document.modelContext`; not yet with Chrome's native WebMCP. |

### Known gaps
- **Claude's real connector: sign-in and a purchase tested; the approval path in Claude not yet.** Through cloudflared quick tunnels, claude.ai added the connector, detected OAuth, used its own Client ID Metadata Document (fetched and validated by the store), redeemed the code and called the tools: it searched, added 1.5 Kg tomatoes and 2 Litres milk and paid 172 INR with a signed receipt citing the intent mandate. Claude rendered the MCP Apps basket card for that checkout (items, by-weight quantity, total, receipt id and the mandate it cites), labelled "Unverified" by Claude. Not yet seen in Claude: an over-cap checkout and how it handles the URL elicitation.
- **No live Razorpay payment yet.** The integration was tested against a local stand-in for the Orders API with real signature formulas; a test-mode payment needs `rzp_test_` keys, and the webhook needs a public URL.
- **The prompt-injection tests check the store, not the model.** They play an agent that obeys injected text and show the limits still hold; they do not measure whether a particular LLM gets fooled.
- Mobile widths were not rechecked for the new sections and the consent page.
- **The old Paper Basket paths were not re-tested** beyond the person's own checkout (`DELETE /cart/order`), which now needs a funded wallet. Signup, manager and admin screens, and the Celery jobs were not run.
- The cap check and the write are in one request, but SQLite serialises writers; with a different database the stock and wallet `UPDATE ... WHERE` guards still hold, the idempotency unique constraint is what stops a double charge.

### Frontend refresh
The Vue app was restyled as Green Basket: a real Tailwind 3 build (`tailwind.config.js`, `postcss.config.js`) replaced the frozen 35 KB `style.css`, with Inter as the font and shared classes (`btn-*`, `card`, `field`, `badge-*`, `table-clean`) in `src/assets/style.css`. The `slate` and `green` colour scales are redefined in the Tailwind config, so views not rewritten by hand still pick up the palette. Rewritten by hand: navbar, footer, basket drawer, flash and notify messages, home, product list, search and category results, product detail, product card, error pages, the dashboards and the AI Agents page. Sign-in, sign-up, profile, password, delete-account and the manager and admin tables were converted by pattern.

Checked in a browser: home, product list, product detail, category and search results, sign-in, sign-up, forgot password, 404, the customer, manager and admin dashboards, the basket drawer, a 390 px wide viewport (no horizontal overflow on home or product list) and a production build. Not checked: reset-password, manager and customer sign-up submission, add/update product submission, delete modals, update-category pages, trend-analysis graphs with data, and the offline page. Product images are still the single placeholder. The price-range filters were removed from the sidebar (they were non-functional dollar buckets); supplier and origin filters remain.
