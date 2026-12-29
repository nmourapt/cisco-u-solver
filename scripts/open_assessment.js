(()=>{
  const lis=[...document.querySelectorAll('cu-track-menu cu-track-li')];
  for(const li of lis){
    const a=li.querySelector('cu-track-sub-li[data-type=assessments]');
    if(a && a.getAttribute('progress')!=='100'){
      a.click();
      return 'clicked '+li.querySelector('[data-cy=track-name-lp]')?.innerText.trim()+' (assessment progress '+a.getAttribute('progress')+')';
    }
  }
  return 'none incomplete';
})()
