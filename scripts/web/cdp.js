#!/usr/bin/env node
/* 通用 CDP 客户端（Node 24 自带 WebSocket）
用法:
  node cdp.js list
  node cdp.js nav   <tid> <url>
  node cdp.js eval  <tid> <jsFile>
  node cdp.js shot  <tid> <out.png> [x,y,w,h]
  node cdp.js png   <tid> <outdir> <selector>
*/
const fs = require('fs');
const path = require('path');
const BASE = process.env.CDP_BASE || ('http://127.0.0.1:' + (process.env.MLREPORT_EDGE_PORT || '9222'));

async function listTargets() {
  const r = await fetch(BASE + '/json/list');
  return (await r.json()).filter(t => t.type === 'page');
}

function connect(wsUrl) {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(wsUrl);
    let id = 0;
    const pending = new Map();
    ws.onmessage = ev => {
      const m = JSON.parse(ev.data);
      if (m.id && pending.has(m.id)) {
        const h = pending.get(m.id);
        pending.delete(m.id);
        if (m.error) h.bad(new Error(JSON.stringify(m.error))); else h.ok(m.result);
      }
    };
    ws.onerror = e => reject(new Error('ws error ' + (e.message || '')));
    ws.onopen = () => {
      const send = (method, params) => new Promise((ok, bad) => {
        const mid = ++id;
        pending.set(mid, { ok: ok, bad: bad });
        ws.send(JSON.stringify({ id: mid, method: method, params: params || {} }));
      });
      resolve({ send: send, close: () => ws.close() });
    };
  });
}

const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const argv = process.argv.slice(2);
  const cmd = argv[0];
  if (cmd === 'list') {
    const t = await listTargets();
    console.log(JSON.stringify(t.map(x => ({ id: x.id, title: x.title, url: x.url })), null, 1));
    return;
  }
  const tid = argv[1];
  const target = (await listTargets()).find(t => t.id === tid);
  if (!target) { console.error('target not found: ' + tid); process.exit(2); }
  const c = await connect(target.webSocketDebuggerUrl);
  const send = c.send;

  if (cmd === 'nav') {
    await send('Page.enable');
    await send('Page.navigate', { url: argv[2] });
    for (let i = 0; i < 60; i++) {
      await sleep(500);
      const r = await send('Runtime.evaluate', { expression: 'document.readyState', returnByValue: true });
      if (r.result && r.result.value === 'complete') break;
    }
    await sleep(1500);
    const r = await send('Runtime.evaluate', { expression: 'document.title', returnByValue: true });
    console.log(JSON.stringify({ title: r.result.value }));
  } else if (cmd === 'eval') {
    const code = fs.readFileSync(argv[2], 'utf8');
    const r = await send('Runtime.evaluate', { expression: code, returnByValue: true, awaitPromise: true, userGesture: true });
    if (r.exceptionDetails) { console.error('EXCEPTION: ' + JSON.stringify(r.exceptionDetails).slice(0, 900)); process.exit(3); }
    console.log(JSON.stringify(r.result.value, null, 1));
  } else if (cmd === 'shot') {
    const out = argv[2];
    const p = { format: 'png', captureBeyondViewport: true };
    if (argv[3]) {
      const a = argv[3].split(',').map(Number);
      p.clip = { x: a[0], y: a[1], width: a[2], height: a[3], scale: 1 };
    }
    const r = await send('Page.captureScreenshot', p);
    fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
    fs.writeFileSync(out, Buffer.from(r.data, 'base64'));
    console.log(JSON.stringify({ out: path.resolve(out), bytes: fs.statSync(out).size }));
  } else if (cmd === 'png') {
    const outdir = argv[2];
    const sel = argv[3];
    const expr = '(() => { const el = document.querySelector(' + JSON.stringify(sel) + ');' +
      ' if (!el) return null; el.scrollIntoView({block:"center"});' +
      ' const b = el.getBoundingClientRect();' +
      ' return {x:b.x+window.scrollX, y:b.y+window.scrollY, width:b.width, height:b.height}; })()';
    const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true });
    const rect = r.result.value;
    if (!rect) { console.error('selector not found: ' + sel); process.exit(4); }
    await sleep(600);
    const shot = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true,
      clip: { x: rect.x, y: rect.y, width: rect.width, height: rect.height, scale: 2 } });
    fs.mkdirSync(outdir, { recursive: true });
    const f = path.join(outdir, 'el_' + Buffer.from(sel).toString('hex').slice(0, 16) + '.png');
    fs.writeFileSync(f, Buffer.from(shot.data, 'base64'));
    console.log(JSON.stringify({ out: path.resolve(f), rect: rect, bytes: fs.statSync(f).size }));
  } else {
    console.error('unknown cmd ' + cmd);
    process.exit(1);
  }
  c.close();
})().catch(e => { console.error('ERR ' + e.message); process.exit(1); });