(()=>{
  const b=[...document.querySelectorAll('button,a')].find(x=>x.innerText.trim()==='Retake Assessment');
  if(!b) return 'no Retake Assessment button';
  b.click();
  return 'clicked Retake Assessment';
})()
