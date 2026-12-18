'use strict';
const judgmentExamples={
 docs:'Turn an engineering finding into a team update with a decision and its limits.',
 ops:'Apply a runbook to a new situation and justify a recommendation.',
 code:'Design a regression test for a real Python function. Specify inputs, expected behavior and the bug it would catch.',
 research:'Assess a public news lead, attribute its claim and propose a check before acting on it.',
 load:'Use timing summaries to distinguish sustained slowdowns from spikes and propose a follow-up.'
};
function languageConclusion(t){
 if(t.joint)return 'The cost, quality and speed checks passed on this sample.';
 const issues=[];
 if(!t.beats)issues.push('the cost target is unproven');
 if(!t.critical)issues.push('a critical error occurred');
 if(t.mix.correct<t.base.correct)issues.push((t.base.correct-t.mix.correct)+' fewer answers passed review');
 else if(!t.accuracy.passed)issues.push('equal quality is unproven');
 if(t.mix.complete<t.base.complete)issues.push('fewer tasks finished');
 if(t.mix.p90>t.base.p90)issues.push('slow replies took longer');
 else if(!t.speed)issues.push('a slowdown is still possible');
 if(!issues.length)issues.push('equal completion is unproven');
 return 'No Cup. '+new Intl.ListFormat('en').format(issues).replace(/^./,x=>x.toUpperCase())+'.';
}
function languageSummary(d){
 const t=d.main,a=t.base,b=t.mix,n=d.pairs.length;
 return '<section class="hero matchSummary"><div class="summaryLead"><h2 class="gold">'+icon('cup')+' Token Cup · '+n+' judgment tasks</h2>'+
 '<div class="total">'+savingsText(t.savings)+'</div><p>'+moneyDifference(t.gap)+' with DSV4.1 first vs. Astra alone.</p>'+
 '<p>Separate sample at public rates · '+date(d.day,true)+'</p></div>'+
 '<div class="summaryProof"><div><h3>Blind review</h3><strong>'+b.correct+' / '+n+' accepted</strong><p>Astra alone · '+a.correct+' / '+n+'</p></div>'+
 '<div><h3>90th percentile time</h3><strong>'+timeText(b.p90-a.p90)+'</strong><p>'+secs(b.p90)+' vs. '+secs(a.p90)+' with Astra</p></div></div>'+
 '<div class="summaryFoot"><p>'+languageConclusion(t)+' Latency-only replay · '+savingsText(d.latencyOnly.savings)+', '+d.latencyOnly.mix.correct+' passed.</p>'+link('See all results','cup')+'</div></section>';
}
function languageCup(c){
 const d=c.language,t=d.main,a=t.base,b=t.mix,n=d.pairs.length,s=d.all;
 const controls='<div class="headrow holdtop dailyTabs">'+cupTabs(c)+'<div class="flex">'+action('Method','languageMethod')+action('Inspect pairs','languageAll')+'</div></div>';
 const replay=d.latencyOnly,r=replay.mix,swaps=d.group.find(g=>g.group==='load').ids.length;
 const range=replay.interval.savings?.map(v=>pct(v,1)).join(' to ')??'Unavailable';
 const hero='<section class="hero dailyHero judgmentHero"><div><h2 class="gold">'+icon('cup')+' DSV4.1 first on all '+n+' tasks</h2><div class="total">'+savingsText(t.savings)+'</div>'+
 '<b>'+languageConclusion(t)+'</b><p>'+moneyDifference(t.gap)+' vs. Astra at public token prices. Bill savings are unknown.</p></div>'+
 '<div><h2 class="gold">Replay · DSV4.1 first on latency diagnosis only</h2><div class="total">'+savingsText(replay.savings)+'</div>'+
 '<b>'+moneyDifference(replay.gap)+' · '+r.correct+' of '+n+' passed · '+timeText(r.p90-a.p90)+' at p90</b>'+
 '<p>Only '+swaps+' tasks switched. '+(r.correct===a.correct?'Tied with Astra. Equal quality remains uncertain.':'This estimate needs an independent test.')+'</p></div></section>';
 const card=(title,stat,line,note,pass)=>'<section class="box dailyMetric"><h3>'+title+'</h3><strong>'+stat+'</strong><p>'+line+'</p><div class="'+(pass?'ok':'warn')+'">'+note+'</div></section>';
 const cards='<div class="strip">'+
 card('All tasks · token cost',moneyDifference(t.gap),cupUSD(b.cost)+' vs. '+cupUSD(a.cost)+' with Astra',t.beats?'Above '+targetLabel(d.target)+' target · '+pText(t.p):'Savings above target unproven',t.beats)+
 card('All tasks · blind review',b.correct+' / '+n+' passed',a.correct+' passed with Astra alone',t.accuracy.losses+' passed only with Astra · '+t.accuracy.gains+' only with DSV first',t.accuracy.passed)+
 card('All tasks · 90th percentile',timeText(b.p90-a.p90),secs(b.p90)+' vs. '+secs(a.p90)+' with Astra','95% interval · '+verifiedRange(t.interval.speed),t.speed)+'</div>';
 const counts=g=>verifiedScore(g.mix,g.ids.length);
 const groups='<section class="box">'+cap('Where the trade-offs show up','<small>Select a workflow to inspect the pairs</small>')+
 table(['Workflow','Astra passed','DSV first passed','Astra p90','DSV first p90','Fallbacks','Cost reduction'],d.group.map((g,i)=>[action(g.label,'languageGroup:'+i),verifiedScore(g.base,g.ids.length),'<b class="'+(g.mix.correct<g.base.correct?'warn':'')+'">'+counts(g)+'</b>',secs(g.base.p90),'<b class="'+(g.mix.p90>g.base.p90?'warn':'')+'">'+secs(g.mix.p90)+'</b>',g.fallbacks,savingsPct(g.base.cost,g.mix.cost)]))+
 '<div class="matchnote"><b>One model reviewed the answers without seeing the route.</b><p>Passing means the answer met the task requirements and used the source accurately in that review. Small workflow samples can suggest where to test next. They cannot establish a routing rule.</p></div></section>';
 const lost=a.correct-b.correct;
 const breakeven=t.gap>0&&lost>0?'<b>Rework would erase the savings at '+cupUSD(t.gap/lost)+' per extra miss.</b><p>This assumes you pay to fix only the '+lost+' additional misses on net. We did not measure repair costs or time.</p>':'';
 const compare=(k,r)=>[k,r.calls,r.correct,r.complete,cupUSD(r.cost),cupUSD(r.unit),secs(r.median),secs(r.p90)];
 const detail='<section class="box">'+cap('What each accepted answer cost',action('Review misses','languageMisses'))+
 table(['Route','Calls','Passed','Completed','Total','Per pass','Median','p90'],[compare('Astra alone',a),compare('DSV4.1 first',b),compare('Latency only · replay',r)])+
 '<div class="matchnote"><b>Why the fallback missed errors</b><p>'+s.fallbacks+' of '+n+' tasks went to Astra after a format or quote check failed. '+d.pairs.filter(x=>!x.verified.rejected&&!x.verified.correct).length+' answers cleared the check but failed review.</p>'+breakeven+'<p>DSV4.1 calls cost '+cupUSD(s.firstCost)+'. Fallbacks added '+cupUSD(s.extraCost)+'. Costs include failed attempts. Public OpenAI and Token Factory rates as of '+date(d.rate,true)+' use Flash 1017 as a proxy for dedicated DSV4.1. Offline review and later corrections are excluded.</p></div></section>';
 const limits='<section class="box pad"><h2>How much could you save?</h2>'+
 row('All tasks · 95% savings interval',t.interval.savings?.map(v=>pct(v,1)).join(' to ')??'Unavailable')+
 row('Latency only · 95% savings interval',range)+row('Latency only · 95% interval for p90 change',verifiedRange(replay.interval.speed))+
 '<p class="explain">The exploratory replay uses the earlier Daily 100 workflow split. It switches '+swaps+' latency diagnoses and reuses the same '+(n-swaps)+' Astra answers and timings elsewhere. No extra calls ran. Routing overhead is excluded. Only the all-task test counts toward the Cup.</p></section>';
 return controls+hero+cards+groups+detail+limits;
}
function languageInspect(id,i){
 const d=data.competition.language,t=d.main;
 if(id==='languageMethod')return modal('How the judgment round works',
 '<p>We matched keywords in '+d.matched+' of '+d.window+' recent session summaries to approximate the workflow mix. We wrote new, short tasks using distinct technical excerpts, Python functions, public news metadata and timing summaries. The tasks cover excerpts, so results may differ on longer jobs. They exclude original chats, tool use and full projects.</p>'+
 '<h3>One head-to-head pair per task</h3><p>We randomized task order and alternated which route ran first. Four pairs could run concurrently. Both got the same prompt and 90 seconds per route, including startup, checking and any fallback. The answer had to fit 60 words and include a separate verbatim quote. A failed check on DSV4.1 sent the original prompt to Astra once.</p>'+
 '<h3>What passed review</h3><p>One AI reviewer saw the source and randomly ordered answers, with model names, timing and costs hidden. A pass required all requested elements, relevant evidence, practical guidance and no material unsupported claims. This estimates usefulness. It lacks independent human validation.</p>'+
 '<h3>What earns the Cup</h3><p>We resampled matched pairs within each workflow 10,000 times. The 95% savings interval must clear '+targetLabel(d.target)+' and the upper bound on the p90 change must be at most zero. With zero tolerance for loss, the Cup requires evidence of improvement in both pass rate and completion under one-sided exact McNemar tests. Ties do not qualify. A critical error blocks the award.</p>'+
 row('Cost · paired sign flips',pText(t.p))+row('Savings without cache discounts',savingsPct(t.base.cold,t.mix.cold))+row('95% upper bound on Astra-only passes',pct(t.accuracy.upper,1))+row('Pass rate difference · two-sided, exploratory',pText(d.differenceP))+row('Pass rate improvement · one-sided',pText(t.accuracy.p))+row('Completion',pText(t.completion.p))+row('Critical errors · Astra / DSV first',t.base.critical+' / '+t.mix.critical)+row('Plan / results / review',d.plan+' / '+d.seal+' / '+d.review));
 const g=id==='languageGroup'?d.group[i]:null,miss=id==='languageMisses';
 const ids=g?g.ids:d.all.ids.filter(j=>!miss||!d.pairs[j].verified.correct||!d.pairs[j].direct.correct);
 const mark=r=>r.critical?'Critical error':r.timeout?'Timeout':!r.complete?'Incomplete':r.correct?'Pass':r.finding;
 return modal(g?g.label:miss?'Pairs with at least one miss':'All judgment pairs',
 '<p>'+(g?judgmentExamples[g.group]:'Each row compares Astra alone with the entire DSV4.1-first route. The report omits source text and answers.')+'</p>'+
 (ids.length?table(['Task','Astra','DSV first','Fallback','Astra time','Route time','Astra cost','Route cost'],ids.map(j=>{
  const r=d.pairs[j],a=r.direct,b=r.verified;
  return [j+1,mark(a),mark(b),b.fallback?'Yes':'No',secs(a.ms),secs(b.ms),cupUSD(a.cost),cupUSD(b.cost)];
 })):'<p>No misses on either route.</p>'));
}
