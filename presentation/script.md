# Green Basket: presentation video script (2 min 58 s)

Voice: ElevenLabs, eleven_v4. Each scene is one voiceover clip; the picture for a scene lasts as long as its clip.

| # | Scene | Picture | Narration |
|---|---|---|---|
| 1 | Hook | Title slide | The internet was built for people: forms, buttons, logins, checkout pages. But more and more, the one shopping isn't a person. It's an agent, acting for one. And today, there's no safe way to let it. |
| 2 | Problem | Problem slide | Hand an agent your password, and it can do anything you can. It can spend without limits, leave no record of what it did, and there's no way to take it back. An agent can't prove who it acts for, and a store can't tell an agent from its owner. |
| 3 | Solution | How-it-works slide | Green Basket is a grocery store built for agents. But the real product is the layer underneath it: delegated identity, scoped permissions, spending caps with a human approval step, a wallet, signed receipts and an audit log. Agents reach it through a remote MCP server, so Claude, or any MCP client, can shop. |
| 4 | Delegation | Screen: AI Agents page, creating access | It starts with the person. On the AI Agents page, Asha gives GroceryBot access. It may search, fill a cart and check out, up to five hundred rupees per order and six hundred in total. She gets a token once. The agent never sees her password, and the store keeps only a hash of the token. |
| 5 | Claude buys | Screen: Claude chat (real Claude over the MCP connector) | Here's Claude, connected to the store's MCP server with an access token like that one, and its limits on the right. Asha asks for tomatoes and milk. Claude searches the catalog, fills the basket, tells her the total, and pays a hundred and seventy-two rupees. It gets back a signed receipt. |
| 6 | Over the limit | Screen: Claude chat, approval card | Then she asks for fifteen kilos of tomatoes: six hundred rupees, over the per-order cap. Checkout doesn't fail, and it doesn't go through. It comes back with "approval required", nothing is spent, and Claude hands Asha the link to decide. |
| 7 | Approve, revoke, audit | Screen: AI Agents page | On her dashboard, Asha sees Claude's request, with the items and the reason, and approves it. The limits live in the store, not in the model. When she's done, she revokes Claude's access, and its very next call is refused. Every step, allowed or denied, is in the activity log. |
| 8 | Under the hood | Engineering slide | Under the hood, stock and wallet balances are guarded in the database, so they can never go negative. A retried checkout returns the same receipt, so nothing is charged twice. An approval is void if the cart changes. And eighty-eight tests, plus a scripted agent, check every guard on every run. |
| 9 | Close | Closing slide | Green Basket is one store. The layer is the road: identity, permissions and payments that any store can give to agents. Claude reaches it through remote MCP, and agents in the browser reach the same tools through WebMCP, behind the same guards. Agents should be first-class customers. Green Basket shows how. |
| 10 | Team | Team slide | Green Basket was built by Gradient AI Labs: Jeomon George, Maria Paul T, Mohammed Rishal C, and Rasia Naseem. Thank you for watching. |

Footage: `record2.py` (fresh database, chat server running), then `assemble.py <ffmpeg>`.
