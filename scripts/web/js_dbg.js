(() => {
  const t = (document.body.innerText || '');
  return { len: t.length, hasShixun: t.includes('实训'),
           hasExp2: t.includes('实验2'),
           tail: t.replace(/\s+/g,' ').slice(-160) };
})()