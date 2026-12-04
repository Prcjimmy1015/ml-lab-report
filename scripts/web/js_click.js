(() => {
  const norm = t => (t || '').replace(/\s+/g, ' ').trim();
  const cards = Array.from(document.querySelectorAll('div,li,section'))
    .filter(el => { const t = norm(el.innerText); return t.includes('实验3 分类算法综合实验（第2次）') && t.length < 150; });
  if (!cards.length) return { err: 'card not found' };
  const card = cards[cards.length - 1];
  const btn = Array.from(card.querySelectorAll('span,button,a,div'))
    .find(e => norm(e.innerText) === '实训' && e.children.length === 0);
  if (!btn) return { err: 'btn not found', html: card.outerHTML.slice(0, 500) };
  btn.click();
  return { clicked: true, before: location.href, card: norm(card.innerText).slice(0, 60) };
})()