const root = document.querySelector('#app');
const names=['Event brief','Channel plan','Asset studio','Launch review'];

let role=null, channels={}, plans=[], plan=null, step=0, view='planner', editing=new Set(), busy=false;
let trail=[], briefDraft=null, authMode='demo', accountEmail=null;

const esc = v => String(v ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

const money = n => new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',minimumFractionDigits:0,maximumFractionDigits:2}).format(n);

const icons = {

 grid:'<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',

 clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',

 file:'<path d="M6 3h8l5 5v13H6z M14 3v6h5 M9 13h7 M9 17h7"/>',

 arrow:'<path d="M4 12h15m-6-6 6 6-6 6"/>',
 back:'<path d="M20 12H5m6-6-6 6 6 6"/>',
 chevron:'<path d="m9 18 6-6-6-6"/>',
 lock:'<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',

 check:'<path d="m5 12 4 4L19 6"/>',

 spark:'<path d="m12 2 2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5z"/>',

 calendar:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v5m10-5v5M3 11h18"/>',

 users:'<circle cx="9" cy="8" r="3"/><path d="M3 20v-2a6 6 0 0 1 12 0v2m1-15a3 3 0 0 1 0 6m2 3a5 5 0 0 1 3 5"/>',

 wallet:'<rect x="3" y="5" width="18" height="15" rx="3"/><path d="M21 10h-6v5h6"/>'

};

function icon(k){return '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+(icons[k]||icons.file)+'</svg>'}

async function api(path,body){

 const r=await fetch('/api'+path,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});

 const data=await r.json(); if(!r.ok) throw Error(data.error||'Request failed'); return data;

}

let noticeTimer;

function notice(s){const el=document.querySelector('#notice'); el.textContent=s;el.className='visible';clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>el.className='',4500)}

async function run(fn){if(busy)return;busy=true;try{await fn()}catch(e){notice(e.message)}finally{busy=false}}

async function refresh(){plans=await api('/plans')}

async function enter(){
 try {
  const session=await api('/session');
  role=session.role;authMode=session.authMode||'demo';accountEmail=session.email||(role?role+'@example.edu':null);
  if(role==='marketing'){
   channels=(await api('/config')).channels;await refresh();
   if(plans.length){
    try {await openPlan(plans[0].id)}
    catch(error){plan=null;step=0;view='planner';render();notice('The saved campaign could not be opened. Select another campaign or start a new one.')}
   } else render();
  } else render();
 } catch(error) {
  root.innerHTML='<main class="login"><div class="login-card"><div class="restricted-logo">'+logo()+'</div><p class="eyebrow">CAMPAIGN PLANNER</p><h1>Workspace could not load</h1><p class="muted">Check the connection to the application server, then try again.</p><button class="primary" data-action="retry">Try again</button></div></main>';
 }
}
async function openPlan(id){plan=await api('/plans/'+id);step=plan.status==='planning'?1:plan.status==='drafting'?2:3;view='planner';briefDraft=null;editing.clear();render()}

function newPlan(){plan=null;step=0;view='planner';briefDraft=null;editing.clear();render()}

function dateDefault(){let d=new Date();d.setDate(d.getDate()+30);return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-')}

function logo(){
 return '<span class="brandmark" aria-hidden="true"><svg viewBox="0 0 36 36" fill="none"><path d="M7 11.5 18 5l11 6.5L18 18 7 11.5Z" fill="currentColor"/><path d="m7 17.5 11 6.5 11-6.5v4L18 28.5 7 21.5v-4Z" fill="currentColor" opacity=".85"/><path d="m7 24 11 6.5 11-6.5v3L18 33 7 27v-3Z" fill="currentColor" opacity=".65"/></svg></span>';
}
function loginFrame(fields, preview=false){
 root.innerHTML='<main class="auth-layout"><section class="auth-brand"><div class="auth-brand-lockup">'+logo()+'<div><strong>EDMO 360</strong><small>Admissions platform</small></div></div><div class="auth-story"><p class="eyebrow">CAMPAIGN OPERATIONS</p><h2>Campaign planning,<br>with review built in.</h2><p>Plan outreach, review creative assets, and coordinate campaign launches from one workspace.</p><div class="auth-flow"><span>'+icon('file')+' Brief</span><i>→</i><span>'+icon('spark')+' Plan</span><i>→</i><span>'+icon('check')+' Launch</span></div></div><div class="auth-foot">EDMO 360 <span>·</span> Campaign Planner</div></section><section class="auth-entry"><div class="auth-card"><div class="auth-mobile-brand">'+logo()+' <strong>EDMO 360</strong></div><p class="eyebrow">CONNECTED UNIVERSITY</p><h1>Workspace access</h1><p class="muted">'+(preview?'Choose a role to explore the campaign workspace.':'Sign in to access your campaign workspace.')+'</p>'+fields+'</div></section></main>';
}
function login(){
 if(authMode==='accounts'){
  loginFrame('<form id="login"><label>Work email<input name="email" type="email" autocomplete="username" required placeholder="name@example.edu"></label><label>Password<input name="password" type="password" autocomplete="current-password" required></label><button class="primary">Sign in '+icon('arrow')+'</button></form><p class="auth-help">Access is assigned by your workspace administrator.</p>');
  return;
 }
 loginFrame('<form id="login"><label>Workspace role<select name="role"><option value="marketing">Marketing</option><option value="advisor">Admissions advisor</option></select></label><label>Password<input name="password" type="password" value="connected-demo" required></label><button class="primary">Sign in '+icon('arrow')+'</button></form><p class="auth-help">Demo access · Marketing: connected-demo<br>Advisor: advisor-demo</p>');
}
function availableStep(){
 return !plan?0:plan.status==='planning'?1:plan.status==='drafting'?(plan.assets.every(a=>a.approved)?3:2):3;
}
function remember(){
 if(view==='planner' && step===1 && plan?.status==='planning' && document.querySelector('#options')){
  plan.options=readOptions();
 }
 if(view==='planner' && step===0 && document.querySelector('#brief')){
  briefDraft=Object.fromEntries(new FormData(document.querySelector('#brief')));
 }
 trail.push({step,view,planId:plan?.id??null,briefDraft});
 if(trail.length>50)trail.shift();
}
function visitStep(id){
 if(id===step && view==='planner')return;
 remember();step=id;view='planner';editing.clear();render();
}
async function goBack(){
 if(trail.length){
  const previous=trail.pop();
  if((plan?.id??null)!==previous.planId){
   plan=previous.planId===null?null:await api('/plans/'+previous.planId);
  }
  step=previous.step;view=previous.view;briefDraft=previous.briefDraft;
  editing.clear();render();return;
 }
 if(view==='audit'){view='planner';render();return}
 if(step>0){step--;view='planner';editing.clear();render()}
}
function shell(content){
 const section=view==='audit'?'Activity log':names[step];
 const canBack=trail.length>0 || step>0 || view==='audit';
 return '<div class="layout"><aside class="sidebar"><div class="brand">'+logo()+'<div><strong>Campaign Planner</strong><small>EDMO 360 workspace</small></div></div><div class="side-label">WORKSPACE</div><button class="nav active" data-action="planner">'+icon('grid')+' Campaign workspace</button><div class="side-label recent">CAMPAIGNS</div><button class="new" data-action="new">+ New campaign</button><div class="saved">'+plans.slice(0,8).map(p=>'<button data-action="open" data-id="'+p.id+'" class="saved-item '+(plan?.id===p.id?'current':'')+'">'+icon('file')+'<span>'+esc(p.title)+'</span></button>').join('')+'</div><div class="side-bottom"><div class="avatar">CU</div><div><strong>Connected University</strong><small>Institution workspace</small></div></div></aside><section class="main"><header><div class="header-location"><button class="back-control" data-action="back" '+(!canBack?'disabled':'')+' aria-label="Go back">'+icon('back')+' <span>Back</span></button><div class="crumb"><span class="crumb-root">Campaign Planner</span><span class="crumb-divider">'+icon('chevron')+'</span><strong>'+esc(section)+'</strong></div></div><div class="account-wrap"><button class="account" data-action="account-toggle" aria-expanded="false" aria-controls="account-menu"><span class="avatar mini">M</span><span class="account-name">Marketing</span>'+icon('chevron')+'</button><div class="account-menu" id="account-menu" hidden><strong>Marketing account</strong><small>'+esc(accountEmail||'marketing@example.edu')+'</small><button data-action="logout">Sign out</button></div></div></header><main class="workspace">'+content+'</main></section></div>';
}
function lockedStep(){
 const required=availableStep(), message=step===1?'Create an event brief to generate channel recommendations.':step===2?'Approve a channel plan to generate campaign assets.':'Approve every asset before confirming launch.';
 return '<section class="panel locked-panel"><div class="symbol">'+icon('lock')+'</div><p class="eyebrow">STEP '+String(step+1).padStart(2,'0')+'</p><h2>'+esc(names[step])+' is not ready</h2><p class="muted">'+message+'</p><div class="footer"><button class="primary" data-action="step" data-id="'+required+'">Go to '+esc(names[required])+' '+icon('arrow')+'</button></div></section>';
}

function render(){

 if(!role){login();return}

 if(role==='advisor'){root.innerHTML='<main class="login"><div class="login-card"><div class="restricted-logo">'+logo()+'</div><p class="eyebrow">ADMISSIONS ADVISOR</p><h1>Access restricted</h1><p class="muted">Admissions advisors cannot open the planner. Switch to Marketing to test the campaign workflow.</p><button class="primary" data-action="logout">Sign in as Marketing '+icon('arrow')+'</button></div></main>';return}

 let html='';

 if(view==='audit'){html='<div class="pagehead"><p class="eyebrow">GOVERNANCE</p><h1>Activity log</h1><p class="muted">Recorded activity for '+esc(plan?.brief.title||'the selected campaign')+'.</p></div>'+auditPanel();root.innerHTML=shell(html);return}

 html='<div class="pagehead"><div><p class="eyebrow">MARKETING WORKSPACE</p><h1>Campaign Planner</h1><p class="muted">Turn an event brief into reviewed, launch-ready campaigns.</p></div><div class="head-actions">'+(plan?'<button class="secondary" data-action="audit">'+icon('clock')+' Activity log</button>':'')+'<span class="pill"><span class="dot"></span> '+(plan?esc(({planning:'Draft plan',drafting:'In review',launched:'Launched'})[plan.status]||plan.status):'New campaign')+'</span></div></div>';

 html+='<nav class="steps" aria-label="Campaign steps">'+names.map((n,i)=>'<button class="step '+(i===step?'chosen':i<availableStep()?'done':i>availableStep()?'locked':'')+'" data-action="step" data-id="'+i+'" '+(i===step?'aria-current="step"':'')+'><span class="stepnum">'+(i<availableStep()?icon('check'):String(i+1).padStart(2,'0'))+'</span><span>'+n+'</span></button>').join('')+'</nav>';
 html+=step>availableStep()?lockedStep():step===0?briefForm():step===1?optionsPanel():step===2?assetsPanel():launchPanel();

 root.innerHTML=shell(html);

}

function briefForm(){

 if(plan && plan.status!=='planning'){

  const b=plan.brief;

  return '<section class="panel"><p class="eyebrow">EVENT BRIEF</p><h2>'+esc(b.title)+'</h2><p class="muted">'+esc(b.type+' · '+b.program+' · '+b.date+' '+b.time+' · '+b.audience)+'</p><div class="footer"><button class="primary" data-action="step" data-id="1">View channel plan '+icon('arrow')+'</button></div></section>';

 }

 const b=briefDraft||plan?.brief||{type:'Webinar',program:'Online MBA',title:'Online MBA Information Session',date:dateDefault(),time:'17:00',audience:'Working professionals',goal:120,budget:4000};

 const field=(label,key,type='text',extra='')=>'<label>'+label+'<input name="'+key+'" type="'+type+'" value="'+esc(b[key])+'" required '+extra+'></label>';

 return '<div class="content-grid"><section class="panel"><div class="panelhead"><div class="symbol">'+icon('file')+'</div><div><p class="eyebrow">STEP 01</p><h2>Event brief</h2></div></div><p class="muted">Set the foundation for your campaign recommendations.</p><form id="brief"><div class="fields"><label>Event type<select name="type">'+['Webinar','Open house','Info session','Workshop'].map(t=>'<option '+(b.type===t?'selected':'')+'>'+t+'</option>').join('')+'</select></label>'+field('Program','program')+'<div class="full">'+field('Event title','title')+'</div>'+field('Date','date','date')+field('Time','time','time')+'<div class="full">'+field('Target audience','audience')+'</div>'+field('Registration goal','goal','number','min="1" max="100000"')+field('Paid budget (USD)','budget','number','min="0" max="10000000" step="0.01"')+'</div><div class="footer"><span class="muted">Next: review channel recommendations</span><button class="primary">Generate options '+icon('arrow')+'</button></div></form></section><aside class="insight"><div class="insight-icon">'+icon('spark')+'</div><p class="eyebrow">PLANNING GUIDE</p><h3>From brief to launch</h3><p>Compare channel estimates, choose a plan, and review each generated asset before a simulated launch.</p><div class="guide"><span>01</span> Define your audience</div><div class="guide"><span>02</span> Allocate paid spend</div><div class="guide"><span>03</span> Approve every asset</div><div class="guide"><span>04</span> Confirm launch</div></aside></div>';

}

function optionsPanel(){

 if(plan.status!=='planning'){

  return '<section class="panel"><p class="eyebrow">APPROVED PLAN</p><h2>Selected channels</h2>'+plan.options.filter(o=>o.selected).map(o=>'<div class="option"><strong>'+esc(channels[o.channel].name)+'</strong><p>'+money(o.budget)+' · '+Math.floor(o.budget/o.cpr)+' estimated registrations</p></div>').join('')+'<div class="footer"><button class="primary" data-action="step" data-id="2">View assets '+icon('arrow')+'</button></div></section>';

 }

 let selected=plan.options.filter(o=>o.selected), total=selected.reduce((s,o)=>s+Math.floor(o.budget/o.cpr),0);

 return '<section class="panel"><div class="panelhead"><div class="symbol">'+icon('spark')+'</div><div><p class="eyebrow">STEP 02</p><h2>Channel recommendations</h2></div></div><p class="muted">Choose channels and adjust budgets for '+esc(plan.brief.title)+'. Google and Meta use published education cost per lead as a registration proxy. Other channels use illustrative assumptions. Results may vary.</p><div id="options">'+plan.options.map(o=>'<div class="option"><label class="pick"><input type="checkbox" data-channel="'+o.channel+'" '+(o.selected?'checked':'')+'><strong>'+esc(channels[o.channel].name)+'</strong></label><p>'+esc(o.reason)+'</p><div class="optionmeta"><span>Audience Â· '+esc(o.audience)+'</span><span>'+money(o.cpr)+' / registration</span></div><p class="basis">'+esc(o.basis||'Illustrative planning assumption')+(o.source?' · <a href="'+esc(o.source)+'" target="_blank" rel="noopener noreferrer">View benchmark</a>':'')+'</p><div class="optionvalues"><label>Budget (USD)<input type="number" min="0" step="0.01" data-budget="'+o.channel+'" value="'+o.budget+'"></label><div><small>Estimated registrations</small><strong id="est-'+o.channel+'">'+Math.floor(o.budget/o.cpr)+'</strong></div></div></div>').join('')+'</div><div class="summary" id="totals">Selected estimate <strong>'+total+' / '+plan.brief.goal+' goal</strong></div><div class="footer"><span class="muted">Budget cap '+money(plan.brief.budget)+'</span><button class="primary" data-action="approve-plan">Approve plan '+icon('arrow')+'</button></div></section>';

}

function assetsPanel(){

 let approved=plan.assets.filter(a=>a.approved).length;

 return '<section class="panel"><div class="panelhead"><div class="symbol">'+icon('file')+'</div><div><p class="eyebrow">STEP 03</p><h2>Asset studio</h2></div></div><p class="muted">Review generated copy and consent before approving each asset.</p><div class="summary">Approval progress <strong>'+approved+' of '+plan.assets.length+'</strong></div><div class="asset-list">'+plan.assets.map(assetCard).join('')+'</div><div class="footer"><span class="muted">All assets must pass checks.</span><button class="primary" data-action="review" '+(approved!==plan.assets.length?'disabled':'')+'>Review launch '+icon('arrow')+'</button></div></section>';

}

function assetCard(a){

 const edit=editing.has(a.id), c=a.content;

 let body='';

 if(edit){

  const input=(key,label,val)=>'<label>'+label+'<textarea name="'+key+'" rows="3">'+esc(val)+'</textarea></label>';

  body='<form class="asset-form" data-id="'+a.id+'">'+(a.kind==='form'?'<label class="pick"><input type="checkbox" name="emailConsent" '+(c.emailConsent?'checked':'')+'> Include email consent</label>'+input('consentText','Consent text',c.consentText):input('headline','Headline',c.headline)+input(a.kind==='ad'?'description':'body','Copy',c.description??c.body))+'<button class="primary">Save changes</button> <button type="button" class="secondary" data-action="edit" data-id="'+a.id+'">Cancel</button></form>';

 }else{

 body=a.kind==='form'
  ?'<div class="preview"><small>FORM PREVIEW</small><label>Full name<input disabled placeholder="Full name"></label><label>Email<input disabled placeholder="name@example.edu"></label><label class="pick"><input type="checkbox" disabled> '+esc(c.emailConsent?c.consentText:'Email consent missing')+'</label></div>'
  :'<div class="preview"><small>'+(a.kind==='landing'?'PAGE PREVIEW':'COPY PREVIEW')+'</small><h3>'+esc(c.headline)+'</h3><p>'+esc(c.description??c.body)+'</p>'+(a.kind==='landing'?'<span class="preview-cta">Register for event</span>':'')+'</div>';

 }

 return '<article class="asset"><div class="assethead"><strong>'+esc(a.label)+'</strong><span class="tag '+(a.approved?'ok':'')+'">'+(a.approved?'Approved':'Needs review')+'</span></div>'+body+(a.issues.length?'<div class="issues">'+a.issues.map(esc).join('<br>')+'</div>':'')+(!edit && plan.status==='drafting'?'<div class="actions"><button class="secondary" data-action="edit" data-id="'+a.id+'">Edit</button><button class="secondary" data-action="regen" data-id="'+a.id+'">Regenerate</button><button class="secondary" data-action="asset-approve" data-id="'+a.id+'" '+(a.approved||a.issues.length?'disabled':'')+'>'+icon('check')+' Approve</button></div>':'')+'</article>';

}

function launchPanel(){

 const launched=plan.status==='launched';

 return '<section class="panel"><div class="panelhead"><div class="symbol">'+icon('check')+'</div><div><p class="eyebrow">STEP 04</p><h2>'+(launched?'Launch complete':'Launch review')+'</h2></div></div><p class="muted">'+(launched?'Simulation completed. The following assets went live in the prototype.':'Confirm the approved assets and channels for the simulated launch.')+'</p><div class="summary">'+esc(plan.brief.title)+' <strong>'+money(plan.options.filter(o=>o.selected).reduce((s,o)=>s+o.budget,0))+' planned</strong></div><div class="asset-list">'+plan.assets.map(a=>'<div class="assethead asset"><strong>'+esc(a.label)+'</strong><span class="tag ok">'+(launched?'Live (simulated)':'Approved')+'</span></div>').join('')+'</div>'+(launched?'<div class="footer"><button class="primary" data-action="audit">View audit history</button><button class="secondary" data-action="new">New campaign</button></div>':'<form id="launch"><div class="footer"><label class="pick"><input type="checkbox" name="confirm" required> I confirm this simulated launch</label><button class="primary">Confirm launch '+icon('arrow')+'</button></div></form>')+'</section>';

}

function auditPanel(){return '<section class="panel">'+(plan?.audit.length?plan.audit.map(a=>'<div class="auditrow"><span class="symbol">'+icon('clock')+'</span><div><strong>'+esc(a.action)+'</strong><p>'+esc(a.user)+' Â· '+esc(a.detail||'Campaign activity')+'</p></div><time>'+esc(new Date(a.time).toLocaleString())+'</time></div>').join(''):'<p class="muted">No campaign activity yet.</p>')+'</section>'}

async function update(p){plan=p;await refresh();render()}

function readOptions(){return plan.options.map(o=>({...o,selected:document.querySelector('[data-channel="'+o.channel+'"]').checked,budget:Number(document.querySelector('[data-budget="'+o.channel+'"]').value)}))}

document.addEventListener('change',e=>{
 if(e.target.matches('#login select[name="role"]')){
  const pw=document.querySelector('#login input[name="password"]');
  if(pw && ['connected-demo','advisor-demo'].includes(pw.value))pw.value=e.target.value==='advisor'?'advisor-demo':'connected-demo';
 }
});
document.addEventListener('input',e=>{

 if(e.target.matches('[data-budget],[data-channel]')){

  let opts=readOptions();let sum=0,spend=0;

  opts.forEach(o=>{let n=Math.floor(o.budget/o.cpr);document.querySelector('#est-'+o.channel).textContent=n;if(o.selected){sum+=n;spend+=o.budget}});

  document.querySelector('#totals').innerHTML='Selected estimate <strong>'+sum+' / '+plan.brief.goal+' goal Â· '+money(spend)+'</strong>';

 }

});

document.addEventListener('submit',e=>{

 e.preventDefault();const f=e.target,d=Object.fromEntries(new FormData(f));

 run(async()=>{

  if(f.id==='login'){await api('/login',d);await enter()}

  else if(f.id==='brief'){let p=await api(plan?'/plans/'+plan.id+'/brief':'/plans',{brief:d});trail=trail.filter(t=>t.planId!==null);briefDraft=null;step=1;await update(p);notice('Recommendations generated.')}

  else if(f.matches('.asset-form')){let a=plan.assets.find(x=>x.id===Number(f.dataset.id));let c={...a.content,...d};if(a.kind==='form')c.emailConsent=f.elements.emailConsent.checked;let p=await api('/plans/'+plan.id+'/assets/'+a.id+'/edit',{content:c});editing.delete(a.id);await update(p);notice('Asset saved. Approval reset.')}

  else if(f.id==='launch'){let p=await api('/plans/'+plan.id+'/launch',{confirm:!!d.confirm});step=3;await update(p);notice('Simulated launch complete.')}

 });

});

document.addEventListener('keydown',e=>{
 if(e.key==='Escape'){
  const menu=document.querySelector('#account-menu');
  if(menu && !menu.hidden){menu.hidden=true;const button=document.querySelector('[data-action="account-toggle"]');button?.setAttribute('aria-expanded','false');button?.focus()}
 }
});
document.addEventListener('click',e=>{

 const b=e.target.closest('[data-action]');
 const menu=document.querySelector('#account-menu');
 if(!b || b.dataset.action!=='account-toggle'){
  if(menu){menu.hidden=true;document.querySelector('[data-action="account-toggle"]')?.setAttribute('aria-expanded','false')}
 }
 if(!b)return;
 const action=b.dataset.action,id=Number(b.dataset.id);
 if(action==='account-toggle'){
  if(menu){menu.hidden=!menu.hidden;b.setAttribute('aria-expanded',String(!menu.hidden))}
  return;
 }
 run(async()=>{
  if(action==='retry')await enter();
  else if(action==='logout'){await api('/logout',{});role=null;accountEmail=null;plan=null;plans=[];step=0;view='planner';trail=[];briefDraft=null;render()}
  else if(action==='new'){remember();newPlan()}
  else if(action==='open'){remember();await openPlan(id)}
  else if(action==='planner'){if(view!=='planner'){remember();view='planner';render()}}
  else if(action==='audit'){if(plan){remember();view='audit';render()}}
  else if(action==='back')await goBack();
  else if(action==='step')visitStep(id);

  else if(action==='approve-plan'){let p=await api('/plans/'+plan.id+'/options',{options:readOptions()});p=await api('/plans/'+p.id+'/approve',{});step=2;await update(p);notice('Plan approved. Review your assets.')}

  else if(action==='edit'){editing.has(id)?editing.delete(id):editing.add(id);render()}

  else if(action==='regen'||action==='asset-approve'){let p=await api('/plans/'+plan.id+'/assets/'+id+'/'+(action==='regen'?'regenerate':'approve'),{});await update(p);notice(action==='regen'?'Asset regenerated.':'Asset approved.')}

  else if(action==='review')visitStep(3)

 });

});

run(enter);

