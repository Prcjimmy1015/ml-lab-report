(() => {
  const n = t => (t || '').replace(/\s+/g, ' ').trim();
  const out = [];
  document.querySelectorAll('div,li,section').forEach(el => {
    const t = n(el.innerText);
    if (/实验\d[^（]{0,40}（第\d+次）/.test(t) && t.length < 120 && !out.includes(t)) out.push(t);
  });
  return out.slice(0, 60);
})()