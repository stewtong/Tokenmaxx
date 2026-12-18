'use strict';
// Only the Pages builder includes this renderer. The pinned study file holds numbers only.
const publicDemo=(()=>{
 const repo='https://github.com/stewtong/Tokenmaxx';
 const archive=repo+'/blob/main/research/';
 const studies={
  cross:['Sol','DSV4.1 drafts each answer. GPT-6.2 Sol reviews it. Astra takes over if a check fails.'],
  semantic:['Self-review','DSV4.1 drafts and reviews in separate calls. Astra takes over if a check fails.'],
  guarded:['Guarded','DSV4.1 handles operations and latency with extra wording checks. Astra handles failures and other work.'],
  selective:['Selective','DSV4.1 handles operations and latency with format checks. Astra handles failures and other work.'],
  language:['Judgment','DSV4.1 drafts every answer. Astra takes over when format or quote checks fail.'],
  verified:['Verified','A local program checks each DSV4.1 result and calls Astra on failure. Code alone solved every task.'],
  daily:['Daily','DSV4.1 handles endpoint analysis. Astra handles other work. The main comparison uses separate runs.'],
  holdout:['Holdout','DSV4.1 handles load analysis. Astra handles other work. This tests the Field selection on new tasks.'],
  field:['Field','The study chose a route for each workflow using the same tasks it scored. Savings are exploratory.'],
  pilot:['Pilot','DSV4.1 alone on fictional issue logs. This test checks the harness only.']
 };
 const open=['language','selective','guarded','semantic','cross'];
 const groups={docs:'Writing',ops:'Operations',code:'Code',research:'Research',load:'Load analysis',papers:'Paper triage',audit:'Worker checks'};
 let current='cross';
 const usd=n=>'$'+(n/1e9).toFixed(4);
 const seconds=n=>(n/1000).toFixed(2)+'s';
 const saving=c=>1-c.route.cost/c.astra.cost;
 const delta=c=>c.route.p90-c.astra.p90;
 const passes=c=>c.route.correct-c.astra.correct;
 const signed=n=>(n>0?'+':'')+n;
 const result=k=>{const s=data.studies[k];return s.primary||s.selected_in_sample||s.solo};
 const evidence=()=>'<p>The usage charts and run explorer use fictional records. Token Cup shows published experiment totals, including a synthetic pilot. The date filter only changes the usage views.</p><p>Costs use public token rates, including the Token Factory Flash 1017 proxy for dedicated DSV4.1. They exclude infrastructure, subscriptions and offline grading.</p><p><a href="'+archive+'methodology.md">Read the methods on GitHub</a></p>';
 function decorate(){
  const cup=view==='cup', meta=document.querySelector('.heading .meta');
  meta.textContent=cup?'Published results · '+Object.keys(data.studies).length+' studies · Independent of demo usage':'Synthetic usage · '+meta.textContent;
  $('source').textContent=cup?'Research':'Demo';
  $('coverage').textContent='About the data';
  $('source').onclick=$('coverage').onclick=()=>modal('About the data',evidence());
  $('foot').innerHTML='<a href="'+repo+'">Tokenmaxx on GitHub</a>';
 }
 function preview(){
  return '<div class="box spotlight">'+icon('cup')+'<div><b>Token Cup · Published research</b><p>Astra alone had the most passing answers in all five open-ended studies.</p></div>'+link('Explore results','cup')+'</div>';
 }
 function metric(title,main,note,detail){
  return '<div class="box pad outcome"><h3>'+title+'</h3><strong>'+main+'</strong><b>'+note+'</b><p>'+detail+'</p></div>';
 }
 function comparison(c,d){
  const a=c.astra,r=c.route,s=saving(c),p=passes(c),t=delta(c);
  const n=d.tasks*d.repeats;
  const costs=c.savings95?'95% savings interval from '+c.savings95.map(x=>pct(x,1)).join(' to '):'Exploratory estimate';
  const times=c.p90_change95_ms?'95% change interval from '+c.p90_change95_ms.map(seconds).join(' to '):'90% of responses finished by this time';
  const grades=c.accuracy?'Only Astra passes on at most '+pct(c.accuracy.upper,1)+' of tasks (95% upper bound)':'Matched responses across both repeats';
  return '<div class="strip">'+
   metric('Estimated token cost',pct(Math.abs(s),1)+(s<0?' more':' less'),usd(r.cost)+' vs '+usd(a.cost)+' for Astra',costs)+
   metric('Passed review',p===0?'Equal counts':Math.abs(p)+(p<0?' fewer':' more'),r.correct+' vs '+a.correct+' for Astra out of '+n,grades)+
   metric('Response time · p90',t===0?'No change':seconds(Math.abs(t))+(t>0?' slower':' faster'),seconds(r.p90)+' vs '+seconds(a.p90)+' for Astra',times)+'</div>';
 }
 function bars(c,d){
  const max=Math.max(c.route.cost,c.astra.cost), f=d.fallbacks;
  const parts=f?[[f.firstCost,'First answers'],[d.reviewer?.cost||0,'Review'],[f.extraCost,'Fallback']].filter(([v])=>v):[[c.route.cost,'Route']];
  const bar=(name,value,items)=>'<div class="barTitle">'+name+'<b>'+usd(value)+'</b></div><div class="costBar">'+items.map(([v,label],i)=>'<i class="part'+i+'" style="width:'+100*v/max+'%" title="'+label+' '+usd(v)+'"></i>').join('')+'</div>';
  return '<div class="bars">'+bar('Astra alone',c.astra.cost,[[c.astra.cost,'Astra']])+bar(current==='cross'?'DSV4.1 + Sol review':studies[current][0],c.route.cost,parts)+
   (f?'<div class="costKey">'+parts.map(([v,label],i)=>'<span><i class="part'+i+'"></i>'+label+' '+usd(v)+'</span>').join('')+'</div>':'')+'</div>';
 }
 function summary(){
  const entries=open.map(k=>{
   const c=result(k);
   return ['<button class="studyLink" data-study="'+k+'" aria-pressed="'+(current===k)+'">'+studies[k][0]+'</button>',pct(saving(c),1),c.route.correct+' / '+c.astra.correct,signed(passes(c)),(delta(c)>0?'+':'')+seconds(delta(c))];
  });
  return '<section class="box">'+cap('Open-ended tasks','<span class="mut">Each route faced its own Astra control</span>')+
   table(['Study','Savings','Passes vs Astra','Pass difference','p90 change'],entries)+
   '<p class="explain">Each study used 100 different tasks. One AI grader scored the answers without seeing which model wrote them. Fewer answers passed on every candidate route than on Astra alone. A negative savings figure means the route cost more. Positive time means slower.</p></section>';
 }
 function detail(d){
  if(!d.workflows)return '';
  const rows=Object.entries(d.workflows).map(([k,c])=>[groups[k],c.observations,pct(saving(c),1),c.route.correct+' / '+c.astra.correct,(delta(c)>0?'+':'')+seconds(delta(c))]);
  return '<section class="box">'+cap(studies[current][0]+' by workflow')+table(['Workflow','Pairs','Savings','Passes vs Astra','p90 change'],rows)+'</section>';
 }
 function cup(){
  const d=data.studies[current], c=result(current), name=studies[current][0];
  const options=Object.keys(studies).map(k=>'<option value="'+k+'" '+(k===current?'selected':'')+'>'+studies[k][0]+'</option>').join('');
  const title=current==='cross'?'Sol review':name;
  const status=open.includes(current)?'No Cup awarded':current==='pilot'?'Synthetic pilot':current==='field'?'In-sample selection':current==='verified'?'Exact answers':'Matched comparison';
  return '<div class="headrow"><label class="studyLabel">Study <select id="study">'+options+'</select></label><a class="action" href="'+archive+'results/README.md">All comparisons on GitHub'+icon('right')+'</a></div>'+
   '<div class="hero studyHero"><div><span class="gold">'+icon('cup')+status+'</span><h2>'+title+' vs Astra</h2><p>'+studies[current][1]+'</p><span>'+d.tasks+' tasks'+(d.repeats>1?' × '+d.repeats+' runs':'')+(d.fallbacks?' · '+d.fallbacks.fallbacks+' Astra fallbacks':'')+'</span></div>'+bars(c,d)+'</div>'+
   comparison(c,d)+summary()+detail(d)+
   '<div class="box pad"><h2>How to read the results</h2><p>Costs include all attempts at public token rates. Dedicated DSV4.1 uses Flash 1017 pricing as a proxy. These estimates exclude infrastructure and offline grading. The p90 time includes checks and fallback. Equal pass counts alone cannot establish equal quality.</p><a class="action" href="'+archive+'methodology.md">Methods and uncertainty'+icon('right')+'</a></div>';
 }
 function change(id,value,jump=false){
  if(id!=='study'||!Object.hasOwn(studies,value))return false;
  current=value;render();$('study').focus({preventScroll:true});
  if(jump)window.scrollTo(0,0);
  return true;
 }
 return {decorate,preview,cup,change};
})();
