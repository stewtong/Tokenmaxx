'use strict';
const workExamples={
 docs:'Check heading levels and locate verification and risk sections in technical document outlines.',
 ops:'Reconcile time budgets, inputs, declared outputs and fallback settings across VM requests.',
 code:'Review function signatures, required arguments, returns and error handlers in Python source.',
 research:'Rank dated public sources by confidence, primary status and publication evidence.',
 load:'Find failures, the slowest successful observation and p90 latency in real endpoint traces.'
};
const pText=p=>p==null?'Unavailable':p<.001?'p < 0.001':'p = '+p.toFixed(3);
const savingsText=v=>v==null?'Unpriced':v===0?'Same cost':pct(Math.abs(v),1)+(v>0?' lower cost':' higher cost');
const timeText=ms=>ms===0?'Equal':(Math.abs(ms)<1000?Math.abs(ms)+' ms':secs(Math.abs(ms)))+(ms<0?' faster':' slower');
const moneyDifference=v=>v==null?'Unpriced':v===0?'Equal':cupUSD(Math.abs(v))+(v>0?' less':' more');
function dailyBand(test,target,reference='Original estimate'){
 const bounds=test.interval.savings;
 if(!bounds)return '<p>Complete prices required for a cost interval.</p>';
 const low=Math.floor(Math.min(-.05,bounds[0]-.04,test.savings-.04)*10)/10;
 const high=Math.ceil(Math.max(target+.06,bounds[1]+.05,test.savings+.04)*10)/10;
 const pos=x=>100*(x-low)/(high-low);
 const mark=x=>pos(x).toFixed(3)+'%';
 const label=x=>pct(x,1).replace('-','−');
 return '<div class="confidence"><div class="confTitle"><b>95% savings interval</b><b>'+label(bounds[0])+' to '+label(bounds[1])+'</b></div>'+
 '<div class="confScale" aria-hidden="true"><i class="confZero" style="left:'+mark(0)+'"></i><i class="confTarget" style="left:'+mark(target)+'"></i>'+
 '<i class="confSpan" style="left:'+mark(bounds[0])+';width:'+(pos(bounds[1])-pos(bounds[0])).toFixed(3)+'%'+'"></i><i class="confPoint" style="left:'+mark(test.savings)+'"></i>'+
 '<span style="left:'+mark(0)+'">0%</span><span style="left:'+mark(target)+'">'+targetLabel(target)+'</span></div>'+
 '<div class="confKey"><span>● &nbsp;Observed savings</span><span>┊ &nbsp;'+reference+'</span></div></div>';
}
const targetLabel=x=>Number((100*x).toFixed(2))+'%';
const outcomeText=t=>t.mix.correct===t.base.correct?'Tied':t.mix.correct>t.base.correct?'More correct':'Fewer correct';
function awardText(t){
 if(t.joint)return 'Cup awarded';
 if((t.beats??t.significant)&&t.critical&&!t.speed&&t.base.correct===t.mix.correct&&t.base.complete===t.mix.complete)
  return 'No Cup · Accuracy and completion tied. Speed is uncertain.';
 const reasons=[];
 if(!(t.beats??t.significant))reasons.push(t.savings==null?'missing prices':'cost threshold');
 if(!t.accuracy.passed)reasons.push('accuracy');
 if(!t.completion.passed)reasons.push('completion');
 if(!t.speed)reasons.push('speed');
 if(!t.critical)reasons.push('critical errors');
 return 'No Cup · '+reasons.join(', ')+' '+(reasons.length===1?'needs':'need')+' review';
}
function sampleCaution(d){
 const t=d.main;
 const slow=d.group.filter(g=>g.mix.p90>g.base.p90).sort((u,v)=>(v.mix.p90-v.base.p90)-(u.mix.p90-u.base.p90))[0];
 const observed=t.joint?'All statistical checks passed.':(!t.accuracy.passed||!t.speed)?'Accuracy or speed could fall on new tasks.':'Some Cup checks remain open.';
 return observed+(slow?' '+slow.label+' was '+timeText(slow.mix.p90-slow.base.p90)+' at p90.':'');
}
function tradeCards(d,verified){
 const t=d.main,a=t.base,b=t.mix,n=d.cases??d.pairs.length;
 const card=(label,value,note,detail,pass)=>'<section class="box dailyMetric"><h3>'+label+'</h3><strong>'+value+'</strong><p>'+note+'</p><div class="'+(pass?'ok':'warn')+'">'+detail+'</div></section>';
 const target=verified?targetLabel(d.target):'0%';
 const cost=t.beats??t.significant;
 const compare=verified?'DSV4.1 first':'Fixed mix';
 return '<div class="strip">'+
 card('Cost vs. Astra',moneyDifference(t.gap),compare+' '+cupUSD(b.cost)+' · Astra '+cupUSD(a.cost),
 !t.interval.savings?'Missing price evidence':cost?'Savings clear '+target+(verified?' target':' · '+pText(t.p)):'Savings above '+target+' unproven',cost)+
 card('Accuracy · '+outcomeText(t).toLowerCase(),b.correct+' / '+n,'Astra '+a.correct+' / '+n+' · '+t.accuracy.losses+' extra '+(t.accuracy.losses===1?'miss':'misses'),
 'Extra miss risk ≤ '+pct(t.accuracy.upper,1)+' at 95% confidence',t.accuracy.passed)+
 card('Speed · 90th percentile',timeText(b.p90-a.p90),compare+' '+secs(b.p90)+' · Astra '+secs(a.p90),
 '95% range · '+t.interval.speed.map(timeText).join(' to '),t.speed)+'</div>';
}
function decisionReason(d){
 const t=d.main;
 if(t.joint)return '';
 const reasons=[];
 if(!t.accuracy.passed||!t.completion.passed){
  const metrics=[!t.accuracy.passed?'accuracy':'',!t.completion.passed?'completion':''].filter(Boolean).join(' and ');
  reasons.push('The strict '+metrics+' '+(metrics.includes(' and ')?'tests require':'test requires')+' evidence of improvement. A tie cannot pass.');
 }
 if(!t.speed)reasons.push('The timing interval allows a slowdown.');
 if(!t.critical)reasons.push('A critical error blocks the award.');
 if(!(t.beats??t.significant))reasons.push(t.savings==null?'Prices are incomplete.':'The cost evidence misses the threshold.');
 return '<div class="awardNote"><b>Why no Cup?</b> '+reasons.join(' ')+'</div>';
}
function dailyCup(c){
 const d=c.daily,t=d.main,a=t.base,b=t.mix,n=d.cases,p=d.source;
 const title=awardText(t);
 const reference=targetLabel(d.registeredTarget);
 const note=moneyDifference(t.gap)+' across '+n+' matched tasks. Original estimate · '+reference+'.';
 const fg=d.group.filter(g=>g.changed);
 const routing=fg.length?'DSV4.1 handled '+fg.map(g=>g.label.toLowerCase()).join(', ')+'. Astra handled the remaining tasks.':'All tasks stayed on Astra.';
 const controls='<div class="headrow holdtop dailyTabs">'+cupTabs(c)+'<div class="flex">'+action('Sample','dailySample')+action('Statistical tests','dailyStats')+'</div></div>';
 const hero='<section class="hero dailyHero"><div><h2 class="gold">'+icon('cup')+' '+title+'</h2><div class="total">'+savingsText(t.savings)+'</div><p>'+note+'</p>'+
 '<div class="dailyPrices"><span>All Astra <b>'+cupUSD(a.cost)+'</b></span><span>Fixed mix <b>'+cupUSD(b.cost)+'</b></span></div></div>'+
 '<div>'+dailyBand(t,d.registeredTarget)+'<p>'+routing+' Costs use public rates with Flash 1017 as the dedicated proxy.</p></div></section>';
 const cards=tradeCards(d,false)+decisionReason(d);
 const results=d.group.map((g,i)=>[action(g.label,'dailyGroup:'+i),g.ids.length,g.changed?'DSV4.1':'Astra',g.base.correct+' / '+g.ids.length,g.mix.correct+' / '+g.ids.length,secs(g.base.p90),secs(g.mix.p90),cupUSD(g.base.cost),cupUSD(g.mix.cost)]);
 const changed=sum(fg,g=>g.ids.length);
 const rerun=a.cost==null||b.cost==null||d.constant.cost==null?null:d.constant.cost-b.cost;
 const effect=rerun==null?'':rerun===0?' The Astra reruns cost the same in total.':' The independent Astra reruns cost '+moneyDifference(rerun)+' in total.';
 const extras=d.group.map(g=>g.models[g.changed?'solo':'direct']);
 const bothCost=extras.some(r=>r.cost==null)?null:sum(extras,r=>r.cost);
 const changedCost=d.constant.cost==null||a.cost==null?null:a.cost-d.constant.cost;
 const repeatCheck='<section class="box dailyRepeat">'+
 '<div><h3>What the '+changed+' switches saved</h3><p>Holding the '+(n-changed)+' unchanged Astra results fixed gives <b>'+savingsPct(a.cost,d.constant.cost)+' savings</b> ('+moneyDifference(changedCost)+').'+effect+'</p></div>'+
 '<div><h3>Both rounds • Exploratory</h3><p>The mix saved <b>'+savingsPct(d.repeats.direct.cost,bothCost)+'</b> and got <b>'+sum(extras,r=>r.correct)+' of '+(2*n)+'</b> right. '+fg.map(g=>g.label+' · DSV4.1 '+g.models.solo.correct+'/'+(2*g.ids.length)+' vs. Astra '+g.models.direct.correct+'/'+(2*g.ids.length)).join(' · ')+'</p></div></section>';
 const tableMain='<section class="box">'+cap('The fixed mix vs. all Astra',action('Compare both models','dailyModels'))+
 table(['Workflow','Tasks','Mix route','Astra correct','Mix correct','Astra p90','Mix p90','Astra cost','Mix cost'],results)+
 '<div class="matchnote"><p>The table shows the preassigned pairs. Each workflow opens the individual results. Repeated Astra calls can vary in cache hits, output length and time.</p></div></section>';
 const explanation='<div class="box pad"><h2>What the test can establish</h2>'+
 '<p class="explain">'+n+' registered pairs determine the result. Both models ran twice on each task. The model comparison shows all '+(4*n)+' runs. The task mix reflects '+p.matched+' of '+p.window+' recent session summaries. The work consists of read-only checks with exact answers.</p>'+
 row('Completed · Astra / mix',a.complete+' / '+b.complete)+row('Critical errors · Astra / mix',a.critical+' / '+b.critical)+row('95% interval for p90 change',t.interval.speed.map(timeText).join(' to '))+
 row('95% upper bound on additional misses',pct(t.accuracy.upper,1))+row('Cost per correct result · Astra / mix',cupUSD(a.unit)+' / '+cupUSD(b.unit))+
 row('Cached input · Astra / mix',pct(a.cached,a.inputs)+' / '+pct(b.cached,b.inputs))+row('Savings without cache discounts',savingsPct(a.cold,b.cold))+
 row('Public rate card',date(d.rate,true))+'<p class="explain">This sample cannot measure open-ended writing quality, customer conversations or complete coding sessions. Client labels do not confirm serving revisions.</p></div>';
 return controls+hero+cards+repeatCheck+tableMain+explanation;
}
function dailyInspect(id,i){
 const d=data.competition.daily,t=d.main,p=d.source;
 if(id==='dailySample')return modal('How the sample was built',
  '<p>We tagged the latest '+p.window+' saved work sessions from '+date(p.first)+' through '+date(p.last,true)+' using keywords. '+p.matched+' matched at least one category. '+p.multi+' matched several and split their weight equally. We excluded '+(p.window-p.matched)+' unmatched sessions.</p>'+
  '<p>Counts reflect the mix of saved sessions. They do not weight by dollars, tokens or time. Each category uses previously unused archive records, screened excerpts and independent answer keys.</p>'+
  d.group.map(g=>'<h3>'+g.label+' • '+g.ids.length+' tasks</h3><p>'+workExamples[g.group]+'</p>').join('')+
  row('Plan',d.plan)+row('Results',d.seal));
 if(id==='dailyStats')return modal('How to read the result',
  '<p>We assigned the baseline Astra round before collection. The opposite round supplies the fixed mix response. Each task counts once in the main comparison. The tests use a zero tolerance for quality or speed loss.</p>'+
  '<h3>Cost</h3><p>We tested whether the mix lowered average spend. We flipped the sign of each paired cost difference at random '+fmt(d.draws)+' times. Savings require a one-sided p-value below 0.05 and a 95% savings interval above zero. The dashed line marks the previous '+targetLabel(d.registeredTarget)+' estimate. The cost test compares against zero.</p>'+
  '<h3>Accuracy and completion</h3><p>Both accuracy and completion must pass. A one-sided exact McNemar test counts pairs where the two outcomes differed. At zero margin an observed tie cannot establish no loss. The one-sided 95% binomial upper bound describes the risk that Astra is right and the mix is wrong.</p>'+
  row('Correct only with the mix',t.accuracy.gains)+row('Correct only with Astra',t.accuracy.losses)+row('Accuracy test',pText(t.accuracy.p))+row('Completion test',pText(t.completion.p))+
  '<h3>Speed</h3><p>For both intervals, each bootstrap draw samples tasks with replacement within workflows. It keeps the pair together and recomputes the full p90. The upper end of the 95% change interval must be at most zero. Timeouts count as 90 seconds and fail the answer check.</p>'+
  '<p>The overall test requires all checks to pass with no critical errors. These intervals describe sampled tasks and assume independent pairs. Shared runs and repeated templates can reduce the effective sample size.</p>');
 if(id==='dailyModels')return modal('Exploratory model comparison',
   '<p class="dailyComparison">Two runs for each model on every task. These observations overlap the primary comparison and cannot supply extra independent cases. No route was changed after scoring.</p>'+
   table(['Workflow','Astra correct','DSV4.1 correct','Astra p90','DSV4.1 p90','Astra cost','DSV4.1 cost'],[...d.group,{label:'All',ids:d.results,models:d.repeats}].map(g=>{
    const a=g.models.direct,b=g.models.solo;
    return [g.label,a.correct+' / '+g.ids.length*2,b.correct+' / '+g.ids.length*2,secs(a.p90),secs(b.p90),cupUSD(a.cost),cupUSD(b.cost)];
   }))+row('DSV4.1 savings over '+(2*d.cases)+' runs',savingsPct(d.repeats.direct.cost,d.repeats.solo.cost))+row('All '+(4*d.cases)+' benchmark calls',d.repeats.direct.cost==null||d.repeats.solo.cost==null?'Unpriced':cupUSD(d.repeats.direct.cost+d.repeats.solo.cost)));
 if(id==='dailyGroup'){
  const g=d.group[i];
  return modal(g.label,'<p>'+workExamples[g.group]+'</p>'+row('Fixed route',g.changed?'DSV4.1':'Astra')+'<p>Mix repeat shows the other round. It does not enter the primary test.</p>'+
   row('Primary Astra p90 / mix p90',secs(g.base.p90)+' / '+secs(g.mix.p90))+
   table(['Task','Astra','Mix','Astra time','Mix time','Mix repeat'],g.ids.map(j=>{
     const pair=d.results[j],r=d.baseline[j],a=pair.direct[r],b=pair[g.changed?'solo':'direct'][1-r];
     return [j+1,cupVerdict(a),cupVerdict(b),secs(a.ms),secs(b.ms),cupVerdict(pair[g.changed?'solo':'direct'][r])];
   })));
 }
}
