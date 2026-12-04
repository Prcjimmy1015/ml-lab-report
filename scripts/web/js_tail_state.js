(() => {
  const j = window.Jupyter;
  const codes = j.notebook.get_cells().filter(c => c.cell_type === 'code');
  const k = j.notebook.kernel;
  return {
    kernel: k ? (k.status || 'empty') : 'null',
    tail: codes.slice(-2).map(c => ({
      outs: (c.output_area ? c.output_area.outputs : []).map(o => o.output_type + ':' + String(o.text || (o.data && (o.data['text/plain'] || '')) || o.ename || '').slice(0, 80)),
      count: c.execution_count
    }))
  };
})()