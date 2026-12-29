(()=>{
  const b=[...document.querySelectorAll('button')].find(x=>x.innerText.trim().startsWith('Begin Assessment'));
  if(!b) return 'no Begin Assessment button';
  b.click();
  return 'clicked Begin Assessment';
})()
