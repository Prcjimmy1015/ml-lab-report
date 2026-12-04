(() => {
  const btns = Array.from(document.querySelectorAll('#maintoolbar button'));
  const runAll = btns.find(b => (b.getAttribute('title')||'').includes('重新运行整个代码'));
  if (!runAll) return { err: 'runall button not found', titles: btns.map(b => b.getAttribute('title')) };
  runAll.click();
  return { clicked: true, title: runAll.getAttribute('title') };
})()