(() => {
  const norm = t => (t || '').replace(/\s+/g, ' ').trim();
  const btn = Array.from(document.querySelectorAll('a,button,span,div'))
    .find(e => norm(e.innerText) === '继续挑战' && e.children.length === 0);
  if (!btn) return { err: 'not found', cands: Array.from(document.querySelectorAll('*')).map(e=>norm(e.innerText)).filter(t=>t.includes('挑战')).slice(0,5) };
  btn.click();
  return { clicked: true };
})()