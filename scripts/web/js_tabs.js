(() => ({
  tabs: Array.from(document.querySelectorAll('.ant-menu-item, .ant-tabs-tab, [role=tab]')).map(e => (e.innerText||'').trim()).filter(Boolean).slice(0, 15),
  hasTable: document.querySelectorAll('table').length,
  listItems: document.querySelectorAll('li, .ant-list-item').length
}))()