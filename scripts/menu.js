(()=>{
  const out=[];
  document.querySelectorAll('cu-track-menu cu-track-li').forEach((li,idx)=>{
    const track=li.querySelector('[data-cy=track-name-lp]')?.innerText.trim();
    const items=[...li.querySelectorAll('cu-track-sub-li')].map(x=>({
      t:x.querySelector('span[slot=title]')?.innerText.trim(),
      type:x.getAttribute('data-type'),
      prog:x.getAttribute('progress')
    }));
    out.push({index:idx,track,prog:li.getAttribute('progress'),items});
  });
  return JSON.stringify(out);
})()
