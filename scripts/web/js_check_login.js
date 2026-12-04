(() => ({
  title: document.title,
  url: location.href,
  logged: !/登录\s*\/\s*注册/.test(document.body.innerText || ''),
  bodyLen: (document.body.innerText || '').length,
  hasList: (document.body.innerText || '').includes('实训'),
}))()