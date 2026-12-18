'use strict';
const verifiedExamples={...workExamples,ops:'Check four acceptance flags, count repairs, identify the longest worker and total elapsed time from anonymized audit records.'};
const verifiedRange=(values)=>values.map(timeText).join(' to ');
const verifiedScore=(a,n)=>a.correct+' / '+n;
function verifiedCup(c){
 const d=c.verified,t=d.main,a=t.base,b=t.mix,n=d.pairs.length,s=d.all;
 const controls='<div class="headrow holdtop dailyTabs verifiedTabs">'+cupTabs(c)+'<div class="flex">'+action('Method','verifiedMethod')+action('Fallbacks · '+s.fallbacks,'verifiedFallbacks')+'</div></div>';
 const verdict=awardText(t);
 const hero='<section class="hero dailyHero verifiedHero"><div><h2 class="gold">'+icon('cup')+' '+verdict+'</h2><div class="total">'+savingsText(t.savings)+'</div>'+
 '<p>'+moneyDifference(t.gap)+' across '+n+' exact checks at public token rates.</p>'+
 '<div class="dailyPrices"><span>Astra alone <b>'+cupUSD(a.cost)+'</b></span><span>DSV4.1 first <b>'+cupUSD(b.cost)+'</b></span></div></div>'+
 '<div>'+dailyBand(t,d.target,'Savings target')+'<p>DSV4.1 answers first. Local code checks every field. Astra retries the original task if a check fails. All attempts count.</p></div></section>';
 const cards=tradeCards(d,true)+decisionReason(d);
 const local=d.local;
 const comparison='<section class="box competitors">'+cap(local?'Same tasks, three approaches':'Matched runs','<small>Public token prices · '+n+' tasks</small>')+
 table(['Approach','Correct','Model calls','Token cost','Time at p90'],[
 ['Astra alone',verifiedScore(a,n),a.calls,cupUSD(a.cost),secs(a.p90)],
 ['DSV4.1 first + fallback',verifiedScore(b,n),b.calls,cupUSD(b.cost),secs(b.p90)],
 ...(local?[['Local code only',local.correct+' / '+local.count,0,'$0.00',(local.p90ns/1e6).toFixed(3)+' ms*']]:[])
 ])+
 '<div class="matchnote"><b>'+sampleCaution(d)+'</b>'+
 (local?'<p>* Local code recomputes the answers without a model. Timing covers the calculation on prepared inputs only. It excludes startup and file reading. This separate replay is outside the Cup award.</p>':'')+'</div></section>';
 const flow='<section class="box verifyFlow">'+cap('Where the calls went',action('Inspect all pairs','verifiedAll'))+
 '<div class="verifyTrack"><div><small>DSV4.1 first</small><strong>'+n+' calls</strong><span>'+cupUSD(s.firstCost)+' total</span></div>'+
 '<div><small>Passed local checks</small><strong>'+(n-s.rejected)+' accepted</strong><span>'+(s.verifyP90/1e6).toFixed(3)+' ms verification p90</span></div>'+
 '<div><small>Astra fallback</small><strong>'+s.fallbacks+' calls</strong><span>'+cupUSD(s.extraCost)+' total • '+s.recovered+' correct</span></div>'+
 '<div><small>Slowest full fallback run</small><strong>'+(s.fallbacks?secs(Math.max(...s.fallbackMs)):'None')+'</strong><span>'+(s.fallbacks?'Includes both attempts':'No live fallback timing')+'</span></div></div>'+
 '<div class="matchnote"><b>Local code can solve all '+n+' checks.</b><p>The verifier computes every answer directly from the input with zero model calls. This test covers exact checks. It cannot establish savings on open-ended work.</p></div></section>';
 const tableBody=d.group.map((g,i)=>[action(g.label,'verifiedGroup:'+i),g.ids.length,g.fallbacks,verifiedScore(g.base,g.ids.length),verifiedScore(g.mix,g.ids.length),secs(g.base.p90),'<b class="'+(g.mix.p90>g.base.p90?'warn':'ok')+'">'+secs(g.mix.p90)+'</b>',savingsPct(g.base.cost,g.mix.cost)]);
 const groups='<section class="box">'+cap('Results by workflow','<small>Choose a workflow to inspect its paired trials</small>')+
 table(['Workflow','Tasks','Fallbacks','Astra correct','Final correct','Astra p90','Final p90','Saved'],tableBody)+'</section>';
 const detail='<section class="box pad"><h2>How much uncertainty remains?</h2>'+
 row('95% interval for the p90 change',verifiedRange(t.interval.speed))+
 row('Additional misses / gains',t.accuracy.losses+' / '+t.accuracy.gains)+
 row('95% upper bound on additional misses',pct(t.accuracy.upper,1))+
 row('Completed · Astra / DSV4.1 first',a.complete+' / '+b.complete)+
 row('Critical errors · Astra / DSV4.1 first',a.critical+' / '+b.critical)+
 row('Timeouts · Astra / DSV4.1 first',a.timeouts+' / '+b.timeouts)+
 row('Slowest result · Astra / DSV4.1 first',secs(Math.max(...d.pairs.map(r=>r.direct.ms)))+' / '+secs(s.maxMs))+
 row('Savings without cache discounts',savingsPct(a.cold,b.cold))+
 row('All benchmark calls · '+(a.calls+b.calls),a.cost==null||b.cost==null?'Unpriced':cupUSD(a.cost+b.cost))+
 '<p class="explain">Public rates on '+date(d.rate,true)+'. Dedicated DSV4.1 uses the Token Factory Flash 1017 base rate as a proxy. The estimate excludes hardware, local compute and subscriptions.</p></section>';
 return controls+hero+cards+comparison+groups+flow+detail;
}
function verifiedInspect(id,i){
 const d=data.competition.verified,t=d.main;
 if(id==='verifiedMethod')return modal('How the holdout works',
 '<p>'+d.pairs.length+' new tasks use the Daily 100 workflow counts, based on '+data.competition.daily.source.matched+' of '+data.competition.daily.source.window+' recent session summaries. Worker audits replace VM dispatches because the earlier sample used all available dispatch records. Technical excerpts are masked. Results cover specific read-only checks.</p>'+
 '<h3>One matched pair per task</h3><p>Astra ran first on '+(d.pairs.length/2)+' tasks and the verified route ran first on '+(d.pairs.length/2)+'. The local verifier recomputes fields without access to the answer key. Only rejected DSV4.1 results trigger a fresh Astra call. An independent key grades both final answers. Each route has 90 seconds from launch through grading.</p>'+
 '<h3>Cost and speed</h3><p>10,000 bootstrap draws resample matched tasks within workflows. The lower end of the 95% savings interval must exceed '+targetLabel(d.target)+'. Both the measured p90 change and its upper interval endpoint must be at most zero. Shared cache behavior and similar prompts may narrow these intervals.</p>'+
 '<h3>Accuracy and completion</h3><p>With a zero-loss margin, each one-sided exact McNemar test must show improvement at the 5% level. A tie cannot establish zero loss. The upper bound estimates the chance that Astra alone succeeds while the verified route fails. Any critical error blocks an award.</p>'+
 row('Accuracy',pText(t.accuracy.p))+row('Completion',pText(t.completion.p))+row('Plan',d.plan)+row('Verifier',d.verifier)+row('Results',d.seal));
 const g=id==='verifiedGroup'?d.group[i]:null,fallback=id==='verifiedFallbacks';
 const ids=g?g.ids:d.all.ids.filter(j=>!fallback||d.pairs[j].verified.fallback);
 const heading=g?g.label:fallback?'Astra fallbacks':'All matched trials';
 return modal(heading,'<p class="dailyComparison">'+(g?verifiedExamples[g.group]:'Each row compares a fresh Astra baseline against the entire verified route.')+'</p>'+
 (ids.length?table(['Task','Astra','Final','DSV4.1','Extra time','Astra time','Total time','Astra cost','Total cost'],ids.map(j=>{
  const r=d.pairs[j],a=r.direct,b=r.verified;
  return [j+1,cupVerdict(a),cupVerdict(b),b.rejected?'Rejected':'Passed',b.fallback?secs(b.steps[1].end-b.steps[0].end):'None',secs(a.ms),secs(b.ms),cupUSD(a.cost),cupUSD(b.cost)];
 })):'<p>No tasks required a fallback.</p>')+
 '<p>Extra time includes the local check and the second call. Total time also includes the first call and final grading.</p>');
}
