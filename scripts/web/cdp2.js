#!/usr/bin/env node
/* cdp2: 支持附加到 iframe（OOPIF）目标
用法:
  node cdp2.js targets                 # 列出所有目标（含 iframe）
  node cdp2.js feval <targetId> <js>   # 在该目标内求值
*/
const fs = require('fs');
const BASE = process.env.CDP_BASE || ('http://127.0.0.1:' + (process.env.MLREPORT_EDGE_PORT || '9222'));

function connect(wsUrl) {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(wsUrl);
    let id = 0; const pending = new Map();
    ws.onmessage = ev => {
      const m = JSON.parse(ev.data);
      if (m.id && pending.has(m.id)) {
        const h = pending.get(m.id); pending.delete(m.id);
        if (m.error) h.bad(new Error(JSON.stringify(m.error))); else h.ok(m.result);
      } else if (m.method) {
        (global.__events = global.__events || []).push(m);
      }
    };
    ws.onerror = e => reject(new Error('ws ' + (e.message || '')));
    ws.onopen = () => resolve({
      send: (method, params, sessionId) => new Promise((ok, bad) => {
        const mid = ++id; pending.set(mid, { ok: ok, bad: bad });
        const msg = { id: mid, method: method, params: params || {} };
        if (sessionId) msg.sessionId = sessionId;
        ws.send(JSON.stringify(msg));
      }),
      close: () => ws.close(),
    });
  });
}

(async () => {
  const argv = process.argv.slice(2);
  const v = await (await fetch(BASE + '/json/version')).json();
  const c = await connect(v.webSocketDebuggerUrl);
  if (argv[0] === 'targets') {
    const r = await c.send('Target.getTargets');
    console.log(JSON.stringify(r.targetInfos.map(t => ({ id: t.targetId, type: t.type, url: (t.url||'').slice(0, 110), title: t.title })), null, 1));
  } else if (argv[0] === 'feval') {
    const tid = argv[1];
    const code = fs.readFileSync(argv[2], 'utf8');
    const a = await c.send('Target.attachToTarget', { targetId: tid, flatten: true });
    const r = await c.send('Runtime.evaluate', { expression: code, returnByValue: true, awaitPromise: true, userGesture: true }, a.sessionId);
    if (r.exceptionDetails) { console.error('EXCEPTION ' + JSON.stringify(r.exceptionDetails).slice(0, 600)); process.exit(3); }
    console.log(JSON.stringify(r.result.value, null, 1));
  } else if (argv[0] === 'feval' || argv[0] === 'ifeval') {
    // argv: feval <pageTargetId> <js>  |  ifeval <pageTargetId> <urlSubstr> <js>
    const pageId = argv[1];
    const ap = await c.send('Target.attachToTarget', { targetId: pageId, flatten: true });
    const sid = ap.sessionId;
    await c.send('Page.enable', {}, sid);
    let ctxId = null;
    if (argv[0] === 'ifeval') {
      const sub = argv[2];
      const ft = await c.send('Page.getFrameTree', {}, sid);
      const found = [];
      (function walk(n) { if (!n) return; if ((n.frame.url || '').includes(sub)) found.push(n.frame); (n.childFrames || []).forEach(walk); })(ft.frameTree);
      if (!found.length) { console.error('frame not found for ' + sub); process.exit(5); }
      const w = await c.send('Page.createIsolatedWorld', { frameId: found[0].id, worldName: 'rea' }, sid);
      ctxId = w.executionContextId;
      var jsPath = argv[3];
    } else { var jsPath = argv[2]; }
    const code = fs.readFileSync(jsPath, 'utf8');
    const r = await c.send('Runtime.evaluate', { expression: code, returnByValue: true, awaitPromise: true, userGesture: true, contextId: ctxId || undefined }, sid);
    if (r.exceptionDetails) { console.error('EXCEPTION ' + JSON.stringify(r.exceptionDetails).slice(0, 700)); process.exit(3); }
    console.log(JSON.stringify(r.result.value, null, 1));
  } else if (argv[0] === 'shotel') {
    // shotel <pageId> <urlSubstr> <selector> <out.png> [index]
    const pageId = argv[1], sub = argv[2], sel = argv[3], outPng = argv[4];
    const idxSel = argv[5] ? Number(argv[5]) : 0;
    const ap = await c.send('Target.attachToTarget', { targetId: pageId, flatten: true });
    const sid = ap.sessionId;
    await c.send('Page.enable', {}, sid);
    const ft = await c.send('Page.getFrameTree', {}, sid);
    const frames = [];
    (function walk(n) { if (!n) return; frames.push(n.frame); (n.childFrames || []).forEach(walk); })(ft.frameTree);
    const fr = frames.find(f => (f.url || '').includes(sub));
    if (!fr) { console.error('frame not found'); process.exit(5); }
    const w = await c.send('Page.createIsolatedWorld', { frameId: fr.id, worldName: 'rea' }, sid);
    const ctx = w.executionContextId;
    const jsEl = '(() => { const els = document.querySelectorAll(' + JSON.stringify(sel) + ');' +
      ' const el = els[' + idxSel + ']; if (!el) return null;' +
      ' el.scrollIntoView({block:"center"});' +
      ' const box = el.parentElement || el;' +
      ' const avail = box.clientWidth - 4;' +
      ' const need = el.scrollWidth;' +
      ' let sc = 1;' +
      ' if (need > avail && avail > 50) { sc = avail / need; el.style.transformOrigin = "top left"; el.style.transform = "scale(" + sc + ")"; }' +
      ' const r = el.getBoundingClientRect();' +
      ' const w = Math.ceil(el.scrollWidth * sc);' +
      ' const h = Math.ceil(el.scrollHeight * sc);' +
      ' const out = {x:r.x, y:r.y, w:w, h:h, count: els.length, scale: sc};' +
      ' return out; })()';
    const r1 = await c.send('Runtime.evaluate', { expression: jsEl, returnByValue: true, contextId: ctx }, sid).then(x => x.result.value);
    if (!r1) { console.error('element not found: ' + sel); process.exit(6); }
    await new Promise(r => setTimeout(r, 500));
    // iframe 在父页面中的位置
    const jsIf = '(() => { const f = document.querySelector("iframe#taskJupyterIframe") || document.querySelector("iframe");' +
      ' if (!f) return null; const b = f.getBoundingClientRect(); return {x:b.x, y:b.y, w:b.width, h:b.height}; })()';
    const r2 = await c.send('Runtime.evaluate', { expression: jsIf, returnByValue: true }, sid).then(x => x.result.value);
    if (!r2) { console.error('iframe not found'); process.exit(7); }
    const clip = { x: Math.round(r2.x + r1.x), y: Math.round(r2.y + r1.y),
                   width: Math.round(r1.w), height: Math.round(r1.h), scale: 2 };
    const shot = await c.send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true, clip: clip }, sid);
    fs.mkdirSync(require('path').dirname(require('path').resolve(outPng)), { recursive: true });
    fs.writeFileSync(outPng, Buffer.from(shot.data, 'base64'));
    console.log(JSON.stringify({ out: require('path').resolve(outPng), clip: clip, bytes: fs.statSync(outPng).size, matches: r1.count }));
  } else if (argv[0] === 'html2png') {
    // html2png <htmlFile> <out.png> [width] [dpr]
    const htmlPath = argv[1], outPng = argv[2];
    const width = Number(argv[3] || 1240), dpr = Number(argv[4] || 2);
    const html = fs.readFileSync(htmlPath, 'utf8');
    const nt = await c.send('Target.createTarget', { url: 'about:blank' });
    const at = await c.send('Target.attachToTarget', { targetId: nt.targetId, flatten: true });
    const sid2 = at.sessionId;
    await c.send('Page.enable', {}, sid2);
    await c.send('Emulation.setDeviceMetricsOverride', { width: width, height: 2000, deviceScaleFactor: dpr, mobile: false }, sid2);
    await c.send('Page.navigate', { url: 'data:text/html;charset=utf-8,' + encodeURIComponent(html) }, sid2);
    await new Promise(r => setTimeout(r, 900));
    const m = await c.send('Runtime.evaluate', { expression: 'Math.ceil(document.body.getBoundingClientRect().height)', returnByValue: true }, sid2);
    const h = Math.min(6000, Math.max(40, m.result.value + 6));
    await c.send('Emulation.setDeviceMetricsOverride', { width: width, height: h, deviceScaleFactor: dpr, mobile: false }, sid2);
    await new Promise(r => setTimeout(r, 400));
    const shot = await c.send('Page.captureScreenshot', { format: 'png' }, sid2);
    fs.mkdirSync(require('path').dirname(require('path').resolve(outPng)), { recursive: true });
    fs.writeFileSync(outPng, Buffer.from(shot.data, 'base64'));
    await c.send('Target.closeTarget', { targetId: nt.targetId });
    console.log(JSON.stringify({ out: require('path').resolve(outPng), w: width, h: h, bytes: fs.statSync(outPng).size }));
  } else if (argv[0] === 'evalurl') {
    // evalurl <urlSubstr> <jsFile>
    const sub = argv[1];
    const tg = (await c.send('Target.getTargets')).targetInfos
      .filter(t => t.type === 'page' && (t.url || '').includes(sub));
    if (!tg.length) { console.error('no page matches ' + sub); process.exit(4); }
    const ap = await c.send('Target.attachToTarget', { targetId: tg[0].targetId, flatten: true });
    const sid = ap.sessionId;
    const code = fs.readFileSync(argv[2], 'utf8');
    const r = await c.send('Runtime.evaluate', { expression: code, returnByValue: true, awaitPromise: true, userGesture: true }, sid);
    if (r.exceptionDetails) { console.error('EXCEPTION ' + JSON.stringify(r.exceptionDetails).slice(0, 600)); process.exit(3); }
    console.log(JSON.stringify({ target: tg[0].url.slice(0, 90), value: r.result.value }, null, 1));
  } else if (argv[0] === 'ifevalurl') {
    // ifevalurl <pageUrlSubstr> <frameUrlSubstr> <jsFile>
    const psub = argv[1], fsub = argv[2];
    const pg = (await c.send('Target.getTargets')).targetInfos
      .filter(t => t.type === 'page' && (t.url || '').includes(psub));
    if (!pg.length) { console.error('no page matches ' + psub); process.exit(4); }
    const ap = await c.send('Target.attachToTarget', { targetId: pg[0].targetId, flatten: true });
    const sid = ap.sessionId;
    await c.send('Page.enable', {}, sid);
    const ft = await c.send('Page.getFrameTree', {}, sid);
    const frames = [];
    (function walk(n) { if (!n) return; frames.push(n.frame); (n.childFrames || []).forEach(walk); })(ft.frameTree);
    const fr = frames.find(f => (f.url || '').includes(fsub));
    if (!fr) { console.error('no frame matches ' + fsub + ' | frames: ' + frames.map(f => (f.url||'').slice(0,60)).join(' ; ')); process.exit(5); }
    const w = await c.send('Page.createIsolatedWorld', { frameId: fr.id, worldName: 'rea' }, sid);
    const code = fs.readFileSync(argv[3], 'utf8');
    const r = await c.send('Runtime.evaluate', { expression: code, returnByValue: true, awaitPromise: true, userGesture: true, contextId: w.executionContextId }, sid);
    if (r.exceptionDetails) { console.error('EXCEPTION ' + JSON.stringify(r.exceptionDetails).slice(0, 600)); process.exit(3); }
    console.log(JSON.stringify({ page: pg[0].url.slice(0, 80), frame: fr.url.slice(0, 80), value: r.result.value }, null, 1));
  } else if (argv[0] === 'evalframe') {
    // evalframe <pageUrlSubstr> <frameUrlSubstr> <jsFile>  —— 多标签时自动挑有该 frame 的那个
    const psub = argv[1], fsub = argv[2];
    const cands = (await c.send('Target.getTargets')).targetInfos
      .filter(t => t.type === 'page' && (t.url || '').includes(psub));
    if (!cands.length) { console.error('no page matches ' + psub); process.exit(4); }
    let sid = null, fr = null, frames = [], pageUrl = '';
    for (const pg of cands) {
      const ap = await c.send('Target.attachToTarget', { targetId: pg.targetId, flatten: true });
      const s = ap.sessionId;
      await c.send('Page.enable', {}, s);
      await c.send('Runtime.enable', {}, s);
      const ft = await c.send('Page.getFrameTree', {}, s);
      const fs2 = [];
      (function walk(n) { if (!n) return; fs2.push(n.frame); (n.childFrames || []).forEach(walk); })(ft.frameTree);
      const hit = fs2.find(f => (f.url || '').includes(fsub));
      if (hit) { sid = s; fr = hit; frames = fs2; pageUrl = pg.url || ''; break; }
      try { await c.send('Target.detachFromTarget', { sessionId: s }); } catch (e) {}
    }
    if (!sid) { console.error('no frame matches ' + fsub + ' in ' + cands.length + ' page(s)'); process.exit(5); }
    await new Promise(r => setTimeout(r, 1200));
    const evs = (global.__events || []).filter(e => e.method === 'Runtime.executionContextCreated');
    const ctxs = evs.map(e => e.params.context).filter(c2 => c2.auxData && c2.auxData.frameId === fr.id);
    const main = ctxs.find(c2 => c2.auxData.isDefault) || ctxs[0];
    if (!main) { console.error('no execution context for frame'); process.exit(6); }
    const code = fs.readFileSync(argv[3], 'utf8');
    const r = await c.send('Runtime.evaluate', { expression: code, returnByValue: true, awaitPromise: true, userGesture: true, contextId: main.id }, sid);
    if (r.exceptionDetails) { console.error('EXCEPTION ' + JSON.stringify(r.exceptionDetails).slice(0, 700)); process.exit(3); }
    console.log(JSON.stringify({ page: pageUrl.slice(0, 70), frame: fr.url.slice(0, 70), ctx: main.id, value: r.result.value }, null, 1));
  } else if (argv[0] === 'savenb') {
    // savenb <pageSubstr> <frameSubstr> <jsFile> <outFile>
    const psub = argv[1], fsub = argv[2], outFile = argv[4];
    const pg = (await c.send('Target.getTargets')).targetInfos
      .filter(t => t.type === 'page' && (t.url || '').includes(psub));
    if (!pg.length) { console.error('no page'); process.exit(4); }
    const ap = await c.send('Target.attachToTarget', { targetId: pg[0].targetId, flatten: true });
    const sid = ap.sessionId;
    await c.send('Page.enable', {}, sid);
    await c.send('Runtime.enable', {}, sid);
    const ft = await c.send('Page.getFrameTree', {}, sid);
    const frames = [];
    (function walk(n) { if (!n) return; frames.push(n.frame); (n.childFrames || []).forEach(walk); })(ft.frameTree);
    const fr = frames.find(f => (f.url || '').includes(fsub));
    if (!fr) { console.error('no frame'); process.exit(5); }
    await new Promise(r => setTimeout(r, 1000));
    const evs = (global.__events || []).filter(e => e.method === 'Runtime.executionContextCreated');
    const ctxs = evs.map(e => e.params.context).filter(c2 => c2.auxData && c2.auxData.frameId === fr.id);
    const main = ctxs.find(c2 => c2.auxData.isDefault) || ctxs[0];
    const code = fs.readFileSync(argv[3], 'utf8');
    const r = await c.send('Runtime.evaluate', { expression: code, returnByValue: true, awaitPromise: true, userGesture: true, contextId: main.id }, sid);
    if (r.exceptionDetails) { console.error('EXCEPTION ' + JSON.stringify(r.exceptionDetails).slice(0, 500)); process.exit(3); }
    const v = typeof r.result.value === 'string' ? r.result.value : JSON.stringify(r.result.value);
    fs.writeFileSync(outFile, v);
    console.log(JSON.stringify({ out: require('path').resolve(outFile), bytes: fs.statSync(outFile).size }));
  } else if (argv[0] === 'clicktext') {
    // clicktext <pageSubstr> <exactText>  —— 点页面里文本完全等于该值的最内层元素
    const sub = argv[1], want = argv[2];
    const pg = (await c.send('Target.getTargets')).targetInfos.filter(t => t.type === 'page' && (t.url || '').includes(sub));
    if (!pg.length) { console.error('no page'); process.exit(4); }
    const ap = await c.send('Target.attachToTarget', { targetId: pg[0].targetId, flatten: true });
    const js = '(() => { const n = t => (t||"").replace(/\\s+/g," ").trim();' +
      ' const el = Array.from(document.querySelectorAll("button,a,span,div"))' +
      '   .filter(e => n(e.innerText) === ' + JSON.stringify(want) + ' && e.children.length === 0).pop();' +
      ' if (!el) return {err:"not found"}; el.click(); return {clicked:true}; })()';
    const r = await c.send('Runtime.evaluate', { expression: js, returnByValue: true, userGesture: true }, ap.sessionId);
    console.log(JSON.stringify(r.result.value));
  } else if (argv[0] === 'clickcard') {
    // clickcard <pageSubstr> <cardContains> [btnText=实训] —— 找到含该名称的卡片，点其按钮
    const sub = argv[1], name = argv[2], btnText = argv[3] || '实训';
    const pg = (await c.send('Target.getTargets')).targetInfos.filter(t => t.type === 'page' && (t.url || '').includes(sub));
    if (!pg.length) { console.error('no page'); process.exit(4); }
    const ap = await c.send('Target.attachToTarget', { targetId: pg[0].targetId, flatten: true });
    const js = '(() => { const n = t => (t||"").replace(/\\s+/g," ").trim();' +
      ' const cards = Array.from(document.querySelectorAll("div,li,section"))' +
      '   .filter(e => n(e.innerText).includes(' + JSON.stringify(name) + ') && n(e.innerText).length < 200);' +
      ' if (!cards.length) return {err:"card not found"}; const card = cards[cards.length-1];' +
      ' card.scrollIntoView({block:"center"});' +
      ' const btn = Array.from(card.querySelectorAll("button,a,span,div"))' +
      '   .filter(e => n(e.innerText) === ' + JSON.stringify(btnText) + ' && e.children.length === 0).pop();' +
      ' if (!btn) return {err:"button not found"}; btn.click(); return {clicked:true, card:n(card.innerText).slice(0,60)}; })()';
    const r = await c.send('Runtime.evaluate', { expression: js, returnByValue: true, userGesture: true }, ap.sessionId);
    console.log(JSON.stringify(r.result.value));
  } else if (argv[0] === 'confirmmodal') {
    // confirmmodal <pageSubstr-or-frameSub> <buttonContains>  —— 在 iframe 的默认世界点确认弹窗
    const sub = argv[1], want = argv[2];
    const pg = (await c.send('Target.getTargets')).targetInfos.filter(t => t.type === 'page' && (t.url || '').includes(sub));
    if (!pg.length) { console.error('no page'); process.exit(4); }
    const ap = await c.send('Target.attachToTarget', { targetId: pg[0].targetId, flatten: true });
    const sid = ap.sessionId;
    await c.send('Page.enable', {}, sid);
    await c.send('Runtime.enable', {}, sid);
    const ft = await c.send('Page.getFrameTree', {}, sid);
    const frames = [];
    (function walk(n) { if (!n) return; frames.push(n.frame); (n.childFrames || []).forEach(walk); })(ft.frameTree);
    const fr = frames.find(f => (f.url || '').includes('vnc.educoder.net')) || frames[0];
    await new Promise(r => setTimeout(r, 900));
    const evs = (global.__events || []).filter(e => e.method === 'Runtime.executionContextCreated');
    const ctxs = evs.map(e => e.params.context).filter(c2 => c2.auxData && c2.auxData.frameId === fr.id);
    const main = ctxs.find(c2 => c2.auxData.isDefault) || ctxs[0];
    const js = '(() => { const d = document.querySelector(".modal-dialog"); if (!d) return {err:"no dialog"};' +
      ' const b = Array.from(d.querySelectorAll("button")).filter(x => (x.innerText||"").includes(' + JSON.stringify(want) + ')).pop();' +
      ' if (!b) return {err:"no button", buttons: Array.from(d.querySelectorAll("button")).map(x=>x.innerText.trim())};' +
      ' const label = b.innerText.trim(); b.click(); return {clicked: label}; })()';
    const r = await c.send('Runtime.evaluate', { expression: js, returnByValue: true, userGesture: true, contextId: main.id }, sid);
    console.log(JSON.stringify(r.result.value));
  } else if (argv[0] === 'closeurl') {
    // closeurl <urlSubstr>  —— 关掉所有匹配的标签页（清理重复标签）
    const sub = argv[1];
    const tgs = (await c.send('Target.getTargets')).targetInfos
      .filter(t => t.type === 'page' && (t.url || '').includes(sub));
    for (const t of tgs) { try { await c.send('Target.closeTarget', { targetId: t.targetId }); } catch (e) {} }
    console.log(JSON.stringify({ closed: tgs.length, sub: sub }));
  } else { console.error('unknown'); process.exit(1); }
  c.close();
})().catch(e => { console.error('ERR ' + e.message); process.exit(1); });