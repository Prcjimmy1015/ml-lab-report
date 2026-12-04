(() => {
  const t = (document.body.innerText || '').replace(/\s+/g, ' ');
  return { len: t.length, head: t.slice(0, 400),
           cands: Array.from(new Set(Array.from(document.querySelectorAll('button,a,span,div'))
             .map(e => (e.innerText || '').trim())
             .filter(x => x && x.length <= 8 && /挑战|查看|提交|进入|开始/.test(x)))) };
})()