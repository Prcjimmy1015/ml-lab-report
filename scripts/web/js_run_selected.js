(() => {
  const j = window.Jupyter; const nb = j.notebook;
  const codes = nb.get_cells().filter(c => c.cell_type === 'code');
  const idxAll = nb.get_cells();
  const target = codes[codes.length - 2];
  const i = idxAll.indexOf(target);
  nb.select(i);
  const btn = Array.from(document.querySelectorAll('#maintoolbar button')).find(b => (b.getAttribute('title') || '') === '运行');
  let clicked = false;
  if (btn) { btn.click(); clicked = true; }
  return { selected: i, clicked: clicked, kernel: nb.kernel ? (nb.kernel.status || 'empty') : 'null' };
})()