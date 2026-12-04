(() => {
  const dlg = document.querySelector('.modal-dialog');
  if (!dlg) return { err: 'no dialog' };
  const btns = Array.from(dlg.querySelectorAll('button'));
  const target = btns.find(b => (b.innerText||'').includes('重启并运行所有')) || btns[btns.length-1];
  const label = (target.innerText||'').trim();
  target.click();
  return { clicked: label, buttons: btns.map(b => (b.innerText||'').trim()) };
})()