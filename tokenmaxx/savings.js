'use strict';
// Costs are integer nanodollars until display. Every comparison holds recorded usage constant.
let benchmark='Astra', scope='This Mac';
const dollars=n=>n==null?'Unavailable':(n<0?'−':'')+(Math.abs(n)>0&&Math.abs(n)<5000000?'<$0.01':(Math.abs(n)/1e9).toLocaleString('en-US',{style:'currency',currency:'USD'}));
function totals(values){
 const keys=['calls','tokens','priced','covered','cost','cold','astra','sol','high','long','miss','hit','out'];
 return Object.fromEntries(keys.map(k=>[k,sum(values,r=>r[k]??0)]));
}
function isTokenFactory(model){
 return model.endsWith('-tf')||Object.hasOwn(data.economics.tf,model);
}
function periodCosts(){
 const econ=data.economics;
 const list=econ.groups.filter(x=>x.day>=from&&x.day<=end);
 const by=m=>totals(list.filter(x=>x.model===m));
 const known=totals(list),tf=totals(list.filter(x=>isTokenFactory(x.model)));
 const dedicated=totals(list.filter(x=>x.model==='dsv41-dedicated'||x.model==='dsv41-turbo'));
 const observer=econ.endpoint.filter(x=>x.day>=from&&x.day<=end);
 const shared=observer.length===days.length?totals(observer):null;
 const items=[...new Set(list.map(x=>x.model))].map(m=>[m,by(m)]).sort((a,b)=>b[1].cost-a[1].cost);
 const linked=data.ledger.groups.filter(r=>r[0]>=from&&r[0]<=end);
 const tasks=data.ledger.tasks.filter(t=>t[1].slice(0,10)>=from&&t[1].slice(0,10)<=end);
 return {known,tf,dedicated,shared,items,linked,tasks};
}
const rateDetail=n=>'$'+(n/1e9).toLocaleString('en-US',{minimumFractionDigits:3,maximumFractionDigits:3});
function priceIntro(){
 const {known,tf}=periodCosts();
 const gap=tf.astra-tf.cost,unpriced=known.tokens-known.covered;
 const coverage=known.tokens?100*known.covered/known.tokens:0;
 const priced='<article class="box moneyCard"><div class="headrow"><h2>Usage at public rates</h2>'+link('Cost breakdown','savings')+'</div>'+
 '<strong>'+(known.priced?dollars(known.cost):'Unpriced')+'</strong>'+
 '<div class="coverageBar"><i style="width:'+coverage+'%"></i></div><p>'+pct(known.covered,known.tokens)+' of tokens priced · '+pct(unpriced,known.tokens)+' unpriced ('+short(unpriced)+')</p></article>';
 const difference='<article class="box moneyCard"><div class="headrow"><h2>Token Factory vs. Astra</h2><small>Same token volume</small></div>'+
 '<strong class="'+(gap>0?'ok':gap<0?'warn':'')+'">'+(tf.priced?moneyDifference(gap):'Unpriced')+'</strong>'+
 '<p>'+(tf.priced?short(tf.covered)+' tokens at public rates · '+rateDetail(tf.cost)+' vs. '+rateDetail(tf.astra):'No priced Token Factory calls')+'</p>'+
 '<p>Rate estimate only. Actual bill savings are unknown.</p></article>';
 return '<section class="moneyGrid">'+priced+difference+'</section>'+matchedSummary();
}
function matchedSummary(){
 if(data.competition?.cross)return selectiveSummary(data.competition.cross);
 if(data.competition?.semantic)return selectiveSummary(data.competition.semantic);
 if(data.competition?.guarded)return selectiveSummary(data.competition.guarded);
 if(data.competition?.selective)return selectiveSummary(data.competition.selective);
 if(data.competition?.language)return languageSummary(data.competition.language);
 const d=data.competition?.verified;
 if(!d)return '';
 const t=d.main,a=t.base,b=t.mix,n=d.pairs.length;
 return '<section class="hero matchSummary">'+
 '<div class="summaryLead"><h2 class="gold">'+icon('cup')+' Token Cup · '+n+' exact checks</h2>'+
 '<div class="total">'+savingsText(t.savings)+'</div><p>'+moneyDifference(t.gap)+' with DSV4.1 first and Astra fallback.</p>'+
 '<p>Separate test at public rates · '+date(d.day,true)+'</p></div>'+
 '<div class="summaryProof"><div><h3>Accuracy</h3><strong>'+outcomeText(t)+'</strong><p>'+b.correct+' of '+n+' correct vs. '+a.correct+' with Astra</p></div>'+
 '<div><h3>90th percentile time</h3><strong>'+timeText(b.p90-a.p90)+'</strong><p>'+secs(b.p90)+' vs. '+secs(a.p90)+' with Astra</p></div></div>'+
 '<div class="summaryFoot"><p>'+sampleCaution(d)+(d.local?' Local code scored '+d.local.correct+'/'+d.local.count+' with zero model calls.':'')+'</p>'+link('See all results','cup')+'</div></section>';
}
function moneybar(name,value,max,style){
 return '<div class="amount"><div class="row"><span>'+name+'</span><b>'+rateDetail(value)+'</b></div><div class="rail"><i style="width:'+100*value/(max||1)+'%;--color:'+style+'"></i></div></div>';
}
function savings(){
 const {known,tf,dedicated,shared,items,linked,tasks}=periodCosts();
 const compare=benchmark==='Astra'?'astra':'sol',base=benchmark==='Astra'?'GPT-6.3 Astra':'GPT-6.2 Sol';
 const gap=tf[compare]-tf.cost;
 const sample=scope==='Shared endpoint'&&shared?shared:dedicated;
 const max=Math.max(tf[compare],tf.cost),gapLabel=gap<0?'higher':'lower';
 let out='<div class="headrow"><div><h2>Public token prices</h2><p>Reprice only Token Factory requests. OpenAI usage stays unchanged.</p></div>'+switches(['Astra','Sol'],benchmark)+'</div>';
 if(data.competition&&!data.competition.verified)out+=evidence();
 if(tf.priced){
 out+='<div class="hero finance"><div><h2>Same tokens priced against '+base+'</h2><div class="total">'+moneyDifference(gap)+'</div><div class="gold">'+pct(Math.abs(gap),tf[compare])+' '+gapLabel+' at Token Factory rates</div><p>'+fmt(tf.priced)+' priced calls • '+short(tf.covered)+' tokens</p></div><div>'+moneybar(base,tf[compare],max,'#95b7ff')+moneybar('Token Factory with Flash 1017 proxy',tf.cost,max,'#ffda80')+'<p>This estimate holds tokens and cache hits fixed. Bill savings are unknown. Values are rounded independently.</p></div></div>';
 }else out+='<div class="box pad">No priced Token Factory calls in this window.</div>';
 out+='<div class="strip">'+tile('Priced usage',known.priced?dollars(known.cost):'Unavailable',pct(known.covered,known.tokens)+' coverage · '+short(known.tokens-known.covered)+' tokens excluded')+tile('OpenAI portion',known.priced>tf.priced?dollars(known.cost-tf.cost):'Unavailable',fmt(known.priced-tf.priced)+(known.priced-tf.priced===1?' priced request':' priced requests')+' at applicable rates')+tile('Cache discount',known.priced?dollars(known.cold-known.cost):'Unavailable','Compared with all input at the uncached rate. Separate from the model comparison.')+'</div>';
 out+=matchedSummary();
 out+='<div class="box pad"><div class="headrow"><h2>Is dedicated DSV4.1 worth it?</h2>'+switches(['This Mac','Shared endpoint'],shared?scope:'This Mac')+'</div>';
 if(sample.priced){
 out+='<div class="decision"><div><h3>Hosting savings are unknown</h3><p>Both routes use the same public rate. This comparison measures the model price difference only.</p></div><div>'+
 row((sample===shared?'Shared endpoint':'Dedicated')+' at the 1017 base rate',dollars(sample.cost))+row('Same traffic on '+base,dollars(sample[compare]))+row('Model price difference',dollars(sample[compare]-sample.cost))+row('Priced requests',fmt(sample.priced)+' of '+fmt(sample.calls))+'</div></div>';
 out+='<p class="explain">'+(sample===shared?'Shared observer traffic includes other clients and may include benchmarks. It overlaps this Mac. Never add the two totals.':'This Mac includes local automated traffic. ')+(shared?'':' Full shared coverage is unavailable for this period.')+' Legacy Turbo (dsv41-turbo) ran on dedicated Flash 1017 and uses the Token Factory 1017 base rate. The same rate estimates dedicated 1214 costs.</p>';
 out+='<p>Token prices alone give no reason to prefer dedicated hosting. Compare latency, reliability and correctness on matched tasks before choosing a route.</p>';
 }else out+='<p>No priced dedicated requests in this period.</p>';
 out+='</div>';
 const rows=items.map(([m,s])=>[m+(m==='dsv41-dedicated'?' (proxy)':''),fmt(s.calls),fmt(s.tokens),pct(s.covered,s.tokens),s.priced?dollars(s.cost):'Unpriced',s.priced&&Object.hasOwn(data.economics.tf,m)?dollars(s[compare]-s.cost):'N/A']);
 out+='<div class="box">'+cap('Cost by model','<small>USD • '+data.economics.asOf+' rate card</small>')+table(['Model','Requests','Tokens','Coverage','Public cost','Gap vs. '+benchmark],rows)+'<p class="block explain">'+fmt(known.tokens-known.covered)+' tokens excluded. Unknown labels, missing cache fields or unsupported rates stay unpriced. '+fmt(tf.long)+' Token Factory requests cross the OpenAI long-context threshold.</p></div>';
 if(tf.priced&&tf[compare]>0)out+='<div class="box pad"><h2>How much '+base+' work would break even?</h2><p class="explain">At the same mix of token types and context tiers, '+pct(tf.cost,tf[compare])+' of the recorded Token Factory volume would cost as much on '+base+'. A direct solution could use fewer calls. Matched runs are needed to measure that difference.</p>'+row('Selected period at public rates',dollars(known.cost))+row('Replacing Token Factory calls with '+base,dollars(known.cost+gap))+row('Difference across priced usage',pct(gap,known.cost+gap))+'</div>';
 out+=taskView(linked,tasks);
 const rateRows=[...items,...['gpt-6.3-astra','gpt-6.2-sol'].filter(m=>!items.some(([n])=>m===n)).map(m=>[m])].filter(([m])=>Object.hasOwn(data.economics.tf,m)||Object.hasOwn(data.economics.openai,m)).flatMap(([m])=>{
  const tf=data.economics.tf[m];
  if(tf)return [[m,tf[0]+' • '+tf[1],...tf[2]]];
  return data.economics.openai[m].map((a,i)=>[m,i?'Long':'Standard',...a]);
 });
 out+='<details class="box pad"><summary>Calculation and public rates</summary><p>Amounts use full precision before rounding to cents. USD per million text tokens, checked '+data.economics.asOf+'. Uncached input equals input minus cache hits. Token Factory writes are already included in input. Output includes reasoning once. The OpenAI comparison treats misses as ordinary input without paid extended caching. Above 272,000 input tokens, long prices apply to the entire OpenAI request. Pricing is per request before aggregation.</p><p>Sources include developers.openai.com/api/docs/pricing and tokenfactory.nebius.com/model-catalog.md. Rates are applied uniformly to the selected dates. They exclude subscriptions, credits, tool fees and hosting charges.</p>'+table(['Model','Tier or reference','Input','Cached','Output'],rateRows)+'</details>';
 return out;
}
function taskView(linked,tasks){
 const ready=linked.filter(r=>r[4]==='ready'||r[4]==='repaired');
 const verified=tasks.filter(t=>t[3]==='correct'&&t[6]);
 const workers=linked.filter(r=>r[3]);
 const priced=workers.filter(r=>r[9]!=null);
 return '<details class="box pad"><summary>Task evidence • '+verified.length+' fully priced correct outcomes</summary><p>'+uniq(workers,3)+' linked batches and '+uniq(workers,1)+' worker sessions. '+uniq(ready,1)+' ready for review. '+uniq(workers.filter(r=>r[4]==='held'),1)+' held. Linked worker subtotal '+(priced.length?dollars(sum(priced,r=>r[9])):'unavailable')+' is already included above.</p><p>Worker readiness does not establish a correct task. A matched direct run and an independent verdict are required to report verified savings. Unassigned requests remain in the cost totals.</p>'+(tasks.length?table(['Task','Verdict','Calls','Attributed cost'],tasks.map(t=>[t[0],t[3],t[4],t[6]?dollars(t[5]):'Incomplete'])):'')+'</details>';
}
function runCost(r){
 if(!data.economics)return '';
 const linked=data.ledger.groups.filter(x=>x[0]===r[1]&&x[1]===r[0]&&x[2]===r[2]);
 return linked.map(x=>row('Batch',x[3]||'Coordinator')+row('Attempt',x[4]||'Coordinator')+row('Task verdict',x[7]||'Unlinked')+row('Attributed public cost',dollars(x[9]))+(x[10]==null?'':row('Attempt duration',x[10]+'s'))).join('');
}
