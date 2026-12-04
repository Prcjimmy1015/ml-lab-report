(() => {
  const j = window.Jupyter;
  const nb = j.notebook;
  const ks = nb.kernel_selector;
  const k = nb.kernel;
  const dlg = Array.from(document.querySelectorAll('.modal-dialog, .notification_widget, #notification_area li'))
    .map(e => (e.innerText || '').replace(/\s+/g,' ').trim()).filter(Boolean).slice(0, 4);
  let ksInfo = null;
  try { ksInfo = { current: ks.current_kernel_name, list: (ks.kernelspecs || []).length }; } catch (e) { ksInfo = { err: String(e).slice(0,60) }; }
  return {
    kernelStatus: k ? (k.status || 'empty') : 'null',
    kernelName: k ? k.name : null,
    wsReady: k && k.ws ? (k.ws.readyState || 'no-ws') : 'no-ws',
    ks: ksInfo,
    dialogs: dlg,
    firstCellOut: (nb.get_cells().filter(c=>c.cell_type==='code')[0].output_area || {}).outputs ? nb.get_cells().filter(c=>c.cell_type==='code')[0].output_area.outputs.length : null
  };
})()