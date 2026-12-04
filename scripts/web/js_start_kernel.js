(() => {
  const j = window.Jupyter;
  if (!j) return { err: 'no Jupyter' };
  const codes = j.notebook.get_cells().filter(c => c.cell_type === 'code');
  const k = j.notebook.kernel;
  const before = { kernel: k ? (k.status || 'empty') : null, cells: codes.length };
  // 先跑第 1 格把内核拉起来，再跑最后两格
  j.notebook.execute_cells([0]);
  return before;
})()