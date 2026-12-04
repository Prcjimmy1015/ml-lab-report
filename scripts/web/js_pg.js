(() => ({
  title: document.title,
  url: location.href,
  iframes: Array.from(document.querySelectorAll('iframe')).map(f => (f.src || '(empty)').slice(0, 110)),
  body: (document.body.innerText || '').replace(/\s+/g, ' ').slice(0, 220),
}))()