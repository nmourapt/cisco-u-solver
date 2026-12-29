(()=>{
  const b=[...document.querySelectorAll('button,a')].find(x=>x.innerText.trim()==='Return to Learning Path Overview');
  if(!b) return 'no Return to Learning Path Overview button';
  b.click();
  return 'clicked Return to Learning Path Overview';
})()
