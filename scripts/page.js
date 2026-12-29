JSON.stringify({
  url:location.href,
  title:document.title,
  h:document.querySelector('h1')?.innerText,
  text:document.body.innerText.slice(0,2500),
  btns:[...document.querySelectorAll('button,a')].map(b=>b.innerText.trim()).filter(Boolean).slice(0,40)
})
