(() => {
  const j = window.Jupyter;
  const codes = j.notebook.get_cells().filter(c => c.cell_type === 'code');
  return codes.slice(-2).map(c => ({
    src: String(c.get_text()).slice(0, 60),
    outs: (c.output_area ? c.output_area.outputs.map(o => o.output_type + ':' + (o.ename || (o.text ? String(o.text).slice(0,60) : ''))) : [])
  }));
})()