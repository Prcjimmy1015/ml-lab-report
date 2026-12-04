(async () => {
  const r = await fetch('/classrooms/o25xc8tl/common_homework/4229923/detail', { credentials: 'same-origin' });
  const t = await r.text();
  return { status: r.status, len: t.length, head: t.slice(0, 220) };
})()