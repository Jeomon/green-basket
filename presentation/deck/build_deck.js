// Green Basket submission deck.  node build_deck.js <skill apply_theme.js path>
// Writes docs/Green-Basket-Gradient-AI-Labs.pptx (render.ps1 makes the PDF beside it) from the screenshots in build/deckimg.
const path = require('path');
const fs = require('fs');
const pptxgen = require('pptxgenjs');
const sharp = require('sharp');
const { applyTheme } = require(process.argv[2]);

const HERE = __dirname;
const IMG = path.join(HERE, '..', 'build', 'deckimg');
const OUT = path.join(HERE, '..', '..', 'docs', 'Green-Basket-Gradient-AI-Labs.pptx');

const THEME = {
  name: 'Green Basket',
  headFontFace: 'Segoe UI Semibold',
  bodyFontFace: 'Segoe UI',
  colors: {
    dk1: '13251A', lt1: 'FFFFFF', dk2: '14532D', lt2: 'F5F6F0',
    accent1: '15803D', accent2: 'B45309', accent3: 'B91C1C', accent4: 'DCFCE7', accent5: 'FEF3C7', accent6: '5B6B60',
    hlink: '15803D', folHlink: '14532D',
  },
};

const LOGO_SVG = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <circle cx="32" cy="32" r="32" fill="#15803d"/>
  <path d="M14 26h36l-4.5 20a4 4 0 0 1-3.9 3H22.4a4 4 0 0 1-3.9-3z" fill="#fff"/>
  <path d="M22 26l8-12M42 26l-8-12" stroke="#fff" stroke-width="4" stroke-linecap="round" fill="none"/>
  <path d="M26 33v9M32 33v9M38 33v9" stroke="#15803d" stroke-width="3.2" stroke-linecap="round"/></svg>`;
const LOGO_SVG_LIGHT = LOGO_SVG.replace('fill="#15803d"/>', 'fill="#ffffff"/>').replace('d="M14 26h36l-4.5 20a4 4 0 0 1-3.9 3H22.4a4 4 0 0 1-3.9-3z" fill="#fff"', 'd="M14 26h36l-4.5 20a4 4 0 0 1-3.9 3H22.4a4 4 0 0 1-3.9-3z" fill="#14532d"')
  .replace('stroke="#fff" stroke-width="4"', 'stroke="#14532d" stroke-width="4"').replace('stroke="#15803d" stroke-width="3.2"', 'stroke="#ffffff" stroke-width="3.2"');

const png = async (svg) => 'image/png;base64,' + (await sharp(Buffer.from(svg)).resize(512, 512).png().toBuffer()).toString('base64');
const shot = (name) => path.join(IMG, name);
const shadow = () => ({ type: 'outer', color: '13251A', opacity: 0.12, blur: 10, offset: 3, angle: 90 });

(async () => {
  const logo = await png(LOGO_SVG);
  const logoLight = await png(LOGO_SVG_LIGHT);

  const pres = new pptxgen();
  pres.layout = 'LAYOUT_WIDE';            // 13.333 x 7.5
  pres.title = 'Green Basket: software built for agents';
  pres.author = 'Gradient AI Labs';
  pres.company = 'Gradient AI Labs';
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;

  // ---------- layouts ----------
  pres.defineSlideMaster({
    title: 'Dark',
    background: { color: C.text2 },
    objects: [],
  });
  pres.defineSlideMaster({
    title: 'Content',
    background: { color: C.background1 },
    margin: [0.5, 0.6, 0.6, 0.6],
    objects: [
      { image: { x: 0.6, y: 6.93, w: 0.26, h: 0.26, data: logo } },
      { text: { text: 'Green Basket  ·  Gradient AI Labs', options: { x: 0.95, y: 6.9, w: 5, h: 0.32, fontSize: 10, color: C.accent6, margin: 0, valign: 'middle' } } },
      { placeholder: { options: { name: 'kicker', type: 'body', x: 0.6, y: 0.42, w: 12.1, h: 0.36, fontSize: 13, bold: true, color: C.accent1, charSpacing: 3, margin: 0, valign: 'middle', align: 'left' }, text: '' } },
      { placeholder: { options: { name: 'title', type: 'title', x: 0.6, y: 0.8, w: 12.1, h: 0.9, fontSize: 34, bold: true, color: C.text2, margin: 0, valign: 'top', align: 'left', fontFace: THEME.headFontFace }, text: '' } },
    ],
    slideNumber: { x: 12.2, y: 6.9, w: 0.5, h: 0.32, fontSize: 10, color: C.accent6, align: 'right' },
  });

  const content = (section, kicker, title) => {
    const s = pres.addSlide({ masterName: 'Content', sectionTitle: section });
    s.addText(kicker.toUpperCase(), { placeholder: 'kicker' });
    s.addText(title, { placeholder: 'title' });
    return s;
  };

  // numbered callout list beside a screenshot
  const callouts = (s, items, x, y, w) => {
    items.forEach(([head, body], i) => {
      const top = y + i * 1.42;
      s.addShape(pres.shapes.OVAL, { x, y: top, w: 0.44, h: 0.44, fill: { color: C.accent4 }, line: { color: C.accent4 }, objectName: `callout ${i + 1} badge` });
      s.addText(String(i + 1), { x, y: top, w: 0.44, h: 0.44, fontSize: 14, bold: true, color: C.text2, align: 'center', valign: 'middle', margin: 0, isTextBox: true, objectName: `callout ${i + 1} number` });
      s.addText([
        { text: head, options: { bold: true, fontSize: 15, color: C.text1, breakLine: true } },
        { text: body, options: { fontSize: 13, color: C.accent6 } },
      ], { x: x + 0.6, y: top - 0.04, w: w - 0.6, h: 1.25, valign: 'top', margin: 0, paraSpaceAfter: 3, isTextBox: true, objectName: `callout ${i + 1} text` });
    });
  };

  const screenshot = (s, file, x, y, w, name) => {
    const h = w * 864 / 1536;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x - 0.04, y: y - 0.04, w: w + 0.08, h: h + 0.08, rectRadius: 0.08, fill: { color: C.background1 }, line: { color: 'D9DED4', width: 1 }, shadow: shadow(), objectName: `${name} frame` });
    s.addImage({ path: shot(file), x, y, w, h, altText: name, objectName: name });
  };

  // ---------- 1. title ----------
  pres.addSection({ title: 'Introduction' });
  let s = pres.addSlide({ masterName: 'Dark', sectionTitle: 'Introduction' });
  s.addImage({ data: logoLight, x: 0.9, y: 1.35, w: 0.95, h: 0.95, objectName: 'logo' });
  s.addText('Green Basket', { x: 0.9, y: 2.5, w: 11, h: 1.3, fontSize: 66, bold: true, color: C.background1, fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
  s.addText('A grocery store an AI agent can safely buy from, on a person\'s behalf.', { x: 0.9, y: 3.85, w: 10.5, h: 0.6, fontSize: 22, color: C.accent4, margin: 0, isTextBox: true });
  s.addText('SOFTWARE BUILT FOR AGENTS', { x: 0.9, y: 5.25, w: 8, h: 0.4, fontSize: 14, bold: true, color: C.accent4, charSpacing: 3, margin: 0, isTextBox: true });
  s.addText([{ text: 'by ', options: { color: C.accent4 } }, { text: 'Gradient AI Labs', options: { bold: true, color: C.background1 } }],
    { x: 0.9, y: 5.7, w: 8, h: 0.45, fontSize: 18, margin: 0, isTextBox: true });
  s.addNotes('Green Basket is a grocery store built for AI agents, and the agent layer underneath it that any store could use. Team: Gradient AI Labs.');

  // ---------- 2. problem ----------
  s = content('Introduction', 'The problem', 'Today, an agent shops with your password');
  [['No limits', 'It can spend anything you can, on anything.'],
   ['No record', 'Nothing shows what the agent did, or tried to do.'],
   ['No take-back', 'You can\'t revoke it without changing your password.']].forEach(([h, b], i) => {
    const x = 0.6 + i * 4.1;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 2.15, w: 3.8, h: 2.55, rectRadius: 0.12, fill: { color: C.accent3, transparency: 93 }, line: { color: C.accent3, transparency: 70, width: 1 }, objectName: `problem card ${i + 1}` });
    s.addShape(pres.shapes.OVAL, { x: x + 0.4, y: 2.5, w: 0.56, h: 0.56, fill: { color: C.accent3 }, line: { color: C.accent3 }, objectName: `problem icon ${i + 1}` });
    s.addText('✕', { x: x + 0.4, y: 2.5, w: 0.56, h: 0.56, fontSize: 18, bold: true, color: C.background1, align: 'center', valign: 'middle', margin: 0, isTextBox: true });
    s.addText(h, { x: x + 0.4, y: 3.25, w: 3.1, h: 0.5, fontSize: 24, bold: true, color: C.accent3, margin: 0, isTextBox: true });
    s.addText(b, { x: x + 0.4, y: 3.8, w: 3.05, h: 0.75, fontSize: 15, color: C.accent6, margin: 0, valign: 'top', isTextBox: true });
  });
  s.addText('An agent can\'t prove who it acts for. A store can\'t tell an agent from its owner.',
    { x: 0.6, y: 5.3, w: 12.1, h: 0.6, fontSize: 20, bold: true, color: C.text1, margin: 0, isTextBox: true });
  s.addNotes('Hand an agent your password and it can do anything you can: no limits, no record, no way to take it back.');

  // ---------- 3. solution ----------
  s = content('Introduction', 'The solution', 'A delegation layer between agents and the store');
  const node = (x, w, head, body, i) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 2.2, w, h: 3.4, rectRadius: 0.12, fill: { color: C.background2 }, line: { color: 'D9DED4', width: 1 }, objectName: `flow node ${i}` });
    s.addText([{ text: head, options: { bold: true, fontSize: 20, color: C.text1, breakLine: true } }, { text: body, options: { fontSize: 13, color: C.accent6 } }],
      { x: x + 0.25, y: 2.45, w: w - 0.5, h: 2.9, valign: 'middle', margin: 0, paraSpaceAfter: 6, isTextBox: true });
  };
  const arrow = (x) => s.addText('→', { x, y: 3.55, w: 0.45, h: 0.6, fontSize: 28, bold: true, color: C.accent1, align: 'center', valign: 'middle', margin: 0, isTextBox: true });
  node(0.6, 2.1, 'Person', 'Gives an agent scoped, capped, expiring access.', 1); arrow(2.72);
  node(3.2, 2.1, 'Agent', 'Claude or any MCP client. Holds a token, never the password.', 2); arrow(5.32);
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 5.8, y: 2.2, w: 4.6, h: 3.4, rectRadius: 0.12, fill: { color: C.text2 }, line: { color: C.text2 }, objectName: 'agent layer' });
  s.addText('Agent layer', { x: 6.05, y: 2.4, w: 4.1, h: 0.5, fontSize: 20, bold: true, color: C.background1, margin: 0, isTextBox: true });
  ['Delegated identity', 'Scoped permissions', 'Caps + human approval', 'Wallet', 'Signed receipts', 'Audit log'].forEach((t, i) => {
    const cx = 6.05 + (i % 2) * 2.1, cy = 3.05 + Math.floor(i / 2) * 0.78, amber = i === 2;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: cx, y: cy, w: 1.98, h: 0.62, rectRadius: 0.08, fill: { color: amber ? 'FACC15' : C.accent1 }, line: { color: amber ? 'FACC15' : C.accent1 }, objectName: `layer chip ${i + 1}` });
    s.addText(t, { x: cx, y: cy, w: 1.98, h: 0.62, fontSize: 12, bold: true, color: amber ? '422006' : C.background1, align: 'center', valign: 'middle', margin: 2, isTextBox: true });
  });
  arrow(10.47);
  node(10.95, 1.78, 'Store', 'Catalog, cart, checkout.', 4);
  s.addText('Agents reach it through a remote MCP server, or in the browser through WebMCP.', { x: 0.6, y: 5.95, w: 12.1, h: 0.45, fontSize: 15, color: C.accent6, margin: 0, isTextBox: true });

  // ---------- 4. how it works ----------
  s = content('Introduction', 'How it works', 'Four steps, and the person stays in charge');
  [['Grant', 'Asha gives an agent access: what it may do, a cap per order, a total cap, an expiry. The token is shown once; the store keeps only a hash.'],
   ['Shop', 'The agent searches, fills a cart and checks out over MCP. Every purchase returns a signed receipt.'],
   ['Ask', 'Past a limit, checkout returns "approval required". Nothing is spent until the person decides.'],
   ['Control', 'The person approves or rejects on their own dashboard, revokes access at any time, and reads every step in the activity log.']].forEach(([h, b], i) => {
    const x = 0.6 + i * 3.1;
    s.addShape(pres.shapes.OVAL, { x, y: 2.2, w: 0.8, h: 0.8, fill: { color: i === 2 ? C.accent2 : C.accent1 }, line: { color: i === 2 ? C.accent2 : C.accent1 }, objectName: `step ${i + 1} badge` });
    s.addText(String(i + 1), { x, y: 2.2, w: 0.8, h: 0.8, fontSize: 24, bold: true, color: C.background1, align: 'center', valign: 'middle', margin: 0, isTextBox: true });
    if (i < 3) s.addShape(pres.shapes.LINE, { x: x + 0.95, y: 2.6, w: 2.0, h: 0, line: { color: 'D9DED4', width: 2, dashType: 'dash' }, objectName: `step ${i + 1} connector` });
    s.addText(h, { x, y: 3.25, w: 2.8, h: 0.5, fontSize: 22, bold: true, color: C.text1, margin: 0, isTextBox: true });
    s.addText(b, { x, y: 3.8, w: 2.8, h: 2.2, fontSize: 14, color: C.accent6, margin: 0, valign: 'top', isTextBox: true });
  });

  // ---------- 5-8. demo ----------
  pres.addSection({ title: 'Demo' });
  s = content('Demo', 'Demo  ·  1 of 4', 'Asha gives an agent capped access');
  screenshot(s, 'dash_13.png', 0.6, 1.95, 8.0, 'AI Agents page: creating access');
  callouts(s, [['Spending caps', '₹500 per order and ₹600 in total, set by the person.'],
    ['Scoped permissions', 'Each action the agent may take is a box she ticks.'],
    ['A token, not a password', 'Shown once. The store keeps only its hash, and a signed consent.']], 9.05, 2.0, 3.7);

  s = content('Demo', 'Demo  ·  2 of 4', 'Claude shops through the store\'s MCP connector');
  screenshot(s, 'chat_buy.png', 0.6, 1.95, 8.0, 'Claude chat: buying tomatoes and milk');
  callouts(s, [['Real Claude, real tools', 'Claude searches the catalog and fills the basket over MCP.'],
    ['Says the total, then pays', '₹172 for 1.5 kg tomatoes and 2 L milk, with an idempotency key.'],
    ['Signed receipt', 'The limits panel updates: ₹172 spent, ₹428 still allowed.']], 9.05, 2.0, 3.7);

  s = content('Demo', 'Demo  ·  3 of 4', 'Over the limit, checkout asks the person');
  screenshot(s, 'chat_approval.png', 0.6, 1.95, 8.0, 'Claude chat: approval required');
  callouts(s, [['₹600 is over the ₹500 cap', 'Checkout neither fails nor goes through.'],
    ['"Approval required"', 'Nothing is spent. The store holds the request.'],
    ['Claude hands over the link', 'The decision happens under the person\'s own login, never through the model.']], 9.05, 2.0, 3.7);

  s = content('Demo', 'Demo  ·  4 of 4', 'The person approves, revokes and sees everything');
  screenshot(s, 'dash_57.png', 0.6, 2.0, 5.95, 'Dashboard: approval request');
  screenshot(s, 'activity.png', 6.78, 2.0, 5.95, 'Dashboard: activity log');
  s.addText([{ text: 'Approve or reject', options: { bold: true, color: C.text1, breakLine: true } }, { text: 'Claude\'s request, with the items and the reason.', options: { color: C.accent6 } }],
    { x: 0.6, y: 5.55, w: 5.95, h: 0.9, fontSize: 14, margin: 0, valign: 'top', isTextBox: true });
  s.addText([{ text: 'Revoke, and the next call is refused', options: { bold: true, color: C.text1, breakLine: true } }, { text: 'Every step, allowed or denied, is in the activity log.', options: { color: C.accent6 } }],
    { x: 6.78, y: 5.55, w: 5.95, h: 0.9, fontSize: 14, margin: 0, valign: 'top', isTextBox: true });

  // ---------- 9. two ways in ----------
  pres.addSection({ title: 'Design' });
  s = content('Design', 'Two ways in', 'One set of guards, wherever the agent runs');
  [['Remote MCP', 'For Claude and any MCP client', ['Streamable HTTP at /mcp, 15 tools', 'Delegation token as Bearer or x-api-key', 'Basket, approval and receipt cards in Claude', 'Approval link opened for the person']],
   ['WebMCP', 'For the agent built into the browser', ['Tools registered on the store\'s own pages', 'Its own limits, set on the AI Agents page', 'The basket on screen updates as it works', 'Tested against Chrome\'s native WebMCP']]].forEach(([h, sub, pts], i) => {
    const x = 0.6 + i * 6.15;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 2.05, w: 5.95, h: 3.1, rectRadius: 0.12, fill: { color: C.background2 }, line: { color: 'D9DED4', width: 1 }, objectName: `way in ${i + 1}` });
    s.addText(h, { x: x + 0.4, y: 2.3, w: 5.2, h: 0.55, fontSize: 24, bold: true, color: C.text2, margin: 0, isTextBox: true });
    s.addText(sub, { x: x + 0.4, y: 2.85, w: 5.2, h: 0.4, fontSize: 14, color: C.accent1, bold: true, margin: 0, isTextBox: true });
    s.addText(pts.map((p, k) => ({ text: p, options: { bullet: true, breakLine: k < pts.length - 1 } })),
      { x: x + 0.4, y: 3.4, w: 5.25, h: 1.6, fontSize: 15, color: C.text1, margin: 0, paraSpaceAfter: 8, valign: 'top', isTextBox: true });
  });
  s.addText('Both reach the same agent API, which enforces scopes, caps, approvals, idempotency and the audit log.',
    { x: 0.6, y: 5.5, w: 12.1, h: 0.45, fontSize: 15, color: C.accent6, margin: 0, isTextBox: true });

  // ---------- 10. under the hood ----------
  s = content('Design', 'Under the hood', 'Guards that hold, even when agents retry');
  [['Guarded in the database', 'Stock and wallet balance are checked inside the update, so they can never go negative.'],
   ['Idempotent checkout', 'A retried checkout returns the same receipt. Never charged twice.'],
   ['Signed receipts and consent', 'Receipts and mandates are Ed25519-signed, verifiable with the store\'s public key.'],
   ['Approvals can\'t be swapped', 'An approval is void if the cart changes after the agent asked.']].forEach(([h, b], i) => {
    const x = 0.6 + (i % 2) * 4.3, y = 2.05 + Math.floor(i / 2) * 2.05;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 4.1, h: 1.85, rectRadius: 0.12, fill: { color: C.background2 }, line: { color: 'D9DED4', width: 1 }, objectName: `guard ${i + 1}` });
    s.addText(h, { x: x + 0.3, y: y + 0.22, w: 3.5, h: 0.45, fontSize: 17, bold: true, color: C.text1, margin: 0, isTextBox: true });
    s.addText(b, { x: x + 0.3, y: y + 0.72, w: 3.55, h: 1.0, fontSize: 13, color: C.accent6, margin: 0, valign: 'top', isTextBox: true });
  });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 9.3, y: 2.05, w: 3.43, h: 3.95, rectRadius: 0.12, fill: { color: C.text2 }, line: { color: C.text2 }, objectName: 'test stat' });
  s.addText('88', { x: 9.6, y: 2.45, w: 2.9, h: 1.4, fontSize: 80, bold: true, color: C.background1, margin: 0, isTextBox: true });
  s.addText('backend tests, plus a scripted agent that checks every guard on every run', { x: 9.6, y: 3.95, w: 2.85, h: 1.6, fontSize: 15, color: C.accent4, margin: 0, valign: 'top', isTextBox: true });

  // ---------- 11. close ----------
  pres.addSection({ title: 'Close' });
  s = pres.addSlide({ masterName: 'Dark', sectionTitle: 'Close' });
  s.addText('GREEN BASKET IS ONE STORE', { x: 0.9, y: 1.5, w: 10, h: 0.4, fontSize: 14, bold: true, color: C.accent4, charSpacing: 3, margin: 0, isTextBox: true });
  s.addText('The layer is the road.', { x: 0.9, y: 2.0, w: 11.5, h: 1.2, fontSize: 56, bold: true, color: C.background1, fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
  s.addText('Identity, permissions and payments that any store can give to agents.', { x: 0.9, y: 3.3, w: 11, h: 0.6, fontSize: 22, color: C.accent4, margin: 0, isTextBox: true });
  ['Remote MCP for Claude', 'WebMCP in the browser', 'Same guards on both'].forEach((t, i) => {
    const x = 0.9 + i * 3.55;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 4.35, w: 3.3, h: 0.62, rectRadius: 0.31, fill: { color: C.text2 }, line: { color: C.accent4, width: 1.5 }, objectName: `pill ${i + 1}` });
    s.addText(t, { x, y: 4.35, w: 3.3, h: 0.62, fontSize: 15, bold: true, color: C.background1, align: 'center', valign: 'middle', margin: 0, isTextBox: true });
  });
  s.addText('Agents should be first-class customers.', { x: 0.9, y: 5.6, w: 11, h: 0.6, fontSize: 26, bold: true, color: C.background1, margin: 0, isTextBox: true });

  // ---------- 12. team ----------
  s = content('Close', 'Built by', 'Gradient AI Labs');
  [['JG', 'Jeomon George'], ['MP', 'Maria Paul T'], ['MR', 'Mohammed Rishal C'], ['RN', 'Rasia Naseem']].forEach(([ini, name], i) => {
    const x = 0.6 + i * 3.08;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 2.4, w: 2.85, h: 2.2, rectRadius: 0.12, fill: { color: C.background2 }, line: { color: 'D9DED4', width: 1 }, objectName: `member ${i + 1}` });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x + 0.35, y: 2.75, w: 0.8, h: 0.8, rectRadius: 0.16, fill: { color: C.accent4 }, line: { color: C.accent4 }, objectName: `member ${i + 1} initials` });
    s.addText(ini, { x: x + 0.35, y: 2.75, w: 0.8, h: 0.8, fontSize: 18, bold: true, color: C.text2, align: 'center', valign: 'middle', margin: 0, isTextBox: true });
    s.addText(name, { x: x + 0.3, y: 3.8, w: 2.5, h: 0.5, fontSize: 17, bold: true, color: C.text1, margin: 0, isTextBox: true });
  });
  s.addText('Green Basket  ·  a grocery store an AI agent can safely buy from', { x: 0.6, y: 5.2, w: 12, h: 0.45, fontSize: 16, color: C.accent6, margin: 0, isTextBox: true });

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log('wrote', OUT);
})().catch((e) => { console.error(e); process.exit(1); });
