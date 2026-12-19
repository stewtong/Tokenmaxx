'use strict';
const $=id=>document.getElementById(id);
const escapeText=value=>String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'","&#39;");
function readReport(){
 const report=JSON.parse($('payload').textContent,(k,v)=>{
  if(/[<>"'&]/.test(k))throw Error('Invalid field');
  return typeof v==='string'?escapeText(v):v;
 });
 if(!report||!Array.isArray(report.rows)||!report.rows.every(r=>Array.isArray(r)&&r.length===12&&typeof r[2]==='string'&&Number.isInteger(r[11])&&r[11]>=0&&r[11]<=r[3]&&(r[11]===0?r[10]===null:Number.isFinite(r[10])))||typeof report.demo!=='boolean'||!Number.isFinite(Date.parse(report.start))||!Number.isFinite(Date.parse(report.end))||report.start>report.end||(!report.demo&&!report.exportKind&&!report.economics?.groups))throw Error('Incomplete report');
 return report;
}
const data=readReport();
const site=data.demo&&data.studies?publicDemo:null;
const fmt=n=>n.toLocaleString('en-US'), short=n=>n.toLocaleString('en-US',{notation:'compact',maximumFractionDigits:2});
const pct=(a,b)=>b?(100*a/b).toFixed(1)+'%':'N/A', money=n=>'$'+n.toFixed(2);
const sum=(rs,f)=>rs.reduce((a,r)=>a+f(r),0), uniq=(rs,i)=>new Set(rs.map(r=>r[i])).size;
const only=(rs,i)=>rs.every(r=>r[i]!=null)?sum(rs,r=>r[i]):null;
function stat(rs){
 const input=sum(rs,r=>r[4]),cached=only(rs,5),output=sum(rs,r=>r[6]);
 return {input,cached,output,total:input+output,fresh:cached===null?null:input-cached,reason:only(rs,7),calls:sum(rs,r=>r[3]),sessions:uniq(rs,0),models:uniq(rs,2)};
}
const addDay=(d,n)=>new Date(Date.parse(d+'T00:00Z')+86400000*n).toISOString().slice(0,10);
const date=(d,year=false)=>new Date(d+'T00:00Z').toLocaleDateString('en-US',{timeZone:'UTC',month:'short',day:'numeric',year:year?'numeric':undefined});
const paths={overview:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',cup:'M7 3h10v6a5 5 0 0 1-10 0zM7 5H3q0 7 5 7m9-7h4q0 7-5 7M12 14v6m-5 1h10',tokens:'M4 6a8 3 0 1 0 16 0 8 3 0 1 0-16 0v12a8 3 0 0 0 16 0V6M4 12a8 3 0 0 0 16 0',records:'M12 2l3 6 7 1-5 5 1 7-6-3-6 3 1-7-5-5 7-1z',runs:'M3 5h1m4 0h13M3 12h1m4 0h13M3 19h1m4 0h13',moon:'M20 15A9 9 0 0 1 9 3a9 9 0 1 0 11 12z',sun:'M7 12a5 5 0 1 0 10 0 5 5 0 1 0-10 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1',right:'M4 12h16m-6-6 6 6-6 6'};
paths.savings='M12 2v20m5-15c0-5-10-5-10 0s10 3 10 9-10 5-10 0';
const icon=k=>'<svg aria-hidden="true" class="icon" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none"><path d="'+paths[k]+'"/></svg>';
const labels={cup:'Token Cup',overview:'Overview',...(data.demo||data.exportKind?{}:{savings:'Savings'}),tokens:'Tokenomics',records:'Personal records',runs:'Run explorer'};
const colors=['var(--a)','var(--b)','var(--c)','var(--d)','var(--e)'];
const key=(label,color)=>'<span class="key"><i class="dot" style="--color:'+color+'"></i>'+label+'</span>';
const row=(k,v)=>'<div class="row"><span>'+k+'</span><b>'+v+'</b></div>';
const cap=(title,action='')=>'<div class="cap"><h2>'+title+'</h2>'+action+'</div>';
const table=(hs,body)=>'<div class="table"><table><thead><tr>'+hs.map(h=>'<th>'+h+'</th>').join('')+'</tr></thead><tbody>'+body.map(r=>'<tr>'+r.map(c=>'<td>'+c+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
const tile=(title,value,note)=>'<div class="box pad"><h3>'+title+'</h3><div class="value">'+value+'</div><p>'+note+'</p></div>';
const action=(title,id)=>'<button class="action" data-action="'+id+'">'+title+icon('right')+'</button>';
const link=(title,id)=>'<a class="action" '+(id==='cup'?'data-cup ':'')+'href="#'+id+'">'+title+icon('right')+'</a>';
const personal=!data.demo&&!data.exportKind;
const periods={Day:'Latest day',Week:'Last 7 days',Month:'Month to date'};
if(personal)periods.Full=data.start>addDay(data.end,-29)?'Full range':'Last 30 days';
if(data.exportKind)periods.All='Full range';
const switches=(names,chosen,latest)=>'<div class="switch'+(latest?' cupSwitch':'')+'">'+names.map((n,i)=>'<button data-choice="'+n+'" aria-pressed="'+(n===chosen)+'">'+(periods[n]||n)+(latest&&i===0?' <span class="latestTag">Latest</span>':'')+'</button>').join('')+'</div>';
let period=personal?'Full':data.exportKind?'All':'Week',view='overview',track=data.competition?.cross?'Sol':data.competition?.semantic?'Semantic':data.competition?.guarded?'Guarded':data.competition?.selective?'Selective':data.competition?.language?'Judgment':data.competition?.verified?'Verified':data.competition?.daily?'Daily 100':data.competition?.holdout?'Holdout':data.competition?.routing?.length?'Routing':data.competition?'Models':'Workflows',model='',day='',page=0,from,days,rs,shown;
const end=data.end,defaultTrack=track;
function modal(title,body){
 $('info').innerHTML='<h2 id="modalTitle">'+title+'</h2>'+body;
 if(!$('modal').open)$('modal').showModal();
 $('modal').scrollTop=0;
}
function chart(){
 let groups=days.map(d=>[d,stat(rs.filter(r=>r[1]===d))]);
 if(days.length===1){

  // Daily rows may span several hours. Show models instead of inferring hourly usage.
  groups=byModel().slice(0,5).map(([m,s])=>[m,s,m]);
 }
 const max=Math.max(1,...groups.map(g=>g[1].total)),step=10**Math.floor(Math.log10(max/4)),top=Math.ceil(max/(4*step))*4*step;
 const cs=['#668dfb','#67dccb','#ffda80'];
 let bars=groups.map(([d,s,m],i)=>{
  const label=m||date(d),tip=label+' • '+(s.total?fmt(s.total)+' tokens':'No requests recorded');
  const vals=[s.cached??0,s.fresh??s.input,s.output];
  const segments=vals.map((v,j)=>v?'<span style="height:'+v/top*100+'%;--color:'+cs[j]+'"></span>':'').reverse().join('');
  if(m)return '<button class="modelBar" data-action="model:'+m+'" data-hint="'+tip+'" aria-label="'+tip+'"><span>'+m+'</span><span class="stack">'+segments.replaceAll('height:','width:')+'</span><b>'+short(s.total)+'</b></button>';
  const tick=days.length<=7?date(d):i%Math.ceil(days.length/6)===0?d.slice(-2):'';
  return '<button class="bar" data-hint="'+tip+'" aria-label="'+tip+'" data-action="'+(m?'model:'+m:'day:'+d)+'" '+(!s.total?'aria-disabled="true"':'')+'>'+segments+'<small data-short="'+(m?tick:tick.slice(-2))+'">'+tick+'</small></button>';
 }).join('');
 const s=stat(rs);
 const plot=days.length===1?'<div class="rankPlot">'+bars+'</div>':'<div class="chart"><div class="axis">'+[0,1,2,3,4].map(i=>'<span style="bottom:'+25*i+'%">'+short(top*i/4)+'</span>').join('')+'</div><div class="plot">'+bars+'</div></div>';
 return '<div class="hero usageChart"><div><h2>Total tokens</h2><div class="total">'+short(s.total).replace(/([KMBT])$/,'<em>$1</em>')+'</div><div class="exact">'+fmt(s.total)+' tokens across '+fmt(s.sessions)+(data.exportKind?' rows':' sessions')+'</div><div class="counts"><div><b>'+fmt(s.calls)+'</b><span>Requests</span></div><div><b>'+s.models+'</b><span>Model groups</span></div><div><b>'+(s.cached===null?'N/A':pct(s.cached,s.input))+'</b><span>of input cached</span></div></div></div><div class="chartbox"><div class="charttop"><div class="legend">'+key('Cached input',cs[0])+key(s.cached===null?'Input':'New input',cs[1])+key('Output',cs[2])+'</div><span id="tip" aria-live="polite">'+(days.length===1?'Top models by tokens':'')+'</span></div>'+plot+'</div></div>';
}
function byModel(){
 return Array.from(new Set(rs.map(r=>r[2]))).map(m=>[m,stat(rs.filter(r=>r[2]===m))]).sort((a,b)=>b[1].total-a[1].total);
}
function models(limit=Infinity){
 let all=byModel(),total=stat(rs).total;
 return '<div class="box">'+cap('Model usage',limit===Infinity?link('Explore runs','runs'):link('All models','tokens'))+table(['Model','Requests','Tokens','Share'],all.slice(0,limit).map(([m,s],i)=>{
 let c=colors[i%5];
 return ['<button data-action="model:'+m+'">'+key(m,c)+'</button>',fmt(s.calls),fmt(s.total),'<div class="track"><div class="rail"><i style="--color:'+c+';width:'+100*s.total/(total||1)+'%"></i></div><span>'+pct(s.total,total)+'</span></div>'];
 }))+'</div>';
}
function breakdown(s){
 const parts=s.cached===null?[['All input',s.input,0],['Output',s.output,2]]:[['Cached input',s.cached,0],['New input',s.fresh,1],['Output',s.output,2]];
 let a=0;
 const stops=parts.map(([k,v,i])=>{const start=a;a+=100*v/(s.total||1);return colors[i]+' '+start+'% '+a+'%'}).join(',');
 return '<div class="box">'+cap('Share of all tokens',link('Tokenomics','tokens'))+'<div class="ring" style="background:conic-gradient('+stops+')"><strong>'+short(s.fresh??s.input)+'</strong><small>'+(s.fresh==null?'Input':'New input')+' tokens</small></div><div class="block">'+parts.map(([k,v,i])=>row(key(k,colors[i]),'<span>'+fmt(v)+' <small>'+pct(v,s.total)+'</small></span>')).join('')+'</div></div>';
}
function exportSummary(){
 const priced=rs.filter(r=>r[11]);
 return '<section class="strip">'+tile('Reported cost',priced.length?dollars(sum(priced,r=>r[10])):'Unavailable',priced.length+' of '+rs.length+' rows include cost')+tile('Matched savings','Unknown','Run tokenmaxx cup with paired results')+tile('Data source',data.exportKind,'One local export. Each row is a request.')+'</section>';
}
function routeTotals(){
 const groups={'OpenAI Codex':[],'Token Factory':[],Other:[]};
 for(const row of rs){
  const name=row[2];
  if(isTokenFactory(name))groups['Token Factory'].push(row);
  else if(/^(gpt-|codex-|o[134])/.test(name))groups['OpenAI Codex'].push(row);
  else groups.Other.push(row);
 }
 const cards=Object.entries(groups).filter(([,rows])=>rows.length).map(([label,rows])=>{
  const s=stat(rows);
  return tile(label,short(s.total)+' tokens',fmt(s.calls)+(s.calls===1?' request · ':' requests · ')+fmt(s.total)+' tokens');
 });
 return '<div class="strip" id="route-totals">'+cards.join('')+'</div>';
}
function overview(){
 return (site?site.preview():data.exportKind?exportSummary():data.demo?'':routeTotals()+priceIntro())+chart()+'<div class="split overview">'+models(5)+breakdown(stat(rs))+'</div>'+(site||data.competition?.verified?'':evidence());
}
function evidence(){
 if(site)return site.preview();
 if(data.exportKind)return '';
 if(data.competition){
  const c=data.competition,n=c.cross?.pairs.length??c.semantic?.pairs.length??c.guarded?.pairs.length??c.selective?.pairs.length??c.language?.pairs.length??c.verified?.pairs.length??c.daily?.cases??c.holdout?.cases??c.cases;
  return '<div class="box pad">'+link('Compare '+n+' matched tasks in Token Cup','cup')+'<p>'+defaultTrack+' uses a fixed sample independent of the usage dates above.</p></div>';
 }
 if(data.demo){
  const ids=new Set(rs.map(r=>r[0])),cases=data.cases.filter(c=>ids.has(c[6])),correct=sum(cases,c=>c[3]);
  const times=cases.map(c=>c[4]).sort((a,b)=>a-b);
  return '<div class="strip">'+tile('Verified outcomes',correct+' / '+cases.length,pct(correct,cases.length)+' correct in the demo')+tile('Cost per correct result',money(sum(cases,c=>c[5])/100/correct),'Synthetic charges across all cases')+tile('Time to verdict',times[Math.ceil(times.length*.9)-1]+'s','90th percentile in the demo')+'</div>';
 }
 return '<div class="box pad"><div class="cap" style="padding:0 0 8px"><h2>Outcome coverage</h2>'+link('Token Cup','cup')+'</div><p>Public token prices estimate the cost of recorded usage. Accuracy and time to verdict need independently checked tasks. This import includes automated activity. Days without records have no bars.</p></div>';
}
function tokenomics(){
 const s=stat(rs);
 return '<div class="strip">'+tile('Input',fmt(s.input),s.cached===null?'Incomplete cache coverage':fmt(s.cached)+' cached input tokens')+tile('Output',fmt(s.output),s.reason===null?'Reasoning breakdown unavailable':fmt(s.reason)+' reasoning tokens included')+tile('Tokens per request',fmt(Math.round(s.total/s.calls)),'Average across '+fmt(s.calls)+' requests')+'</div>'+models()+evidence();
}
function records(){
 const daily=days.map(d=>[d,stat(rs.filter(r=>r[1]===d))]).filter(x=>x[1].calls);
 const best=k=>daily.slice().sort((a,b)=>b[1][k]-a[1][k])[0];
 return '<div class="strip">'+[['total','Most tokens'],['calls','Most requests'],['sessions','Most active sessions']].map(([k,v])=>tile(v,fmt(best(k)[1][k]),date(best(k)[0],true))).join('')+'</div><div class="box">'+cap('Daily activity','<small>Usage milestones only</small>')+table(['Day','Sessions','Requests','Input cached','Tokens'],daily.reverse().map(([d,s])=>[action(date(d),'day:'+d),fmt(s.sessions),fmt(s.calls),s.cached===null?'N/A':pct(s.cached,s.input),fmt(s.total)]))+'</div>'+evidence();
}
let search='',sort='recent',size=25;
const unitCost=r=>r[11]===r[3]&&r[10]!=null?r[10]:null;
const rowPrice=r=>unitCost(r)!=null?dollars(r[10]):r[11]?dollars(r[10])+' partial':'Unpriced';
function runs(){
 const picker=(name,values,v)=>'<select aria-label="Filter by '+name+'" id="'+name+'"><option value="">All '+name+'s</option>'+values.map(x=>'<option '+(x===v?'selected':'')+'>'+x+'</option>').join('')+'</select>';
 const select=(id,label,values,current)=>'<select id="'+id+'" aria-label="'+label+'">'+values.map(([value,text])=>'<option value="'+value+'" '+(value===current?'selected':'')+'>'+text+'</option>').join('')+'</select>';
 const q=search.trim().toLowerCase();
 shown=rs.filter(r=>(!model||r[2]===model)&&(!day||r[1]===day)&&(!q||[r[0],r[1],r[2],date(r[1]),date(r[1],true)].join(' ').toLowerCase().includes(q)));
 if(sort==='tokens')shown.sort((a,b)=>b[4]+b[6]-a[4]-a[6]);
 if(sort==='cost')shown.sort((a,b)=>(unitCost(b)??-1)-(unitCost(a)??-1));
 if(sort==='requests')shown.sort((a,b)=>b[3]-a[3]);
 const s=stat(shown),pages=Math.max(1,Math.ceil(shown.length/size));
 page=Math.min(Math.max(0,page),pages-1);
 const start=page*size;
 const sorts=[['recent','Most recent'],['tokens','Most tokens'],['requests','Most requests']];
 if(!data.demo)sorts.push(['cost','Highest cost']);
 const controls='<div class="filters runFilters"><input id="query" type="search" placeholder="Search session, model or date" aria-label="Search session, model or date" value="'+escapeText(search)+'">'+picker('model',byModel().map(x=>x[0]),model)+picker('day',days.slice().reverse(),day)+select('sort','Sort by',sorts,sort)+action('Reset','clearRuns')+'</div>';
 const details=fmt(s.sessions)+(data.exportKind?' rows · ':' sessions · ')+fmt(s.calls)+' requests · '+fmt(s.total)+' tokens'+(data.demo?'':' · '+(shown.some(r=>r[11])?dollars(sum(shown,r=>r[10]??0))+' for '+fmt(sum(shown,r=>r[11]||0))+' priced requests':'No priced requests'));
 const head=['Session','Day','Model','Requests','Input','Output','Total'];
 if(!data.demo)head.push(data.exportKind?'Reported cost':'Public cost');
 const list=shown.slice(start,start+size).map((r,i)=>{
  const values=[action(r[0],'run:'+(start+i)),date(r[1]),r[2],fmt(r[3]),fmt(r[4]),fmt(r[6]),fmt(r[4]+r[6])];
  if(!data.demo)values.push(rowPrice(r));
  return values;
 });
 const pager='<div class="cap pager"><span aria-live="polite">'+(shown.length?fmt(start+1)+' to '+fmt(start+list.length)+' of ':'')+fmt(shown.length)+' rows</span>'+
 '<div class="flex">'+select('size','Rows per page',[25,50,100].map(n=>[n,n+' per page']),size)+
 '<button class="outline" data-action="prev" '+(!page?'disabled':'')+'>Previous</button><label>Page <input id="jump" type="number" min="1" max="'+pages+'" value="'+(page+1)+'"> of '+pages+'</label>'+
 '<button class="outline" data-action="next" '+(page+1===pages?'disabled':'')+'>Next</button></div></div>';
 return '<section class="box runTable">'+cap('Session activity',controls)+'<p class="block">'+details+'</p><p class="block">One row per session, model and day.'+(data.demo?'':' Unpriced requests stay visible and contribute no dollar amount. Cost sorting puts incomplete rows last.')+'</p>'+pager+(list.length?table(head,list)+pager.replace('id="size"','id="sizeBottom"').replace('id="jump"','id="jumpBottom"'):'<p class="pad">No matches. Try another session, date or model.</p>')+'</section>';
}
function standings(){
 const cases=data.cases.filter(c=>c[0]===track);
 const stats=Array.from(new Set(cases.map(c=>c[1]))).map(name=>{
 const list=cases.filter(c=>c[1]===name),correct=sum(list,c=>c[3]),cost=sum(list,c=>c[5])/100;
 return {name,list,correct,cost,unit:cost/correct,p90:list.map(c=>c[4]).sort((a,b)=>a-b)[Math.ceil(.9*list.length)-1]};
 });
 const base=stats[0];
 for(const s of stats){
 s.reason=s.correct<base.correct?'Lower accuracy':s.p90>base.p90?'Slower p90':s===base?'Baseline':s.unit<base.unit?'Qualified':'Higher cost';
 s.delta=pct(base.unit-s.unit,base.unit);
 }
 const order={'Qualified':0,'Baseline':1,'Higher cost':2,'Lower accuracy':3,'Slower p90':3};
 return stats.sort((a,b)=>order[a.reason]-order[b.reason]||a.unit-b.unit);
}
function cup(){
 if(site)return site.cup();
 if(data.competition)return measuredCup();
 if(!data.demo)return '<section class="box pad"><h2>Compare two routes on your own tasks</h2><p>Run <code>tokenmaxx cup</code> for a local CSV template. Enter both costs, grades and times for each task. Run <code>tokenmaxx cup pairs.csv</code> to compare them.</p></section><div class="hero cup"><div><span class="gold">Awaiting matched cases</span><h2>No Cup awarded</h2><p>Session counts and token totals cannot establish which configuration costs less for the same correct work.</p></div></div><div class="box pad">'+cap('What qualifies a run?')+row('Identical tasks and a direct baseline','Missing')+row('Complete task costs','Missing')+row('Independent verdicts and timing','Missing')+'</div><div class="box pad"><h2>Try a sample competition</h2><p>Compare fictional models and workflows in an isolated demo. Your usage stays separate.</p><br><a class="outline" href="../demo/index.html#cup">Open demo</a></div>';
 const list=standings(),winner=list.find(s=>s.reason==='Qualified');
 return '<div class="headrow">'+switches(['Models','Workflows'],track)+'<span class="mut">Fixed demo set • 100 cases per entry</span></div><div class="hero cup"><svg class="medal" viewBox="0 0 100 116" aria-hidden="true"><path fill="#5c8afa" d="M22 50 3 107l22-9 14 18 11-49 11 49 14-18 22 9-19-57Z"/><circle cx="50" cy="47" r="46" fill="#ffdc80"/><circle cx="50" cy="47" r="39" stroke="#865317" stroke-width="4" stroke-dasharray="1 3" fill="none"/><circle cx="50" cy="47" r="32" fill="#172f69"/><path fill="#ffdc80" d="M50 21l7 17 19 1-15 12 5 18-16-10-16 10 5-18-15-12 19-1Z"/></svg><div><span class="gold">Demo champion</span><h2>'+winner.name+'</h2><p>'+(track==='Workflows'?'Two reviewers checked the same case in parallel.':'Iris handled each case in a single pass.')+'</p></div><div class="prize"><strong>'+winner.delta+'</strong><p>lower cost per correct result</p></div></div><div class="box">'+cap('Sample standings','<small>Lower cost wins at equal or better accuracy and speed</small>')+table(['Entry','Correct','p90','Cost / correct','Result'],list.map(s=>[action(s.name,'case:'+s.name),s.correct+'%',s.p90+'s',money(s.unit),s===winner?'<b class="ok">Winner</b>':s.reason]))+'</div><div class="box pad"><p>These fictional cases illustrate the scoring rule. The cheapest entry misses the 96% accuracy baseline. Every entry completes the same 100 cases. Real awards require matched evidence and uncertainty checks.</p></div>';
}
function render(){
 view=Object.hasOwn(labels,location.hash.slice(1))?location.hash.slice(1):site||data.demo||data.competition?'cup':'overview';
 from=period==='All'?data.start:period==='Full'?addDay(end,-29):period==='Day'?end:period==='Week'?addDay(end,-6):end.slice(0,8)+'01';
 if(from<data.start)from=data.start;
 days=[];for(let d=from;d<=end;d=addDay(d,1))days.push(d);
 rs=data.rows.filter(r=>r[1]>=from&&r[1]<=end);
 const nav=document.querySelector('nav');
 if(site)document.querySelector('.word').href='#cup';
 if(!nav.children.length)nav.innerHTML=Object.entries(labels).map(([k,v])=>'<a href="#'+k+'" '+(view===k?'aria-current="page"':'')+'>'+icon(k)+'<span>'+v+'</span><b class="narrow">'+({overview:'Home',savings:'Savings',cup:'Cup',tokens:'Tokens',records:'Records',runs:'Runs'})[k]+'</b></a>').join('');
 for(const a of nav.children){
  if(a.hash==='#'+view)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');
 }
 $('controls').innerHTML='<div class="heading"><div><h1>'+labels[view]+'</h1><div class="meta">'+(view==='cup'?'Model and workflow comparisons':(from===end?'':date(from)+' to ')+date(end,true)+' &nbsp; / &nbsp; '+data.zone.replaceAll('_',' '))+'</div></div>'+(view==='cup'?'':switches(Object.keys(periods),period))+'</div>';
 $('screen').className='deck';
 $('screen').innerHTML=view!=='cup'&&!rs.length?'<div class="box pad"><h2>No recorded requests</h2><p>Choose a wider range or import a directory containing Codex request records.</p></div>':({overview,savings,tokens:tokenomics,cup,records,runs})[view]();
 const round=data.competition?.[{'Sol':'cross','Semantic':'semantic','Guarded':'guarded','Selective':'selective','Judgment':'language','Verified':'verified','Daily 100':'daily','Holdout':'holdout'}[track]]??data.competition;
 $('foot').textContent=view==='cup'&&round?'Matched runs • '+date(round.day,true)+' • Separate from usage totals • '+(round.plan||round.id):data.exportKind?'Imported data':data.demo?'Synthetic records only':'Local Codex snapshot through '+data.cutoff.slice(0,16).replace('T',' ')+' • '+data.zone.replaceAll('_',' ')+' • Includes automated activity';
 if(site)site.decorate();
 if(data.exportKind){
  $('foot').textContent='Local '+data.exportKind+' export. Each row represents a request.';
  $('source').onclick=$('coverage').onclick=()=>modal('Local export','<p>Only the supplied costs are counted. Unpriced rows have no dollar estimate. Each row receives a separate label. Sessions cannot be inferred from this export.</p>');
 }
}
function reset(){model='';day='';page=0;search='';sort='recent'}
function refreshExplorer(id,position){
 render();
 const field=$(id);
 if(field){field.focus({preventScroll:true});if(position!=null)field.setSelectionRange(position,position)}
}
function jumpTo(field){
 if(!field.value)return;
 page=Math.trunc(Number(field.value))-1;
 refreshExplorer(field.id);
}
function go(){if(view==='runs')render();else location.hash='runs'}
$('screen').onclick=e=>{
 const b=e.target.closest('button');if(!b||b.getAttribute("aria-disabled"))return;
 if(site&&b.dataset.setup){site.setup(b.dataset.setup);return}
 if(site&&b.dataset.study){site.change('study',b.dataset.study,true);return}
 if(b.dataset.choice){
  const v=b.dataset.choice;
  if(view==='cup')track=v;
  else if(['Astra','Sol'].includes(v))benchmark=v;
  else scope=v;
  render(); document.querySelector('[data-choice="'+v+'"]').focus({preventScroll:true});return;
 }
 const command=b.dataset.action||'',cut=command.indexOf(':');
 const k=cut<0?command:command.slice(0,cut),v=cut<0?undefined:command.slice(cut+1);
 if(k==='clearRuns'){reset();refreshExplorer('query');return}
 if(data.competition?.selective&&k.startsWith('selective'))return selectiveInspect(k,+v);
 if(data.competition?.language&&k.startsWith('language'))return languageInspect(k,+v);
 if(data.competition?.verified&&k.startsWith('verified'))return verifiedInspect(k,+v);
 if(data.competition?.daily&&k.startsWith('daily'))return dailyInspect(k,+v);
 if(data.competition&&['rules','intervals','trial','workflow','pairs','holdInfo','holdGroup'].includes(k))return cupDetail(k,+v);
 if(k==='model'){reset();model=v;go()}
 if(k==='day'){reset();day=v;go()}
 if(k==='next'||k==='prev'){
  page+=k==='next'?1:-1;render();
  $('jump').focus({preventScroll:true});document.querySelector('.pager').scrollIntoView({block:'nearest'});return;
 }
 if(k==='run'){
 const r=shown[+v],s=stat([r]);
 modal('Session '+r[0],'<p>'+date(r[1],true)+' • '+r[2]+'</p>'+row('First and last request',r[8]+' to '+r[9])+row('Requests',s.calls)+row('Input',fmt(s.input))+row('Cached input included',s.cached===null?'Unknown':fmt(s.cached))+row('Output',fmt(s.output))+row('Reasoning included',s.reason===null?'Unknown':fmt(s.reason))+row('Total tokens',fmt(s.total))+(data.demo?'':row(data.exportKind?'Reported cost':'Public cost',rowPrice(r))+row('Priced requests',fmt(r[11])+' of '+fmt(r[3])))+runCost(r)+'<p>Request timestamps do not measure task completion time.</p>');
 }
 if(k==='case'){
 const s=standings().find(x=>x.name===v);
 modal(s.name,money(s.cost)+' across '+s.correct+' correct outcomes. '+money(s.unit)+' each.<br><br>'+table(['Case','Verdict','Time','Cost'],s.list.map(c=>[c[2],c[3]?'Correct':'Incorrect',c[4]+'s',money(c[5]/100)])));
 }
};
$('screen').oninput=e=>{
 if(e.target.id==='query'){search=e.target.value;page=0;refreshExplorer('query',e.target.selectionStart)}
};
$('screen').onkeydown=e=>{
 if(e.key==='Enter'&&e.target.id.startsWith('jump')){e.preventDefault();jumpTo(e.target)}
};
$('screen').onchange=e=>{
 const {id,value}=e.target;
 if(site&&site.change(id,value))return;
 if(id.startsWith('jump'))return jumpTo(e.target);
 if(id==='model')model=value;
 else if(id==='day')day=value;
 else if(id==='sort')sort=value;
 else if(id.startsWith('size'))size=Number(value);
 else return;
 page=0;refreshExplorer(id);
};
$('controls').onclick=e=>{if(e.target.dataset.choice){period=e.target.dataset.choice;reset();render();document.querySelector('#controls [data-choice="'+period+'"]').focus({preventScroll:true})}};
function hint(e){if($('tip'))$('tip').textContent=e.target.closest('[data-hint]')?.dataset.hint||''}
$('screen').onmouseleave=()=>{if($('tip'))$('tip').textContent=days.length===1?'Top models by tokens':''};
$('screen').onmouseover=hint;$('screen').onfocusin=hint;
$('source').textContent=data.demo?'Demo':'Local data';
$('source').onclick=$('coverage').onclick=()=>modal('Import details',data.demo?'<p>Fictional cases only. All pricing and results are synthetic.</p>':'<p>Codex request records from '+data.start+' through '+data.cutoff.slice(0,16).replace('T',' ')+'. '+data.zone+'. Includes automatic reviews, tools that run Codex, tests and probes. Unknown models are grouped as Other.</p>'+Object.entries(data.issues).map(([k,v])=>row(k,fmt(v))).join('')+'<p>Request IDs are counted once. Files with only cumulative snapshots are excluded. A day without events means no observed activity in the selected logs. Reimport to refresh.</p>');
if(data.demo&&!site)$('banner').innerHTML='<div class="notice"><b>Demo • Fictional usage and awards</b><span>Separate from your personal data</span></div>';
if(!data.demo&&!data.exportKind&&Date.now()-Date.parse(data.cutoff)>86400000)$('banner').innerHTML='<div class="notice">This snapshot is over a day old. Run the import again for newer data.</div>';
function theme(dark){document.documentElement.classList.toggle('dark',dark);$('theme').innerHTML=icon(dark?'sun':'moon')}
let dark=matchMedia('(prefers-color-scheme: dark)').matches;
try{const saved=localStorage.getItem('tokenmaxx-theme');if(saved)dark=saved==='dark'}catch{}
theme(dark);
$('theme').onclick=()=>{dark=!dark;theme(dark);try{localStorage.setItem('tokenmaxx-theme',dark?'dark':'light')}catch{}};
document.querySelector('.skip').onclick=e=>{e.preventDefault();$('main').focus()};
document.addEventListener('click',e=>{if(e.target.closest('a[data-cup]'))track=defaultTrack});
window.onhashchange=()=>{
 const onNav=document.activeElement.closest('nav a');
 if($('modal').open)$('modal').close();
 if(location.hash!=='#runs')reset();
 render();
 if(!onNav)$('main').focus({preventScroll:true});
 window.scrollTo(0,0);
};
render();
document.body.classList.add('ready');
