(() => {
  const j = window.Jupyter; if (!j) return {err:'no Jupyter'};
  const codes = j.notebook.get_cells().filter(c => c.cell_type === 'code');
  const k = j.notebook.kernel;
  const st = k ? (k.status || 'empty') : 'null';
  const before = codes.slice(-2).map(c => (c.output_area ? c.output_area.outputs.length : 0));
  if (st === 'idle' || st === 'busy') {
    j.notebook.execute_cells([codes.length - 2, codes.length - 1]);
    return { kernel: st, action: 'exec-tail', before: before };
  }
  j.notebook.execute_cells([0]);
  return { kernel: st, action: 'start-kernel', before: before };
})()