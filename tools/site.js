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
 const source='git+'+repo+'@v0.4.0';
 const command='uvx --from '+source+' tokenmaxx';
 const protocol=repo+'/blob/main/benchmarks/protocol.md';
 const sections=[['cup','Issues 500'],['examples','CSV examples'],['studies','Earlier studies'],['replay','Public replay'],['rules','Award rules']];
 const tab=()=>sections.find(([id])=>location.hash==='#'+id)?.[0]||'cup';
 const tabs=()=>'<div class="cupTabs" role="group" aria-label="Evidence">'+sections.map(([id,name])=>'<a href="#'+id+'" '+(tab()===id?'aria-current="page"':'')+'>'+name+'</a>').join('')+'</div>';
 const title=k=>({language:'Format check',cross:'Sol review',semantic:'Self-review',selective:'Selective',guarded:'Guarded'})[k]||studies[k][0];
 const count=()=>sum(open,k=>data.studies[k].tasks);
 const lost=()=>open.filter(k=>passes(result(k))<0).length;
 function setup(type){
  const install=type==='install';
  if(type==='replay'){
   const cmd=command+' benchmark';
   modal('Reproduce the public simulation','<p>Run with uv and Git. The example generates the same 500 tasks and 3,000 scripted calls locally, then scores all six routes. It makes no inference requests.</p><div class="cmd"><code id="command">'+cmd+'</code><button id="copy">Copy</button></div><p>Append <code>--export ../cup-example</code> to save the plan, call records and scorecard in a new directory.</p><a class="action" href="'+protocol+'">Read the protocol'+icon('right')+'</a>');
   wireCopy(cmd);return;
  }
  const code=install?'uv tool install '+source+'\nexport PATH="$(uv tool dir --bin):$PATH"':command+' cup --no-open';
  const details=install?
   'Install the CLI with uv and Git on macOS or Linux. Run both lines in the same shell so it can find the executable.':
   'Score four fictional tasks with uv and Git on macOS or Linux. This one-off command leaves your browser closed and skips your personal sessions.';
  const help=install?
   'Run <code>tokenmaxx cup</code> for the sample or <code>tokenmaxx</code> for your local Codex usage. If a new shell cannot find the command, repeat the export line.':
   'Expect <strong>40.0% less</strong> and one fewer pass. Open the printed HTML path to see the comparison. Copy the starter CSV to try your own pairs.';
  modal(install?'Install Tokenmaxx':'Run Token Cup locally',
   '<p>'+details+'</p><div class="cmd"><code id="command">'+code+'</code><button id="copy">Copy</button></div>'+
   '<p>'+help+'</p><a class="action" href="'+repo+(install?'#run-locally':'#for-ai-agents')+'">'+
   (install?'Installation and usage':'Headless commands for AI agents')+icon('right')+'</a>');
  wireCopy(code);
 }
 function wireCopy(code,button=$('copy'),text=$('command')){
  button.onclick=async()=>{
   try{await navigator.clipboard.writeText(code);button.textContent='Copied'}
   catch{const r=document.createRange();r.selectNodeContents(text);getSelection().removeAllRanges();getSelection().addRange(r);button.textContent='Selected'}
  };
 }
 function decorate(){
  const inCup=view==='cup', meta=document.querySelector('.heading .meta');
  if(inCup){
   document.querySelector('.heading h1').innerHTML='<span class="cupBrand">Tokenmaxx | </span>Token Cup';
   meta.textContent=tab()==='cup'?'Issues 500 · Select the historical fix for each SWE-bench issue from six excerpts or choose none.':tab()==='rules'?'Version 0.3.0 applies to newly registered comparisons.':tab()==='replay'?'Offline simulation with scripted answers, usage and timing.':count()+' open-ended tasks. Astra alone passed more tasks in '+lost()+' of '+open.length+' studies.';
   document.querySelector('.heading').insertAdjacentHTML('beforeend','<div class="join"><button class="install" data-join="cup">Run Token Cup</button><button class="outline" data-join="install">Install CLI'+icon('right')+'</button></div>');
   for(const btn of document.querySelectorAll('[data-join]'))btn.onclick=()=>setup(btn.dataset.join);
   if(tab()==='cup')issues500.bind();
   if(tab()==='examples'){
    meta.textContent='Compare saved LLM runs offline. These fictional tasks illustrate the math and cannot earn a Cup.';
    for(const btn of document.querySelectorAll('[data-example]'))btn.onclick=()=>{
     example=btn.dataset.example;
     render();
     document.querySelector('[data-example="'+example+'"]').focus({preventScroll:true});
    };
    wireCopy($('csvCommand').textContent,$('csvCopy'),$('csvCommand'));
   }
   if(tab()!=='studies')for(const t of document.querySelectorAll('#screen table')){
    t.classList.add('mobileRows');
    for(const r of t.tBodies[0].rows)for(const cell of r.cells)cell.dataset.label=t.tHead.rows[0].cells[cell.cellIndex].textContent;
   }
  }else meta.textContent='Synthetic usage · '+meta.textContent;
  $('source').textContent=inCup?({replay:'Simulation',examples:'Fictional',rules:'v0.3.0'}[tab()]||'Research'):'Demo';
  $('coverage').textContent='About the data';
  $('source').onclick=$('coverage').onclick=()=>modal('About the data','<p>Usage charts show fictional sessions at illustrative rates. Token Cup shows the published experiment totals, including a synthetic pilot. Dates filter usage only.</p><p>Public rates include the Token Factory Flash 1017 proxy for dedicated DSV4.1. Costs exclude infrastructure, subscriptions and offline grading.</p><a class="action" href="'+archive+'methodology.md">Study methods'+icon('right')+'</a>');
  $('foot').innerHTML='<a href="'+repo+'">stewtong/Tokenmaxx on GitHub</a>';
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
  const status=data.ceiling[current]&&!data.ceiling[current].possible?'Original Cup out of reach':open.includes(current)?'Original comparison':current==='pilot'?'Synthetic pilot':current==='field'?'In-sample selection':current==='verified'?'Exact answers':'Matched comparison';
  const options=Object.keys(studies).map(k=>'<option value="'+k+'" '+(k===current?'selected':'')+'>'+title(k)+'</option>').join('');
  const spend=usd(Math.abs(a.cost-r.cost))+(s>=0?' saved':' extra');
  const quality=p===0?'Equal passes':Math.abs(p)+(p<0?' fewer passes':' more passes');
  const speed=t===0?'Same p90':seconds(Math.abs(t))+(t>0?' slower':' faster');
  const metric=(label,value,note,tone)=>'<div class="score"><span>'+label+'</span><strong class="'+tone+'">'+value+'</strong><span>'+note+'</span></div>';
  const bar=(label,cost,scale,parts)=>'<div class="barTitle">'+label+'<b>'+usd(cost)+'</b></div><div class="costBar">'+parts.map(([v,i])=>'<i class="part'+i+'" style="width:'+100*v/scale+'%"></i>').join('')+'</div>';
  const f=d.fallbacks,max=Math.max(a.cost,r.cost);
  const parts=f?[[f.firstCost,0,'First calls'],[d.reviewer?.cost||0,1,'Review'],[f.extraCost,2,'Fallback']].filter(([v])=>v):[[r.cost,0,'Route']];
  return '<section class="hero race"><div class="raceTop"><span class="gold">'+icon('cup')+status+'</span><label>Study <select id="study">'+options+'</select></label></div>'+
   '<h2 class="versus">'+(current==='language'?'DSV4.1 with format checks':title(current))+' vs Astra alone</h2>'+
   '<div class="raceMetrics">'+metric('Estimated token cost',pct(Math.abs(s),1)+(s<0?' higher cost':' savings'),spend+' at public rates',s<0?'loss':'')+
   metric('Answers passing review',quality,r.correct+' vs '+a.correct+' out of '+n,p<0?'loss':'')+
   metric('Response time at p90',speed,seconds(r.p90)+' vs '+seconds(a.p90),t>0?'loss':'')+'</div>'+
   '<div class="priceFoot"><div class="bars">'+bar('Astra alone',a.cost,max,[[a.cost,3]])+bar(title(current),r.cost,max,parts)+'</div>'+
   '<div class="evidenceNote"><b>'+(c.savings95?'95% savings interval from '+c.savings95.map(x=>pct(x,1)).join(' to '):'Exploratory comparison')+'</b>'+
   (f?'<div class="costKey">'+parts.map(([v,i,label])=>'<span><i class="part'+i+'"></i>'+label+' '+usd(v)+'</span>').join('')+'</div>':'')+
   (data.ceiling[current]?'<a href="#rules">Why a perfect score could not win'+icon('right')+'</a>':'')+'</div></div></section>';
 }
 function summary(){
  const order=[...open].sort((a,b)=>saving(result(b))-saving(result(a)));
  const rows=order.map((k,i)=>{
   const c=result(k),s=saving(c),t=delta(c),p=passes(c);
   return '<tr class="'+(current===k?'chosen':'')+'"><td><button class="studyLink" data-study="'+k+'" aria-pressed="'+(current===k)+'">'+title(k)+'</button></td>'+
    '<td><div class="mini"><b>'+pct(s,1)+'</b><div><i style="width:'+100*Math.abs(s)+'%;background:var(--'+(s<0?'warn':'b')+')"></i></div></div></td>'+
    '<td class="lost">'+signed(p)+'<span class="pair"> ('+c.route.correct+' vs '+c.astra.correct+')</span></td>'+
    '<td>'+(t>0?'+':'')+seconds(t)+'</td><td class="reason">'+(p<0?'Fewer passes':'Review')+(t>0?' and slower':'')+'</td></tr>';
  }).join('');
  return '<section class="box standings">'+cap('Savings by study','<span class="mut">Different task samples · Select a route</span>')+
   '<div class="table"><table><thead><tr><th>Route</th><th>Savings</th><th>Passes</th><th>p90 time</th><th class="reason">Observed tradeoff</th></tr></thead><tbody>'+rows+'</tbody></table></div>'+
   '<p class="explain">Each route faced Astra on a different sample of '+data.studies.language.tasks+' tasks. Compare each route with its own control. A positive time change means slower.</p></section>';
 }
 function detail(d){
  if(!d.workflows)return '';
  const rows=Object.entries(d.workflows).map(([k,c])=>[groups[k],c.observations,pct(saving(c),1),c.route.correct+' / '+c.astra.correct,(delta(c)>0?'+':'')+seconds(delta(c))]);
  return '<section class="box">'+cap(studies[current][0]+' by workflow')+table(['Workflow','Pairs','Savings','Passes vs Astra','p90 change'],rows)+'</section>';
 }
 const routes={draft:'DSV4.1 alone',format:'Format check',self:'DSV4.1 review',sol:'Sol review',astra:'Astra review'};
 function replay(){
  const d=data.replay;
  const runs=Object.entries(routes).map(([k,label])=>{
   const r=d.results[k],a=r.direct,b=r.candidate,miss=Object.keys(r.checks).filter(key=>!r.checks[key]);
   return '<tr><td>'+label+'</td><td>'+pct(r.savings,1)+'</td><td>'+b.passed+' vs '+a.passed+'</td><td>'+signed(r.p90_change)+' ms</td><td>'+r.fallbacks+'</td><td>'+miss.join(', ')+'</td></tr>';
  }).join('');
  const bounds=Object.entries(routes).map(([k,name])=>{
   const r=d.results[k];
   return [name,pct(r.lower,1),pct(r.quality.upper,1),pct(r.completion.upper,1),signed(r.upper_ms)+' ms',r.attempts,usd(r.candidate.cost)];
  });
  return '<section class="hero race sim"><div><span class="gold">'+icon('cup')+'Simulation · No awards</span><h2>Astra and five alternatives</h2><p>All five alternatives share the same drafts and direct Astra baseline. Scripted mistakes, costs and delays show how the checks work. These figures cannot predict model performance.</p></div><button class="outline" data-setup="replay">Reproduce locally'+icon('right')+'</button></section>'+
    '<section class="box">'+cap('500 identical tasks per route','<a class="action" href="#rules">See award rules'+icon('right')+'</a>')+
    '<div class="table"><table><thead><tr><th>Simulated route</th><th>Savings</th><th>Passes vs Astra</th><th>p90 change</th><th>Fallbacks</th><th>Failed checks</th></tr></thead><tbody>'+runs+'</tbody></table></div>'+
    '<p class="explain">Each task has an exact answer. Two checks must agree on the key before scoring. Negative time means faster. All rates use the public price snapshot.</p></section>'+
    '<section class="box">'+cap('One-sided 99% bounds')+table(['Route','Min. savings','Max. lost passes','Max. lost completions','Max. p90 change','Calls','Total cost'],bounds)+
    '<p class="explain">Each bound describes one comparison. Check the full scorecard for exact values before rounding. The reference route costs '+usd(d.results.draft.direct.cost)+' across '+d.direct_attempts+' calls.</p></section>'+
    '<section class="box pad"><h2>Check the replay</h2><p>Run <code>tokenmaxx benchmark</code> locally. Compare the printed plan digest with this registered example.</p><code class="fingerprint">'+d.plan+'</code><p><a class="action" href="'+protocol+'">Reproduction guide'+icon('right')+'</a></p></section>';
 }
 function rules(){
  const p=data.replay.policy;
  const rows=open.map(k=>{
   const c=data.ceiling[k];
   return [title(k),c.accuracy.lost,c.accuracy.gained,c.accuracy.best_p.toFixed(2),c.completion.best_p.toFixed(2),c.possible?'Possible':'Impossible'];
  });
  return '<section class="box pad rules"><h2>Token Cup</h2><p>Each new comparison uses '+p.tasks+' tasks. A route must clear all five checks. Ties can qualify when the sample rules out a meaningful loss.</p>'+
   row('Savings lower bound','Above '+pct(p.savings_target,1))+row('Baseline passes, candidate fails','Upper bound below '+pct(p.loss_limit,1))+row('Baseline finishes, candidate does not','Upper bound below '+pct(p.incomplete_limit,1))+row('p90 time change','Upper bound at most '+p.p90_limit_ms+' ms')+row('Critical errors','Zero on both sides')+
   '<p>Each check uses a one-sided 99% bound where applicable. Lost passes count even if the candidate solves other tasks that Astra missed.</p><h2>Performance Cup</h2><p>The higher award requires every Token Cup check, a statistically supported increase in passes and a p90 change whose upper bound is below zero.</p><a class="action" href="'+protocol+'">Read the scoring protocol'+icon('right')+'</a></section>'+
   '<section class="box">'+cap('Why the original Cup was out of reach')+
   '<p class="explain">The original five studies required improvement in both pass count and completion with p below 0.05. Even a perfect candidate could not clear either test. The table shows the lowest attainable p-values against each original baseline.</p>'+
   table(['Study','Lost passes','Gained passes','Best p for quality','Best p for completion','Original Cup'],rows)+
   '<p class="explain">The published results retain their original rules. These checks use public counts. Private answers cannot be regraded from the totals.</p></section>';
 }
 const examples={
  fallback:{label:'Fallback costs',names:['Direct','Fallback'],
   title:'Does fallback still save money?',
   reason:'Four first attempts cost 12¢. Tasks 2 and 4 each need a second call at 10¢. Counting both calls cuts the apparent savings from 70% to 20%.'},
  saved:{label:'Saved runs',names:['Original','Smaller'],
   title:'Which run costs less per correct answer?',
   reason:'The smaller model fails task 2. Divide its 32¢ by three passes and each success costs 10.67¢, up from 10¢. Keep failed attempts in the total.'},
  latency:{label:'Latency regression',names:['Original','Optimized'],
   title:'Did faster typical answers hide a slowdown?',
   reason:'Eight answers take just 600 ms. The last two take 2,400 ms each. For ten tasks, the ninth fastest answer sets p90.'}
 };
 let example='fallback';
 function workedExample(){
  const {names,title,reason}=examples[example];
  const {tasks,routes,csv}=data.examples[example], [a,b]=routes;
  const metric=(name,value,note)=>'<div><span>'+name+'</span><strong>'+value+'</strong><span>'+note+'</span></div>';
  const download=example+'.csv';
  const choose=Object.entries(examples).map(([id,x])=>
   '<button data-example="'+id+'" aria-pressed="'+(id===example)+'">'+x.label+'</button>').join('');
  const row=(r,i)=>'<tr><td>'+names[i]+'</td><td>'+money(r.usd)+'</td><td>'+r.passed+'/'+tasks+'</td><td>'+
   (r.passed?(100*r.usd/r.passed).toFixed(2)+'¢':'No passes')+'</td><td>'+fmt(r.p90)+' ms</td></tr>';
  const cmd=command+' cup '+download+' --baseline '+names[0]+' --candidate '+names[1]+' --out '+example+' --no-open';
  return '<div class="ixswitch csvSwitch" role="group" aria-label="Choose an example">'+choose+'</div>'+
   '<section class="ixhero" aria-live="polite"><h2 class="ixstamp">'+title+'</h2><div class="ixnumbers">'+
   metric('Total savings',Math.round(100*(1-b.usd/a.usd))+'%',money(a.usd-b.usd)+' saved on '+money(a.usd))+
   metric('Accuracy',pct(b.passed,tasks),b.passed+' of '+tasks+' passed vs '+a.passed+' before')+
   metric('Change in p90 time',(b.p90>a.p90?'+':'')+fmt(b.p90-a.p90)+' ms',fmt(b.p90)+' ms vs '+fmt(a.p90)+' ms')+
   '</div><p>'+reason+'</p></section>'+
   '<div class="box"><div class="cap"><h2>Fictional results</h2><a class="action" download="'+download+'" href="data:text/csv;charset=utf-8,'+encodeURIComponent(csv)+'">Download CSV</a></div>'+
   '<div class="table"><table><thead><tr><th>Route</th><th>Spend</th><th>Passed</th><th>Cost per pass</th><th>p90 time</th></tr></thead><tbody>'+
   routes.map(row).join('')+'</tbody></table></div></div>'+
   '<section class="box pad ixcard"><h2>Run this example locally</h2><p>Download <b>'+download+'</b>. In that folder, run this command with uv and Git. Open the printed HTML path.</p>'+
   '<div class="cmd"><code id="csvCommand">'+cmd+'</code><button id="csvCopy">Copy</button></div>'+
   '<a class="action" href="'+repo+'/blob/main/docs/examples.md">See the rows and calculations'+icon('right')+'</a></section>';
 }
 function cup(){
  if(tab()==='cup')return tabs()+issues500.view(data.issues,archive);
  if(tab()==='examples')return tabs()+workedExample();
  if(tab()==='replay')return tabs()+replay();
  if(tab()==='rules')return tabs()+rules();
  const d=data.studies[current], c=result(current);
  const context='<section class="box pad"><h2>'+studies[current][0]+' study</h2><p>'+studies[current][1]+' '+d.tasks+' tasks. '+(d.fallbacks?d.fallbacks.fallbacks+' Astra fallback'+(d.fallbacks.fallbacks===1?'':'s')+'. ':'')+(d.repeats>1?'Two runs per task. ':'')+'</p>'+
   (c.p90_change95_ms?'<p>The 95% interval for the p90 change runs from '+c.p90_change95_ms.map(seconds).join(' to ')+'. '+(c.accuracy?'The 95% upper bound for a pass by Astra alone is '+pct(c.accuracy.upper,1)+'.':'')+'</p>':'')+
   '<a class="action" href="'+archive+'results/README.md">All ten studies and secondary comparisons'+icon('right')+'</a></section>';
  return tabs()+hero(c,d)+summary()+context+detail(d)+
   '<div class="box pad"><h2>Original study design</h2><p>One AI grader reviewed open-ended answers without seeing the route. The original award required evidence of better quality and completion. <a class="action" href="#rules">Compare the rules</a></p><p>Estimates include all attempts at public token rates. Dedicated DSV4.1 uses Flash 1017 pricing as a proxy. Actual bills can differ. The p90 time is how long it took to finish 90% of responses, including checks and fallback.</p><a class="action" href="'+archive+'methodology.md">Read the award rules'+icon('right')+'</a></div>';
 }
 function change(id,value,jump=false){
  if(id!=='study'||!Object.hasOwn(studies,value))return false;
  current=value;render();$('study').focus({preventScroll:true});
  if(jump)window.scrollTo(0,0);
  return true;
 }
 return {decorate,preview,cup,change,setup};
})();
