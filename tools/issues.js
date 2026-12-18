'use strict';
// The public builder validates all keys and numeric fields before embedding the data.
const issues500=(()=>{
 const names={adaptive:'Adaptive',forecast:'Forecast',correct:'Correctness'};
 const notes={
  adaptive:'Choose DSV4.1 with thinking on or off, or send the issue directly to Astra. A failed text check adds a second call.',
  forecast:'Send likely fallbacks straight to Astra. This avoided 30 of 47 fallbacks, but also skipped 84 correct drafts and two wrong ones.',
  correct:'Predict draft correctness before calling DSV4.1. This offline replay tried just 19 drafts. Even free drafts on those issues could save only 3.22% with unchanged calls held fixed.'
 };
 let route='adaptive',control='independent',scenario='rejected';
 const money=n=>'$'+(n/1e9).toFixed(2);
 const percent=v=>(v*100).toFixed(2)+'%';
 const ms=n=>(n>0?'+':'')+n+' ms';
 const sec=n=>(n/1000).toFixed(3)+' s';
 const button=(group,k,title,on)=>'<button type="button" data-issue="'+group+'" id="ix-'+k+'" aria-pressed="'+(k===on)+'">'+title+'</button>';
 function view(d,archive){
  const a=d.baseline, r=d[route], c=r[control], fixed=control==='fixed';
  const saving=x=>1-x.cost/a.cost;
  const loss=data.lossBounds[route+control],delta=c.p90-a.p90;
  const metric=(title,num,note)=>'<div><span>'+title+'</span><strong>'+num+'</strong><span>'+note+'</span></div>';
  const controls=button('control','independent','Independent Astra',control)+button('control','fixed','Hold direct calls fixed',control);
  const score=(k)=>{
   const x=d[k][control],s=saving(x);
   return button('route',k,'<span>'+names[k]+'<small>'+(k==='correct'?'Offline replay':k==='forecast'?'Primary test':'Control route')+'</small></span>'+
    '<span class="ixbar"><i style="width:'+200*s+'%"></i></span><b>'+percent(s)+'</b><span>'+x.passed+'</span><span>'+ms(x.p90-a.p90)+'</span>',route);
  };
  const check=(label,pass,value)=>'<div><b class="'+(pass?'ixok':'ixfail')+'">'+(pass?'Pass':'Miss')+'</b><span>'+label+'</span><strong>'+value+'</strong></div>';
  const h=d.hindsight[scenario];
  return '<section class="ixhero"><div class="ixrow"><span class="ixstamp">'+icon('cup')+' Issues 500 &nbsp; / &nbsp; No Cup awarded</span><span>'+(fixed?'Sensitivity check':route==='correct'?'Offline development replay':'Measured calls · Reconstructed paths')+'</span></div>'+
   '<div class="ixnumbers" aria-live="polite">'+metric(names[route]+' · Estimated savings',percent(saving(c)),money(a.cost-c.cost)+' saved on '+money(a.cost)+' at public rates')+
   metric('Correct out of 500',c.passed+' vs '+a.passed,c.lost+' lost passes · '+c.gained+' gained')+
   metric('Change in p90 time',ms(delta),sec(c.p90)+' vs '+sec(a.p90)+' for Astra')+'</div>'+
   '<p>'+ (fixed?'This check reuses the reference on direct Astra decisions. It isolates the cost of switching routes.':
    route==='adaptive'?'Adaptive cost less than Astra alone. It answered two fewer issues correctly and took longer at p90.':
    route==='forecast'?'Forecast answered three fewer correctly. Its observed speed gain was too small to rule out a slowdown.':
    'The second Astra sample accounts for most of the savings. Holding direct calls fixed reduces savings to '+percent(saving(r.fixed))+'.')+'</p></section>'+
   '<div class="ixgrid"><section class="box pad ixcard"><div class="ixrow"><h2>Compare routes</h2><div class="ixswitch" role="group" aria-label="Astra comparison">'+controls+'</div></div>'+
   '<div class="ixchart"><div class="ixcols"><span>Route</span><span class="ixaxis">15.1% target</span><span>Saved</span><span>Correct</span><span>p90 change</span></div>'+
   Object.keys(names).map(score).join('')+'</div><p>Choose a route to inspect its checks. '+(fixed?'Fallback still uses a separate Astra call.':'The route and the reference use separate Astra calls, even on identical direct decisions.')+'</p></section>'+
   '<section class="box pad ixcard"><h2>'+names[route]+' · 99% bounds</h2><div class="ixchecks">'+
   check('Savings floor above 15.1%',Math.min(c.floor,saving(c))>.151,percent(c.floor))+
   check('Lost passes below 2%',loss<.02,percent(loss))+
   check('p90 increase at most 0 ms',Math.max(c.upper,delta)<=0,ms(c.upper))+
   '</div><p>All 500 finished, with zero critical errors. The speed check uses the upper bound on time added. A positive value leaves a slowdown possible.</p></section></div>'+
   '<div class="ixgrid"><section class="box pad ixcard"><h2>Where the 500 issues went</h2><p>'+notes[route]+'</p>'+
   '<div class="ixflow">'+[[500-r.tried,'Direct to Astra'],[r.tried-r.fallbacks,'Drafts kept'],[r.fallbacks,'Astra fallbacks'],[r.wrong,'Of those kept, wrong']].map(([n,t])=>'<div><strong>'+n+'</strong>'+t+'</div>').join('')+'</div>'+
   '<p>DSV4.1 drafts cost extra when Astra takes over. Each route pays for every attempt it uses. The experiment tested historical fix selection on the same issues across rounds. It did not test writing patches or unseen work.</p>'+
   '<a class="action" href="'+archive+'issues500/README.md">Methods, costs and all rounds '+icon('right')+'</a></section>'+
   '<section class="box pad ixcard"><h2>What if Adaptive knew the outcome?</h2><p>Hindsight only. Assume we can identify these issues instantly and send them straight to Astra using independent calls.</p>'+
   '<div class="ixswitch" role="group" aria-label="Hindsight scenario">'+button('scenario','rejected','Skip 47 rejections',scenario)+button('scenario','errors','Also skip 5 errors',scenario)+'</div>'+
   '<p aria-live="polite"><b>'+percent(h.savings)+' saved · '+h.passed+' correct · '+ms(h.change)+' p90</b><br>Upper p90 change '+ms(h.upper)+'. '+(scenario==='rejected'?'Five wrong drafts still got through.':'Even perfect foresight here leaves a possible slowdown.')+'</p></section></div>'+
   '<section class="box pad ixcard"><h2>How to read these estimates</h2><p>Each issue had four measured calls. We added launch-to-exit times for selected calls, including sequential fallback and local checks. The p90 is the time by which 90% finished. The correctness router reused those measurements after results were known. Prices use public OpenAI rates and Token Factory Flash 1017 as a proxy for dedicated DSV4.1. Actual bills can differ. Usage tabs use fictional data.</p></section>';
 }
 function bind(){
  for(const b of document.querySelectorAll('[data-issue]'))b.onclick=()=>{
   const id=b.id,k=id.slice(3);
   if(b.dataset.issue==='route')route=k;
   if(b.dataset.issue==='control')control=k;
   if(b.dataset.issue==='scenario')scenario=k;
   render();document.getElementById(id).focus({preventScroll:true});
  };
 }
 return {view,bind};
})();
