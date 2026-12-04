(() => {
  const norm = t => (t || '').replace(/\s+/g, ' ').trim();
  // 勾选“全选”，再点“关闭实训”
  const all = Array.from(document.querySelectorAll('label,span,input,div'))
    .find(e => norm(e.innerText || '') === '全选');
  let checked = false;
  if (all) { const cb = all.querySelector ? all.querySelector('input[type=checkbox]') : null; if (cb) { cb.click(); checked = true; } else { all.click(); checked = true; } }
  const btn = Array.from(document.querySelectorAll('button')).find(b => /关闭实训/.test(norm(b.innerText)));
  if (btn) btn.click();
  return { checkedAll: checked, clickedClose: !!btn };
})()