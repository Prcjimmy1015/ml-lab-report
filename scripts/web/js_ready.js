(() => ({
  len: (document.body.innerText || '').length,
  iframes: Array.from(document.querySelectorAll('iframe')).map(f => (f.src||'').slice(0,80)),
  title: document.title
}))()