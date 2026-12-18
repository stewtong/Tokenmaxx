'use strict';
const trialInterval=values=>values?.map(v=>pct(v,1)).join(' to ')??'Unavailable';
function selectiveVerdict(d){
 const t=d.main,a=t.base,b=t.mix,parts=[];
 const lost=a.correct-b.correct,quality=lost===1?'one fewer answer passed':lost+' fewer answers passed';
 if(t.joint)return 'Cup awarded. All four checks passed.';
 if(!t.beats&&b.correct<a.correct&&t.speed&&t.critical&&a.complete===b.complete)return 'No Cup. '+quality.replace(/^./,s=>s.toUpperCase())+'. Savings above '+targetLabel(d.target)+' remain uncertain.';
 if(!t.beats)parts.push(t.interval.savings?.[1]<d.target?'savings fell short of '+targetLabel(d.target):'savings above '+targetLabel(d.target)+' are unproven');
 if(!t.critical)parts.push('a critical error occurred');
 if(lost>0)parts.push(quality);
 else if(!t.accuracy.passed)parts.push('a quality loss remains possible');
 if(b.p90>a.p90)parts.push('p90 was '+timeText(b.p90-a.p90));
 else if(!t.speed)parts.push('a slowdown remains possible');
 if(b.complete<a.complete)parts.push('fewer tasks finished');
 else if(!parts.length&&!t.completion.passed)parts.push('equal completion is unproven');
 return 'No Cup. '+new Intl.ListFormat('en').format(parts).replace(/^./,s=>s.toUpperCase())+'.';
}
function selectiveSummary(d){
 const t=d.main,a=t.base,b=t.mix,n=d.pairs.length;
 return '<section class="hero matchSummary"><div class="summaryLead"><h2 class="gold">'+icon('cup')+' Token Cup · '+(d.sol?'Sol review':d.semantic?'Semantic review':d.checks?'Astra fallback':'Selective routing')+'</h2>'+
 '<div class="total">'+savingsText(t.savings)+'</div><p>'+moneyDifference(t.gap)+' across '+n+' judgment tasks vs. Astra alone.</p><p>Separate test at public token rates · '+date(d.day,true)+'</p></div>'+
 '<div class="summaryProof"><div><h3>Blind review</h3><strong>'+b.correct+' / '+n+' passed</strong><p>Astra alone · '+a.correct+' / '+n+'</p></div>'+
 '<div><h3>90th percentile time</h3><strong>'+timeText(b.p90-a.p90)+'</strong><p>'+secs(b.p90)+' vs. '+secs(a.p90)+' with Astra</p></div></div>'+
 '<div class="summaryFoot"><p>'+selectiveVerdict(d)+'</p>'+link('See the routing test','cup')+'</div></section>';
}
function semanticResults(d){
 const x=d.checks,v=d.semantic;
 const stat=(n,label,note)=>'<div><strong>'+n+'</strong><b>'+label+'</b><p>'+note+'</p></div>';
 const durations=v.medianMs.every(n=>n!=null)?'Median time was '+secs(v.medianMs[0])+' without fallback and '+secs(v.medianMs[1])+' with it.':'';
 return '<section class="box guardResults">'+cap(d.sol?'What did Sol catch?':'What did the second DSV4.1 call catch?',action('Inspect DSV drafts','selectiveDrafts'))+
 '<div class="guardGrid">'+stat(v.missed?v.caught+' / '+v.missed:'None','Bad drafts flagged',x.slipped+' slipped through')+
 stat(v.format,'Format rejections','Before semantic review')+
 stat(x.fixed,'Astra corrections',d.all.fallbacks+' fallback calls in total')+
 stat(x.extra,'Good drafts replaced',x.harmed+' became misses')+'</div>'+
 '<div class="matchnote"><b>DSV4.1 passed '+(x.total-x.missed)+' tasks alone and '+d.main.mix.correct+' with fallback. '+durations+'</b><p>'+
 x.total+' drafts cost '+cupUSD(v.drafts)+', '+v.count+(d.sol?' Sol':' DSV4.1')+' reviews cost '+cupUSD(v.cost)+' and '+d.all.fallbacks+' Astra calls cost '+cupUSD(d.all.extraCost)+'. All three are included above.</p></div></section>';
}
function fallbackResults(d){
 const x=d.checks,old=d.calibration,times=d.all.fallbackMs;
 const timing=times.length?' The longest fallback took '+secs(Math.max(...times))+' end to end.':'';
 const before=x.total-x.missed;
 const count=(n,label,detail)=>'<div><strong>'+n+'</strong><b>'+label+'</b><p>'+detail+'</p></div>';
 return '<section class="box guardResults">'+cap('Did fallback fix the mistakes?',action('Inspect DSV drafts','selectiveDrafts'))+
 '<div class="guardGrid">'+count(x.missed?x.caught+' / '+x.missed:'None to flag','Bad drafts flagged',x.slipped+' missed by the checks')+
 count(x.fixed,'Astra corrections',(x.caught-x.fixed)+(x.caught-x.fixed===1?' flagged error remains':' flagged errors remain'))+
 count(x.extra,'Good drafts flagged',d.all.fallbacks+' total fallback calls')+
 count(cupUSD(d.all.extraCost),'Fallback cost','Included in the total')+'</div>'+
 '<div class="matchnote"><b>On '+x.total+' tasks, DSV4.1 passed '+before+' alone and '+d.changed.mix.correct+' with fallback. Astra alone passed '+d.changed.base.correct+'.'+timing+'</b><p>We tuned the checks on '+(old.missed+old.good)+' earlier DSV4.1 replies. They caught '+old.caught+' of '+old.missed+' misses and flagged '+old.extra+' good replies there.'+'</p></div></section>';
}
function routingTrack(c){
 return track==='Sol'?c.cross:track==='Semantic'?c.semantic:track==='Guarded'?c.guarded:c.selective;
}
function selectiveCup(c){
 const d=routingTrack(c),t=d.main,a=t.base,b=t.mix,n=d.pairs.length,changed=d.changed,stable=d.unchanged;
 const controls='<div class="headrow holdtop dailyTabs">'+cupTabs(c)+'<div class="flex">'+action('Method','selectiveMethod')+action('Inspect pairs','selectiveAll')+'</div></div>';
 const target=targetLabel(d.target);
 const hero='<section class="hero dailyHero"><div><h2 class="gold">'+icon('cup')+(d.sol?' DSV4.1 + Sol review':d.semantic?' Semantic review':d.checks?' DSV4.1 + Astra fallback':' Selective routing')+' vs. Astra alone · '+n+' new tasks</h2>'+
 '<div class="total">'+savingsText(t.savings)+'</div><b>'+selectiveVerdict(d)+'</b>'+
 '<p>'+(d.semantic?'DSV4.1 drafted every answer. '+(d.sol?'Sol':'DSV4.1')+' reviewed '+d.semantic.count+' in fresh sessions. Astra took over '+d.all.fallbacks+' times.':'DSV4.1 first for '+changed.n+' runbook and latency decisions. Astra for the other '+stable.n+' tasks.')+'</p></div>'+
 '<div>'+dailyBand(t,d.target,'Savings target')+'<p>'+(t.beats?'The entire interval clears '+target+'.':t.interval.savings?.[1]<d.target?'Even the upper bound falls short of '+target+'.':'The lower bound must beat '+target+'.')+' Public token prices estimate usage cost. Bill savings are unknown.</p></div></section>';
 const metric=(label,value,body,note,ok)=>'<section class="box dailyMetric"><h3>'+label+'</h3><strong>'+value+'</strong><p>'+body+'</p><div class="'+(ok?'ok':'warn')+'">'+note+'</div></section>';
 const totalCost=v=>d.sol&&v!=null?'$'+(v/1e9).toFixed(3):cupUSD(v);
 const cards='<div class="strip">'+
 metric('Estimated token cost',moneyDifference(t.gap),totalCost(b.cost)+' vs. '+totalCost(a.cost)+' with Astra',t.significant?'Savings above zero · '+pText(t.p):t.interval.savings?.[0]<0&&t.interval.savings[1]>0?'The interval includes zero savings':'Savings above zero unproven',t.beats)+
 metric('Quality · blind review',b.correct+' / '+n+' passed',a.correct+' passed with Astra alone',d.sol?'Only Astra passed '+t.accuracy.losses+' · 95% upper bound '+pct(t.accuracy.upper,1):'Pass rate difference · '+pText(d.differenceP),t.accuracy.passed)+
 metric('Speed · 90th percentile',timeText(b.p90-a.p90),secs(b.p90)+' vs. '+secs(a.p90)+' with Astra','95% interval · '+verifiedRange(t.interval.speed),t.speed)+'</div>';
 const groups=[...d.group].sort((x,y)=>Number(y.switched)-Number(x.switched));
 const workflows='<section class="box">'+cap(d.semantic?'How did each workflow perform?':'Which tasks used DSV4.1?',action('Review misses','selectiveMisses'))+
 table(['Workflow',d.semantic?'Fallbacks':'First model','Astra passed','Route passed','Astra p90','Route p90','Cost change'],groups.map(g=>[
 action(g.label,'selectiveGroup:'+d.group.indexOf(g)),d.semantic?g.fallbacks:g.switched?'<b>DSV4.1</b>':'Astra',verifiedScore(g.base,g.ids.length),
 '<b class="'+(g.mix.correct<g.base.correct?'warn':'')+'">'+verifiedScore(g.mix,g.ids.length)+'</b>',secs(g.base.p90),'<b class="'+(g.mix.p90>g.base.p90?'warn':'')+'">'+secs(g.mix.p90)+'</b>',moneyDifference(g.base.cost==null||g.mix.cost==null?null:g.base.cost-g.mix.cost)]))+
 (d.semantic?'<div class="matchnote"><b>'+t.accuracy.losses+' passed only with Astra alone. '+t.accuracy.gains+' passed only with semantic review.</b><p>Each route had 90 seconds per task, including launch, verification and any fallback.</p></div></section>':
 '<div class="matchnote"><b>On the '+changed.n+' switched tasks, '+changed.mix.correct+' passed with routing vs. '+changed.base.correct+' with Astra.</b>'+
 '<p>'+(d.all.fallbacks===0?'No DSV4.1 reply triggered a fallback.':d.all.fallbacks+' of the '+changed.n+' DSV4.1 replies triggered an Astra fallback.')+' The other '+stable.n+' pairs ran Astra twice. '+stable.mix.correct+' passed on the routing side vs. '+stable.base.correct+' on the baseline.</p></div></section>');
 const compare=(name,r)=>[name,cupUSD(r.cost),cupUSD(r.unit),r.correct,r.complete,r.calls,secs(r.median),secs(r.p90)];
 const extra=a.correct-b.correct;
 const rework=extra>0&&t.gap>0?'<p>Fixes averaging '+cupUSD(t.gap/extra)+' for each of the '+extra+' extra misses would use up the token savings. Repair costs were not measured.</p>':'';
 const costs='<section class="box">'+cap('Cost per accepted answer','<small>All measured attempts included</small>')+
 table(['Route','Total','Per pass','Passed','Completed','Calls','Median','p90'],[compare('Astra alone',a),compare(d.sol?'With Sol review':d.checks?'With checks':'Selective routing',b)])+
 '<div class="matchnote"><b>One AI reviewer graded the answers blind.</b>'+(d.semantic?'<p>In randomized order, the reviewer rejected '+d.semantic.positionMisses[0]+' answers shown first and '+d.semantic.positionMisses[1]+' shown second. Presentation order may have affected these grades. The price and timing measurements are independent of grading.</p>':'')+rework+'<p>Acceptance depends on that review. The test used short prompts built from real work, with no tool use. Costs exclude offline review, subsequent corrections and subscriptions. Dedicated DSV4.1 uses the Token Factory Flash 1017 base rate as a proxy.</p></div></section>';
 const sensitivity=(label,u)=>[label,moneyDifference(u.gap),savingsPct(u.base.cost,u.mix.cost),trialInterval(u.interval.savings),verifiedScore(u.mix,n),secs(u.mix.p90)];
 const checks='<section class="box">'+cap(d.semantic?'What if only some tasks used semantic review?':'How much did switching models save?','<small>Same tasks · shared Astra controls</small>')+
 table(['Replay','Difference','Savings','95% interval','Passed','p90'],[sensitivity('Runbooks + latency',d.held),sensitivity('Latency only',d.latencyOnly)])+
 '<div class="matchnote"><p>Both replays reuse the original Astra result wherever the first model stays the same. This removes variation on unchanged tasks. The headline uses independent runs. Only that result counts toward the Cup.</p></div></section>';
 return controls+hero+cards+(d.semantic?semanticResults(d):d.checks?fallbackResults(d):'')+workflows+costs+checks;
}
function selectiveInspect(id,i){
 const d=routingTrack(data.competition),t=d.main;
 if(id==='selectiveDrafts'){
  const ids=d.group.filter(g=>g.switched).flatMap(g=>g.ids);
  const badge=ok=>ok?'<b class="ok">Pass</b>':'<b class="warn">Miss</b>';
  return modal('DSV4.1 drafts and final answers','<p>Flagged drafts received a separate review after final answers were graded. An unflagged draft was the final answer.</p>'+
   table(['Task','DSV4.1','Trigger','Astra fallback','Final','Astra alone'],ids.map(j=>{
    const b=d.pairs[j].verified;
    return [j+1,badge(b.draftPassed??b.correct),b.trigger??'None',b.fallback?'Yes':'No',badge(b.correct),badge(d.pairs[j].direct.correct)];
   })));
 }
 if(id==='selectiveMethod')return modal(d.semantic?'How semantic review was tested':'How selective routing was tested',
 '<p>Workflow tags matched '+d.matched+' of '+d.window+' recent session summaries. We used that mix to write '+d.pairs.length+' new tasks from screened technical documents, runbooks, Python functions, public news leads and endpoint measurements. No source file from the earlier rounds was reused.</p>'+
 (d.semantic?'<h3>One draft and a separate review</h3><p>DSV4.1 drafted an answer with supporting text. A separate '+(d.sol?'OpenAI Sol (GPT-6.2)':'DSV4.1')+' session checked valid drafts against the request and source for factual support, omitted conditions, numerical errors and reasoning. '+(d.sol?'The 15 latency tasks draw on one benchmark sweep. Each route appeared first in 50 grading pairs. ':'The two sessions use the same model and can make the same mistake. ')+'Astra received only the original task after a rejection or invalid output.</p>'+row('Passed semantic review',d.semantic.passed)+row('Invalid draft formats',d.semantic.format)+row('Invalid review decisions',d.semantic.invalid)+row('Review prompt',d.gate):
 '<h3>Routes chosen before launch</h3><p>The router used known workflow labels. DSV4.1 answered runbook and latency questions first. An invalid response, an answer over 60 words or a missing verbatim quote triggered one fresh Astra attempt. '+(d.checks?'We also checked for wording that suggests unsupported certainty about spikes, failure counts or traffic comparability, overstated coverage, mixed checks, missing conditions and causal claims. A flag sends the original prompt to Astra without the draft. These patterns can miss paraphrases. Check version '+d.gate+'.':'These checks cannot judge substance.')+' Astra answered the other tasks directly.</p>')+
 '<p>Each pair used a fresh Astra control. Task order was randomized and each route went first on half the pairs. The 90-second deadline includes launch, local checks and any fallback. Workflow labels were available for the replays. Timing excludes classification, offline grading and rework.</p>'+
 '<h3>Blind acceptance</h3><p>One AI reviewer saw the task, source and randomly ordered replies without route, cost or time. Each pass required every requested element, relevant evidence, usable advice and no material unsupported claim. This is a judgment of usefulness without independent human validation. Related sources can make the task intervals look narrower than they are.</p>'+
 '<h3>What earns the Cup</h3><p>We resampled matched tasks within workflows 10,000 times. The 95% interval must lie above '+targetLabel(d.target)+' savings. The upper bound for p90 change must be at most zero. With zero tolerance for loss, the registered one-sided exact McNemar tests require evidence of improvement in both acceptance and completion. Ties cannot prove zero loss. A critical error blocks the award.</p>'+
 row('Savings above zero · paired test',pText(t.p))+row('Pass rate difference · two-sided, exploratory',pText(d.differenceP))+row('Acceptance improvement',pText(t.accuracy.p))+row('Completion improvement',pText(t.completion.p))+row('Critical errors · Astra / route',t.base.critical+' / '+t.mix.critical)+row('Switched tasks · upper 95% bound on Astra-only passes',pct(d.changed.quality.upper,1))+row('Without cache discounts',savingsPct(t.base.cold,t.mix.cold))+row('Price snapshot',date(d.rate,true))+row('Plan / results / review',d.plan+' / '+d.seal+' / '+d.review));
 const g=id==='selectiveGroup'?d.group[i]:null,miss=id==='selectiveMisses';
 const ids=g?g.ids:d.all.ids.filter(j=>!miss||!d.pairs[j].verified.correct||!d.pairs[j].direct.correct);
 const mark=r=>r.critical?'Critical error':r.timeout?'Timeout':!r.complete?'Incomplete':r.correct?'Pass':r.finding;
 return modal(g?g.label:miss?'Pairs with at least one miss':'All routing pairs','<p>'+(g?judgmentExamples[g.group]:'Task numbers refer to this round only. Sources and replies stay out of the dashboard.')+'</p>'+
 (ids.length?table(['Task','First model','Astra','Route','Fallback','Astra time','Route time','Astra cost','Route cost'],ids.map(j=>{
  const r=d.pairs[j],a=r.direct,b=r.verified;
  return [j+1,d.group.find(x=>x.ids.includes(j)).switched?'DSV4.1':'Astra',mark(a),mark(b),b.fallback?'Yes':'No',secs(a.ms),secs(b.ms),cupUSD(a.cost),cupUSD(b.cost)];
 })):'<p>No misses on either route.</p>'));
}
