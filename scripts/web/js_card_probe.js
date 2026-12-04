(() => {
  const norm = t => (t || '').replace(/\s+/g, ' ').trim();
  const name = '实验2 数据降维与回归分析（第1次）';
  const cards = Array.from(document.querySelectorAll('div,li,section'))
    .filter(el => norm(el.innerText).includes(name) && norm(el.innerText).length < 200);
  if (!cards.length) return { err: 'card not found' };
  const card = cards[cards.length - 1];
  const attrs = Array.from(card.attributes).map(a => a.name + '=' + a.value).slice(0, 12);
  // 顺着 React fiber 找 props 里的 task 相关字段
  const keys = new Set();
  const walk = (node, depth) => {
    if (depth > 6 || !node) return;
    const k = Object.keys(node).find(x => x.startsWith('__reactProps'));
    if (k && node[k]) {
      for (const p of Object.keys(node[k])) keys.add(p);
      const v = node[k];
      for (const p of Object.keys(v)) { if (typeof v[p] === 'string' || typeof v[p] === 'number') keys.add(p + '=' + v[p]); }
    }
    Array.from(node.children || []).forEach(c => walk(c, depth + 1));
  };
  walk(card, 0);
  return { attrs: attrs, props: Array.from(keys).filter(x => /task|id/i.test(x)).slice(0, 25) };
})()