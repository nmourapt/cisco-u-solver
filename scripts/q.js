(()=>{
  const h=document.querySelector('h1')?.innerText.trim();
  const form=document.querySelector('form');
  const stem=form?.previousElementSibling?.innerText.trim()||'';
  const opts=[...document.querySelectorAll('form li')].map(li=>li.innerText.trim());
  const types=[...document.querySelectorAll('form input')].map(i=>i.type);
  const btns=[...document.querySelectorAll('button')].map(b=>b.innerText.trim()).filter(Boolean);
  return JSON.stringify({h,stem,opts,types,btns,url:location.href});
})()
