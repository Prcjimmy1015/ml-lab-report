(() => {
  const j = window.Jupyter;
  const codes = j.notebook.get_cells().filter(c => c.cell_type === 'code');
  const done = codes.filter(c => c.execution_count != null).length;
  const outs = codes.filter(c => c.output_area && c.output_area.outputs && c.output_area.outputs.length).length;
  return { kernel: j.notebook.kernel.status, code: codes.length, executed: done, withOutput: outs };
})()