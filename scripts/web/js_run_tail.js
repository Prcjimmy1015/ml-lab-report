(() => {
  const j = window.Jupyter;
  if (!j) return { err: 'no Jupyter' };
  const codes = j.notebook.get_cells().filter(c => c.cell_type === 'code');
  const idx = [codes.length - 2, codes.length - 1];
  codes.forEach((c, i) => { if (i >= codes.length - 2) c.clear_output && c.clear_output(); });
  j.notebook.execute_cells([codes.length - 2, codes.length - 1]);
  return { total: codes.length, running: idx };
})()