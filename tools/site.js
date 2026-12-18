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
 let current='language';
 const usd=n=>'$'+(n/1e9).toFixed(4);
 const seconds=n=>(n/1000).toFixed(2)+'s';
 const saving=c=>1-c.route.cost/c.astra.cost;
 const delta=c=>c.route.p90-c.astra.p90;
 const passes=c=>c.route.correct-c.astra.correct;
 const signed=n=>(n>0?'+':'')+n;
 const result=k=>{const s=data.studies[k];return s.primary||s.selected_in_sample||s.solo};
 const command='uvx --from git+https://github.com/stewtong/Tokenmaxx tokenmaxx';
 const title=k=>({language:'Format check',cross:'Sol review',semantic:'Self-review',selective:'Selective',guarded:'Guarded'})[k]||studies[k][0];
 const count=()=>sum(open,k=>data.studies[k].tasks);
 const lost=()=>open.filter(k=>passes(result(k))<0).length;
 function setup(type){
  const install=type==='install';
  const code=command+(install?'':' cup');
  const details=install?'<p>Run this in a terminal with uv and Git on macOS or Linux. It reads recent local Codex usage and opens a private report. Without sessions, you get a fictional Cup example.</p>':
   '<p>Run this with uv and Git to open a scored example and create pairs.csv locally. Each task needs two USD costs, two pass grades (0 or 1) and two times in milliseconds.</p>';
  modal(install?'Run Tokenmaxx locally':'Run your own Cup',details+
   '<div class="cmd"><code id="command">'+code+'</code><button id="copy">Copy</button></div>'+
   (install?'<p>Claude Code, Cursor and OpenCode users can choose an export file instead. Add <code>--no-open</code> for a terminal-only run.</p>':
   '<p>Replace the example rows with your results. Run the command again with the file path after <code>cup</code>. Include checks, retries and fallback in each total.</p>')+
   '<p>Only the app download needs a connection. Your data stays on your machine.</p><a class="action" href="'+repo+'#run-locally">Installation and examples'+icon('right')+'</a>');
  $('copy').onclick=async()=>{
   try{await navigator.clipboard.writeText(code);$('copy').textContent='Copied'}
   catch{const r=document.createRange();r.selectNodeContents($('command'));getSelection().removeAllRanges();getSelection().addRange(r);$('copy').textContent='Selected'}
  };
 }
 function decorate(){
  const inCup=view==='cup', meta=document.querySelector('.heading .meta');
  if(inCup){
   meta.textContent=count()+' open-ended tasks. Astra alone passed more tasks in '+lost()+' of '+open.length+' studies.';
   document.querySelector('.heading').insertAdjacentHTML('beforeend','<div class="join"><button class="outline" data-join="cup">Run your own Cup</button><button class="install" data-join="install">Install locally'+icon('right')+'</button></div>');
   for(const btn of document.querySelectorAll('[data-join]'))btn.onclick=()=>setup(btn.dataset.join);
  }else meta.textContent='Synthetic usage · '+meta.textContent;
  $('source').textContent=inCup?'Research':'Demo';
  $('coverage').textContent='About the data';
  $('source').onclick=$('coverage').onclick=()=>modal('About the data','<p>Usage charts show fictional sessions at illustrative rates. Token Cup shows the published experiment totals, including a synthetic pilot. Dates filter usage only.</p><p>Public rates include the Token Factory Flash 1017 proxy for dedicated DSV4.1. Costs exclude infrastructure, subscriptions and offline grading.</p><a class="action" href="'+archive+'methodology.md">Study methods'+icon('right')+'</a>');
  $('foot').innerHTML='<a href="'+repo+'">Tokenmaxx on GitHub</a>';
 }
 function preview(){
  // Illustrative USD per million new input, cached input and output tokens.
  const rates={Atlas:[8,.4,40],Iris:[2,.1,10],Cedar:[.3,.006,1.2]};
  const cost=(r,[i,h,o])=>((r[4]-r[5])*i+r[5]*h+r[6]*o)/1e6;
  const total=sum(rs,r=>cost(r,rates[r[2]])),base=sum(rs,r=>cost(r,rates.Atlas));
  return '<div class="strip">'+tile('Illustrative savings',money(base-total),pct(base-total,base)+' below Atlas at the same volume')+
   tile('Synthetic cost',money(total),money(base)+' if every token used Atlas')+
   '<div class="box pad"><h3>Quality and speed</h3><p>Usage alone cannot show either.</p>'+link('See the real studies','cup')+'</div></div>'+
   '<details class="box pad"><summary>Fictional rates and assumptions</summary><p>Each row uses the same token counts for both prices. These figures illustrate a rate change only.</p>'+table(['USD per million','New input','Cached input','Output'],Object.entries(rates).map(([m,v])=>[m,...v.map(x=>"$"+x)]))+'</details>';
 }
 function hero(c,d){
  const a=c.astra,r=c.route,s=saving(c),p=passes(c),t=delta(c),n=d.tasks*d.repeats;
  const status=open.includes(current)?'No Cup awarded':current==='pilot'?'Synthetic pilot':current==='field'?'In-sample selection':current==='verified'?'Exact answers':'Matched comparison';
  const options=Object.keys(studies).map(k=>'<option value="'+k+'" '+(k===current?'selected':'')+'>'+title(k)+'</option>').join('');
  const spend=usd(Math.abs(a.cost-r.cost))+(s>=0?' saved':' extra');
  const quality=p===0?'Equal passes':Math.abs(p)+(p<0?' fewer passes':' more passes');
  const speed=t===0?'Same p90':seconds(Math.abs(t))+(t>0?' slower':' faster');
  const metric=(label,value,note,tone)=>'<div class="score"><span>'+label+'</span><strong class="'+tone+'">'+value+'</strong><span>'+note+'</span></div>';
  const bar=(label,cost,scale,parts)=>'<div class="barTitle">'+label+'<b>'+usd(cost)+'</b></div><div class="costBar">'+parts.map(([v,i])=>'<i class="part'+i+'" style="width:'+100*v/scale+'%"></i>').join('')+'</div>';
  const f=d.fallbacks,max=Math.max(a.cost,r.cost);
  const parts=f?[[f.firstCost,0,'First calls'],[d.reviewer?.cost||0,1,'Review'],[f.extraCost,2,'Fallback']].filter(([v])=>v):[[r.cost,0,'Route']];
  return '<section class="hero race"><div class="raceTop"><span class="gold">'+icon('cup')+status+'</span><label>Study <select id="study">'+options+'</select></label></div>'+
   '<div class="raceBody"><div class="lead"><h2>'+(current==='language'?'DSV4.1 with format checks':title(current))+' vs Astra alone</h2><strong>'+pct(Math.abs(s),1)+(s<0?' higher cost':' savings')+'</strong><p>'+spend+' across '+n+' pairs at public token rates</p></div>'+
   '<div class="bars">'+bar('Astra alone',a.cost,max,[[a.cost,3]])+bar(title(current),r.cost,max,parts)+
   (f?'<div class="costKey">'+parts.map(([v,i,label])=>'<span><i class="part'+i+'"></i>'+label+' '+usd(v)+'</span>').join('')+'</div>':'')+'</div></div>'+
   '<div class="raceMetrics">'+metric('Quality',quality,r.correct+' vs '+a.correct+' out of '+n,p<0?'loss':'')+
   metric('Time at p90',speed,seconds(r.p90)+' vs '+seconds(a.p90),t>0?'loss':'')+
   metric('Savings interval',c.savings95?c.savings95.map(x=>pct(x,1)).join(' to '):'Unreported',c.savings95?'95% interval across matched tasks':'Exploratory comparison','')+'</div></section>';
 }
 function summary(){
  const order=[...open].sort((a,b)=>saving(result(b))-saving(result(a)));
  const rows=order.map((k,i)=>{
   const c=result(k),s=saving(c),t=delta(c),p=passes(c);
   return '<tr class="'+(current===k?'chosen':'')+'"><td><button class="studyLink" data-study="'+k+'" aria-pressed="'+(current===k)+'"><span class="rank">'+(i+1)+'</span>'+title(k)+'</button></td>'+
    '<td><div class="mini"><b>'+pct(s,1)+'</b><div><i style="width:'+100*Math.abs(s)+'%;background:var(--'+(s<0?'warn':'b')+')"></i></div></div></td>'+
    '<td class="lost">'+signed(p)+'<span class="pair"> ('+c.route.correct+' vs '+c.astra.correct+')</span></td>'+
    '<td>'+(t>0?'+':'')+seconds(t)+'</td><td class="reason">'+(p<0?'Fewer passes':'Review')+(t>0?' and slower':'')+'</td></tr>';
  }).join('');
  return '<section class="box standings">'+cap('Savings leaderboard','<span class="mut">Select a route to see its study</span>')+
   '<div class="table"><table><thead><tr><th>Route</th><th>Savings</th><th>Passes</th><th>p90 time</th><th class="reason">Why it missed the Cup</th></tr></thead><tbody>'+rows+'</tbody></table></div>'+
   '<p class="explain">Each route faced Astra on a different sample of '+data.studies.language.tasks+' tasks. Rankings compare estimated savings across studies. A positive time change means slower.</p></section>';
 }
 function detail(d){
  if(!d.workflows)return '';
  const rows=Object.entries(d.workflows).map(([k,c])=>[groups[k],c.observations,pct(saving(c),1),c.route.correct+' / '+c.astra.correct,(delta(c)>0?'+':'')+seconds(delta(c))]);
  return '<section class="box">'+cap(studies[current][0]+' by workflow')+table(['Workflow','Pairs','Savings','Passes vs Astra','p90 change'],rows)+'</section>';
 }
 function cup(){
  const d=data.studies[current], c=result(current);
  const context='<section class="box pad"><h2>'+studies[current][0]+' study</h2><p>'+studies[current][1]+' '+d.tasks+' tasks. '+(d.fallbacks?d.fallbacks.fallbacks+' Astra fallback'+(d.fallbacks.fallbacks===1?'':'s')+'. ':'')+(d.repeats>1?'Two runs per task. ':'')+'</p>'+
   (c.p90_change95_ms?'<p>The 95% interval for the p90 change runs from '+c.p90_change95_ms.map(seconds).join(' to ')+'. '+(c.accuracy?'The 95% upper bound for a pass by Astra alone is '+pct(c.accuracy.upper,1)+'.':'')+'</p>':'')+
   '<a class="action" href="'+archive+'results/README.md">All ten studies and secondary comparisons'+icon('right')+'</a></section>';
  return hero(c,d)+summary()+context+detail(d)+
   '<div class="box pad"><h2>What earns a Cup?</h2><p>For open-ended work, savings must clear the registered target, with statistical support for quality and completion, no p90 slowdown and no critical errors. Equal pass counts alone cannot establish parity. One AI grader reviewed answers without seeing the route.</p><p>Estimates include all attempts at public token rates. Dedicated DSV4.1 uses Flash 1017 pricing as a proxy. Actual bills can differ. The p90 time is how long it took to finish 90% of responses, including checks and fallback.</p><a class="action" href="'+archive+'methodology.md">Read the award rules'+icon('right')+'</a></div>';
 }
 function change(id,value,jump=false){
  if(id!=='study'||!Object.hasOwn(studies,value))return false;
  current=value;render();$('study').focus({preventScroll:true});
  if(jump)window.scrollTo(0,0);
  return true;
 }
 return {decorate,preview,cup,change,setup};
})();
