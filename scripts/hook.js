(()=>{
  if(window.__capInstalled) return 'already';
  try{localStorage.setItem('__cap','[]')}catch(e){}
  window.__capInstalled=true;
  window.__cap=[];
  function rec(o){
    try{
      window.__cap.push(o);
      localStorage.setItem('__cap',JSON.stringify(window.__cap.slice(-40)));
    }catch(e){}
  }
  const of=window.fetch;
  window.fetch=function(...a){
    return of.apply(this,a).then(r=>{
      try{
        const u=(a[0]&&a[0].url)||String(a[0]);
        const m=(a[1]&&a[1].method)||'GET';
        const body=a[1]&&a[1].body?String(a[1].body).slice(0,2000):'';
        r.clone().text().then(t=>rec({k:'fetch',m,u,body,status:r.status,t:t.slice(0,200000)}));
      }catch(e){}
      return r;
    });
  };
  const ox=XMLHttpRequest.prototype.open,os=XMLHttpRequest.prototype.send;
  XMLHttpRequest.prototype.open=function(m,u,...r){this.__m=m;this.__u=u;return ox.call(this,m,u,...r)};
  XMLHttpRequest.prototype.send=function(b){
    this.addEventListener('load',()=>{
      try{rec({k:'xhr',m:this.__m,u:this.__u,body:b?String(b).slice(0,2000):'',status:this.status,t:String(this.responseText).slice(0,200000)})}catch(e){}
    });
    return os.call(this,b);
  };
  return 'installed';
})()
