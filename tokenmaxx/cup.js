'use strict';
// Only the validated numeric projection of the sealed result reaches this view.
const cupUSD = n => n==null?'Unknown':(n<0?'−':'')+'$'+(Math.abs(n)/1e9).toFixed(Math.abs(n)<1e7?5:Math.abs(n)<1e8?4:2);
const secs = n => (n/1000).toFixed(2)+'s';
const cupName = k => ({direct:'Astra',solo:'DSV4.1',review:'DSV4.1 + Astra review'})[k];
const cupArm = () => track==='Models'?'solo':'review';
const cupVerdict = r => r.reason|| (r.critical?'Critical error':r.timeout?'Timeout':!r.complete?'Incomplete':r.correct?'Correct':'Incorrect');
const cupTabs=c=>switches(c.language?[...(c.cross?['Sol']:[]),...(c.semantic?['Semantic']:[]),...(c.guarded?['Guarded']:[]),...(c.selective?['Selective']:[]),'Judgment','Verified','Daily 100','Holdout','Routing','Models','Workflows']:c.verified?['Verified','Daily 100','Holdout','Routing','Models','Workflows']:c.daily?['Daily 100','Holdout','Routing','Models','Workflows']:c.holdout?['Holdout','Routing','Models','Workflows']:c.routing?.length?['Routing','Models','Workflows']:['Models','Workflows'],track,true);
function measuredCup(){
 if(track==='Sol'||track==='Semantic'||track==='Guarded'||track==='Selective')return selectiveCup(data.competition);
 if(track==='Judgment')return languageCup(data.competition);
 if(track==='Verified')return verifiedCup(data.competition);
 if(track==='Daily 100')return dailyCup(data.competition);
 if(track==='Holdout')return showHoldout(data.competition);
 if(track==='Routing')return routeGuide(data.competition);
 const c=data.competition,k=cupArm(),s=c.tracks[k],a=s.base,b=s.entry,n=c.cases*c.reps;
 const name=cupName(k),ok=s.savings!=null;
 const gap=s.gap==null?'Unpriced':s.gap===0?'Same cost':cupUSD(Math.abs(s.gap))+(s.gap>0?' less':' more');
 const delta=s.reduction==null?'Cost per correct result unavailable':s.reduction===0?'Equal cost per correct result':pct(Math.abs(s.reduction),1)+(s.reduction>0?' lower':' higher')+' cost per correct result';
 const bar=(label,v,color)=>'<div class="row"><b>'+label+'</b><b>'+cupUSD(v)+'</b></div><div class="rail"><i style="--color:'+color+';width:'+100*(v||0)/Math.max(1,a.cost,b.cost)+'%"></i></div>';
 const gate=(label,value,note,pass)=>'<div class="box pad gate"><h3>'+label+'<span class="'+(pass?'ok':'warn')+'">'+(pass?'Pass':'Fail')+'</span></h3><div class="value">'+value+'</div><p>'+note+'</p></div>';
 const score=(label,u,color)=>[key(label,color),cupUSD(u.cost),cupUSD(u.unit),fmt(u.tokens),u.cacheKnown?pct(u.cached,u.inputs):'Unknown',fmt(u.calls),secs(u.median),secs(u.p90)];
 const slow=b.p90-a.p90;
 let out='<div class="headrow">'+cupTabs(c)+'<div class="flex"><span class="mut">'+(c.pilot?'Live runs on synthetic issue logs':c.holdout?'Original sample':'Private tasks')+' • '+c.cases+' cases × '+c.reps+' runs</span>'+action('Scoring rules','rules')+'</div></div>';
 out+='<section class="hero finance versus"><div><h2 class="gold">'+icon('cup')+' '+(ok?'Qualified savings':c.pilot?'Pilot • No Cup awarded':'No qualified savings')+'</h2><div class="total">'+gap+'</div><b>'+delta+'</b><p>'+name+' vs. Astra across '+n+' matched trials. '+(ok?'All checks passed.':s.reasons.includes('Slower p90')?'The slower p90 rules out a savings claim.':c.pilot?'This pilot cannot establish savings on your daily work.':'See the checks below.')+'</p></div><div>'+bar('Astra alone',a.cost,'#9fbffe')+bar(name,b.cost,'#ffda80')+'<p>Public token prices • '+date(c.rates,true)+'<br>DSV4.1 uses the Flash 1017 base rate as a proxy. Estimated usage cost excludes credits and subscriptions.</p></div></section>';
 out+='<div class="strip">'+gate('Accuracy',b.correct+' / '+n,'Astra got '+a.correct+' right • '+b.critical+' critical errors',b.correct>=a.correct&&!b.critical)+gate('Completion',b.complete+' / '+n,'Astra finished '+a.complete+' • '+b.timeouts+' challenger timeouts',b.complete>=a.complete)+gate('Time to verdict · p90',secs(b.p90),'Astra '+secs(a.p90)+' • '+(slow===0?'Same time':secs(Math.abs(slow))+(slow>0?' slower':' faster')),slow<=0)+'</div>';
 out+='<div class="box">'+cap('Matched results',action('95% intervals','intervals'))+table(['Configuration','Total','Per correct','Tokens','Input cached','Calls','Median','p90'],[score('Astra alone',a,'var(--a)'),score(name,b,'var(--c)')])+'<div class="matchnote"><b>'+(ok?'Qualified':s.reasons.join(' • '))+'</b><p>'+ (c.pilot?'The independent checker compares the open issues and total points with the answer key. ':'')+(k==='review'?'The workflow includes the draft and the full Astra review. ':'')+(a.cold!=null&&b.cold!=null?'With cache discounts removed, the same calls would cost '+cupUSD(a.cold)+' for Astra and '+cupUSD(b.cold)+' for '+name+'.':'')+'</p></div></div>';
 out+='<div class="box">'+cap('Trial results','<small>Select a trial to inspect each step</small>')+table(['Case / repeat','Astra','Challenger','Astra cost','Challenger cost','Astra time','Challenger time','Time difference'],c.arms.direct.map((u,i)=>{
  const v=c.arms[k][i],d=v.ms-u.ms;
  return [action('Case '+(1+Math.floor(i/c.reps))+' / '+(1+i%c.reps),'trial:'+i),cupVerdict(u),cupVerdict(v),cupUSD(u.cost),cupUSD(v.cost),secs(u.ms),secs(v.ms),'<span class="'+(d>0?'warn':'ok')+'">'+(d===0?'Even':secs(Math.abs(d))+(d>0?' slower':' faster'))+'</span>'];
 }))+'</div>';
 return out;
}

const routeKeys=['direct','solo','review'];
const routeLabel=k=>({direct:'Astra',solo:'DSV4.1',review:'Both'})[k]||'No clear pick';
const taskDescriptions={
 papers:'Rank a weekly paper queue, select promotions and flag the top paper for human review.',
 load:'Find the fastest concurrency with zero failures and count failures across all test waves.',
 audit:'Identify held jobs, count accepted repairs and reconcile elapsed time with total worker time.'
};
function routeGuide(c){
 const solo=c.tracks.solo,review=c.tracks.review;
 const all={direct:solo.base,solo:solo.entry,review:review.entry};
 const n=c.cases*c.reps;
 const best=routeKeys.filter(k=>all[k].unit!=null).sort((a,b)=>all[a].unit-all[b].unit)[0];
 const winners=['solo','review'].filter(k=>c.tracks[k].savings!=null);
 const title=winners.length?winners.length===1?routeLabel(winners[0])+' qualifies':'Two routes qualify':'No Cup awarded';
 const intro=best?routeLabel(best)+' had the lowest cost per correct result.':'No comparable unit cost.';
 const delta=review.entry.correct-solo.base.correct;
 const reviewNote=delta===0?'Review matched Astra’s correct count.':('Review got '+Math.abs(delta)+(delta>0?' more':' fewer')+' right than Astra.');
 const mix=c.mix,base=all.direct;
 const amount=mix&&base.cost?base.cost-mix.cost:null;
 const headline=amount>0?pct(amount,base.cost)+' lower cost':c.cases+' real tasks';
 const blurb=amount>0?'Using the picks below on these same trials gives '+cupUSD(mix.cost)+' vs. '+cupUSD(base.cost)+' for Astra, '+mix.correct+'/'+n+' correct and '+secs(mix.p90)+' p90. '+(c.holdout?'See Holdout for the independent test.':'The picks have no separate holdout.'):intro+' '+reviewNote;
 const hero='<section class="hero resultHero"><div><h2 class="gold">'+icon('cup')+' '+(amount>0?'Retrospective estimate • ':'')+title+'</h2><strong>'+headline+'</strong><p>'+blurb+'</p><p>'+c.cases+' tasks × '+c.reps+' runs • '+fmt(n*3)+' verdicts • '+fmt(sum(routeKeys,k=>all[k].calls))+' model calls</p></div>'+
 '<div class="cupTotals"><div><span>Configuration</span><span>Correct</span><span>p90</span><span>Total</span></div>'+routeKeys.map(k=>{
  const m=all[k];
  return '<div><b>'+routeLabel(k)+'</b><b>'+m.correct+'/'+n+'</b><b>'+secs(m.p90)+'</b><b>'+cupUSD(m.cost)+'</b></div>';
 }).join('')+'<p>“Both” includes a fresh DSV4.1 draft and an Astra review. Public USD rates use Flash 1017 as the dedicated proxy.</p></div></section>';
 const cards=c.routing.map((g,i)=>{
  const m=g.metrics, entries=g.slots.length, good=g.choice;
  const recommendation=good?routeLabel(good):'No clear pick';
  const line=k=>{
   const v=m[k];
   return '<div class="scoreLine '+(good===k?'lead':'')+'"><b>'+routeLabel(k)+'</b><span>'+v.correct+'/'+entries+'</span><span>'+secs(v.p90)+'</span><span>'+cupUSD(v.cost)+'</span></div>';
  };
  return '<article class="box guide"><h3>'+g.label+'</h3><div class="routePick">'+recommendation+'</div><p>'+taskDescriptions[g.group]+'</p><div class="scoreLine titles"><span>Route</span><span>Correct</span><span>p90</span><span>Cost</span></div>'+routeKeys.map(line).join('')+action('Inspect '+g.indices.length+' tasks','workflow:'+i)+'</article>';
 }).join('');
 const reviewRuns=c.arms.review;
 let reviewEvidence='';
 if(reviewRuns.every(r=>typeof r.draftCorrect==='boolean')){
  const fixed=reviewRuns.filter(r=>!r.draftCorrect&&r.correct).length;
  const broken=reviewRuns.filter(r=>r.draftCorrect&&!r.correct).length;
  const original=reviewRuns.filter(r=>r.draftCorrect).length;
  const charge=only(reviewRuns,r=>r.steps[1].cost);
  reviewEvidence='<section class="box pad"><h2>What did Astra review change?</h2><p class="explain">DSV4.1 got '+original+' of '+n+' drafts right inside the two-model workflow. Astra corrected '+fixed+' and changed '+broken+' correct answers to incorrect ones. The review calls cost '+cupUSD(charge)+' at public rates.</p><p>These drafts are separate from the solo runs.</p></section>';
 }
 const misses=routeKeys.flatMap(k=>c.arms[k].flatMap((r,i)=>r.correct?[]:[[action(routeLabel(k)+' • Task '+(1+Math.floor(i/c.reps))+' / '+(1+i%c.reps),'pairs:'+i),c.routing.find(g=>g.slots.includes(i)).label,cupVerdict(r)]]));
 const reasons=k=>c.tracks[k].reasons.join(' • ')||'Qualified';
 return '<div class="headrow">'+cupTabs(c)+'<div class="flex"><span class="mut">Original sample • '+date(c.day,true)+'</span>'+action('Scoring rules','rules')+'</div></div>'+hero+
 '<div class="guideTitle"><h2>Which route fits each task?</h2><p>Each pick has the lowest cost per correct result among routes that matched or beat Astra on accuracy, completion and p90. Treat the smaller groups as provisional.</p></div>'+
 '<div class="strip picks">'+cards+'</div>'+reviewEvidence+
 (misses.length?'<section class="box">'+cap('Where the routes missed','<small>All misses count against accuracy</small>')+table(['Route • task / run','Workflow','Finding'],misses)+'</section>':'')+
 '<section class="box pad"><h2>How each route scored</h2><p class="explain">The Cup uses the full set. Switch to Models or Workflows for paired intervals and individual results.</p>'+row('DSV4.1',reasons('solo'))+row('Both',reasons('review'))+
 '<p class="explain">All three routes received the same numeric evidence from archived records. Exact answer keys cover the requested decisions. These results cover read-only tasks with no tools. They do not measure writing, code changes or full agent sessions.</p></section>';
}

function savingsPct(base,mix){
 return base&&mix!=null?pct(base-mix,base):'Unavailable';
}
function showHoldout(c){
 const h=c.holdout,x=h.base,y=h.mix,n=h.cases*h.reps,gate=h.gates;
 const target=pct(h.target,1), amount=h.fraction==null?'Unpriced':pct(Math.abs(h.fraction),1)+(h.fraction<0?' higher cost':' lower cost');
 const verdict=h.fraction==null?'Pricing incomplete':h.observed?'Met the '+target+' target on this sample':!gate.price?'Below the '+target+' savings target':'Cost target met • Quality or speed slipped';
 const difference=y.p90-x.p90;
 const range=h.interval.total;
 const line=(title,v,shade)=>'<div class="row"><b>'+title+'</b><b>'+cupUSD(v)+'</b></div><div class="rail"><i style="--color:'+shade+';width:'+100*(v||0)/Math.max(1,x.cost,y.cost)+'%"></i></div>';
 const status=(title,value,detail,ok)=>'<div class="box pad gate"><h3>'+title+'<span class="'+(ok?'ok':'warn')+'">'+(ok?'Pass':'Fail')+'</span></h3><div class="value">'+value+'</div><p>'+detail+'</p></div>';
 const notes=h.delta==null?'Missing prices prevent a full comparison.':cupUSD(Math.abs(h.delta))+(h.delta>=0?' less':' more')+' at public token rates across '+n+' paired trials.'+(range?' The 95% interval spans '+(range[0]<0?pct(-range[0],1)+' higher cost':pct(range[0],1)+' savings')+' to '+(range[1]<0?pct(-range[1],1)+' higher cost':pct(range[1],1)+' savings')+'.':'');
 const groupRows=h.groups.map((g,i)=>[action(g.label,'holdGroup:'+i),routeLabel(g.route),g.mix.correct+' / '+g.slots.length,secs(g.base.p90),secs(g.mix.p90),cupUSD(g.base.cost),cupUSD(g.mix.cost),savingsPct(g.base.cost,g.mix.cost)]);
 const view='<div class="headrow holdtop">'+cupTabs(c)+'<div class="flex"><span class="mut">'+h.cases+' unseen tasks × '+h.reps+' runs • '+date(h.day,true)+'</span>'+action('Test design','holdInfo')+'</div></div>';
 return view+'<section class="hero finance versus holdhero"><div><h2 class="gold">'+icon('cup')+' '+verdict+'</h2><div class="total">'+amount+'</div><p>'+notes+'</p></div><div>'+
 line('All Astra',x.cost,'#aac7ff')+line('Fixed mix',y.cost,'#ffda80')+'<p>DSV4.1 handles load tests. Astra handles paper triage and fan-out audits. The dedicated route uses Flash 1017 public pricing as a proxy.</p></div></section>'+
 '<div class="strip">'+status('Accuracy',y.correct+' / '+n,'All Astra '+x.correct+' / '+n+' • '+h.losses+' additional misses',gate.accuracy&&gate.critical)+
 status('Completion',y.complete+' / '+n,'All Astra '+x.complete+' / '+n+' • '+y.timeouts+' mix timeouts',gate.completion)+
 status('Time to verdict · p90',secs(y.p90),'All Astra '+secs(x.p90)+' • '+(difference===0?'Same time':Math.abs(difference)+' ms'+(difference>0?' slower':' faster')),gate.speed)+'</div>'+
 '<section class="box">'+cap('Results by workflow','<small>Fixed routes • '+(x.calls+y.calls)+' model calls</small>')+
 table(['Workflow','Mix route','Mix correct','Astra p90','Mix p90','Astra cost','Mix cost','Savings'],groupRows)+
 '<div class="matchnote"><b>Holding unchanged Astra work constant gives savings of '+savingsPct(x.cost,h.control.cost)+'.</b><p>That calculation reuses baseline Astra results on unchanged tasks. The headline measures fresh runs on both sides, so cache hits and output lengths can differ even on the same model.</p></div></section>'+
 '<section class="box pad"><h2>How reliable is this estimate?</h2><p class="explain">'+(h.supported?'All four paired intervals support the target in this sample.':'The paired intervals do not establish '+target+' savings with preserved accuracy, completion and speed.')+' The holdout had '+fmt(sum(h.groups,g=>g.rows))+' input rows. It covers read-only decisions on numeric records.'+(h.verified?'':' Served revisions remain unconfirmed.')+'</p>'+
 row('95% interval for p90 change',h.interval.latency.map(v=>Math.abs(v)+' ms '+(v<0?'faster':'slower')).join(' to '))+row('Cost per correct result · Astra / mix',cupUSD(x.unit)+' / '+cupUSD(y.unit))+row('Input cached · Astra / mix',pct(x.cached,x.inputs)+' / '+pct(y.cached,y.inputs))+row('Savings without cache discounts',savingsPct(x.cold,y.cold))+row('Public rate card',date(c.rates,true))+'</section>';
}
function holdoutDetail(h,id,i){
 if(id==='holdInfo'){
  const ci=h.interval, points=v=>(100*v).toFixed(1)+' pp';
  const range=(arr,format)=>arr?arr.map(format).join(' to '):'Unknown';
  return modal('Independent holdout','<p>We froze the original choices and excluded prior inputs. Each route ran twice per task in separate sessions. The second round reversed which route went first. The target was at least '+pct(h.target,1)+' lower total cost with no loss in correctness, completion or p90 speed.</p>'+
  '<p>The answer key checks every field. The deadline is 90 seconds through verification. Timeouts count as incomplete and incorrect. Model calls use high effort with tools off.</p>'+
  '<h3>Paired 95% intervals</h3><p>4,000 resamples within workflows keep both repeats and both routes together. Positive latency change means slower. These ranges describe this sample. Equal scores alone cannot rule out errors on future tasks.</p>'+
  row('Total savings',range(ci.total,v=>pct(v,1)))+row('Accuracy change',range(ci.accuracy,points))+row('Completion change',range(ci.completion,points))+row('p90 change',range(ci.latency,secs))+row('Plan',h.plan)+row('Results',h.seal)+'<p>Routing, Models and Workflows retain the original sample for comparison.</p>');
 }
 const g=h.groups[i];
 return modal(g.label,'<p>'+taskDescriptions[g.group]+' The holdout covers '+g.cases+' distinct tasks and '+g.rows+' input rows.</p>'+
 row('All Astra correct',g.base.correct+' / '+g.slots.length)+row('Fixed mix correct',g.mix.correct+' / '+g.slots.length)+
 table(['Task / run','Astra','Mix','Astra cost','Mix cost','Astra time','Mix time'],g.slots.map(j=>{
  const a=h.direct[j],b=h.policy[j];
  return [(1+Math.floor(j/h.reps))+' / '+(1+j%h.reps),cupVerdict(a),cupVerdict(b),cupUSD(a.cost),cupUSD(b.cost),secs(a.ms),secs(b.ms)];
 })));
}
function routeDetail(c,id,i){
 if(id==='pairs'){
  const label=c.routing.find(g=>g.slots.includes(i)).label;
  return modal(label+' • Task '+(1+Math.floor(i/c.reps))+' / Run '+(1+i%c.reps),
   table(['Route','Verdict','Time','USD','Tokens'],routeKeys.map(k=>{
    const v=c.arms[k][i];return [routeLabel(k),cupVerdict(v),secs(v.ms),cupUSD(v.cost),fmt(v.tokens)];
   }))+ '<p>The two-model workflow uses its own draft. The cost includes that draft and the review. Each step below shows cumulative elapsed time.</p>'+
   (typeof c.arms.review[i].draftCorrect==='boolean'?row('Draft before review',c.arms.review[i].draftCorrect?'Correct':'Incorrect'):'')+
   c.arms.review[i].steps.map(a=>row(a.model==='dsv41-dedicated'?'Draft':'Review',secs(a.end)+' • '+cupUSD(a.cost))).join(''));
 }
 const g=c.routing[i];
 const compare=(k,label)=>{
  const m=g.comparisons[k],bounds=m.bounds.latency;
  return '<h3>'+label+'</h3>'+row('Extra correct / missed',m.gains+' / '+m.misses)+row('95% range for p90 change',bounds.map(secs).join(' to '))+row('Completed',g.metrics[k==='combinedVsSolo'?'review':k].complete+' of '+g.slots.length);
 };
 return modal(g.label,'<p>'+taskDescriptions[g.group]+'</p>'+compare('solo','DSV4.1 vs. Astra')+compare('review','Both vs. Astra')+compare('combinedVsSolo','Both vs. DSV4.1')+'<p>Extra correct counts trials only the first route got right. Missed counts the reverse. A positive p90 change means slower. The review uses a fresh draft, so it can differ from the solo result before review begins.</p>'+
 table(['Task / run','Astra','DSV4.1','Both'],g.slots.map(j=>[action((1+Math.floor(j/c.reps))+' / '+(1+j%c.reps),'pairs:'+j),...routeKeys.map(k=>cupVerdict(c.arms[k][j]))])));
}

function cupDetail(id,i){
 const c=data.competition,k=cupArm(),s=c.tracks[k];
 if(id==='holdInfo'||id==='holdGroup')return holdoutDetail(c.holdout,id,i);
 if(id==='workflow'||id==='pairs')return routeDetail(c,id,i);
 if(id==='rules')return modal('What earns a Cup?',
 '<p>Both entries get the same inputs, deadline and independent answer key. Every assigned trial counts. Time runs from launch through verification, including review. A timeout costs the full deadline and counts as incomplete and wrong.</p>'+
 row('Fixed sample',c.cases+' cases × '+c.reps+' runs')+row('Minimum',c.minimum+' distinct cases')+row('Original workload',fmt(c.size)+' reference tokens')+row('Deadline',secs(c.deadline))+row('Codex '+c.cli,'High effort • '+(c.parallel===1?'Sequential':c.parallel+' concurrent runs at most'))+row('Tools','None • read-only')+row('Baseline','GPT-6.3 Astra')+row('Dedicated DSV4.1','Flash 1017 price proxy')+
 '<p>Divide all request costs by correct completions. A win requires lower unit cost and total cost, no critical errors and no loss of accuracy, completion or p90 speed. The paired intervals must support these comparisons. Synthetic runs stay provisional. Cache hits reflect actual traffic. Client model names alone cannot verify served revisions.</p>'+
 '<p>Reference tokens count words and punctuation once per input. They never affect the score. The two views share the Astra baseline. Do not add their differences.</p>'+row('Plan',c.id)+row('Results',c.seal));
 if(id==='intervals'){
  const range=(v,f)=>v?v.map(f).join(' to '):'Unavailable',points=v=>(v*100).toFixed(1)+' pp';
  return modal('Paired 95% intervals','<p>4,000 resamples of whole cases keep both repeats and both configurations together. The ranges describe this sample. Perfect agreement on a few tasks cannot establish equal performance elsewhere.</p>'+
  row('Accuracy change',range(s.interval.accuracy,points))+row('Completion change',range(s.interval.completion,points))+row('p90 time change',range(s.interval.latency,secs))+row('Unit cost reduction',range(s.interval.reduction,v=>pct(v,1)))+
  '<p>Changes compare the challenger with Astra. A positive time change is slower. Positive cost reduction is cheaper. A missing denominator blocks a win.</p>'+row('Correct on both sides',s.matched)+row('Median paired speedup',s.speed==null?'Unavailable':s.speed.toFixed(2)+'×')+'<p>Speedup divides Astra time by challenger time for mutually correct pairs. The p90 check includes every trial.</p>');
 }
 if(id==='trial')modal('Case '+(1+Math.floor(i/c.reps))+' / Run '+(1+i%c.reps),['direct',k].map(key=>{
  const r=c.arms[key][i];let start=0;
  return '<h3>'+cupName(key)+' • '+cupVerdict(r)+'</h3>'+table(['Step','Input','Cached','Output','Time','USD'],r.steps.map(a=>{
    const ms=a.end-start;start=a.end;
    return [a.model==='dsv41-dedicated'?'DSV4.1':'Astra',fmt(a.inputs),a.cacheKnown?fmt(a.cached):'Unknown',fmt(a.outputs),secs(ms),cupUSD(a.cost)];
  }))+row('Launch to verdict',secs(r.ms))+row('Answer check included',r.grade+' µs');
 }).join('')+'<p>Cached tokens are part of input. All amounts use public rates, with Flash 1017 as the dedicated proxy.</p>');
}
