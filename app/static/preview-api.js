/* Offline UI preview only. The real application uses the Python API. */
const previewChannels={
 google:{name:'Google Search',cpr:90.02,basis:'2025 US education search lead benchmark',source:'https://www.wordstream.com/blog/2025-google-ads-benchmarks',reason:'Reach students actively searching for programs.'},
 meta:{name:'Meta',cpr:28.22,basis:'2025 US education Facebook lead benchmark',source:'https://www.wordstream.com/blog/facebook-ads-benchmarks-2025',reason:'Build awareness with relevant student communities.'},
 linkedin:{name:'LinkedIn',cpr:45,reason:'Reach working professionals exploring graduate study.'},
 retargeting:{name:'Retargeting',cpr:20,reason:'Reconnect with visitors who already showed interest.'},
 email:{name:'Email',cpr:12,reason:'Nurture opted-in prospects with a direct invitation.'},
 organic:{name:'Organic social',cpr:16,reason:'Invite the university community through owned channels.'}
};
const previewStore='connected-planner-preview-v1';
let previewData={role:null,plans:[],next:1};
try {
 const saved=JSON.parse(localStorage.getItem(previewStore)||'null');
 if(saved && Array.isArray(saved.plans) && Number.isInteger(saved.next)) previewData=saved;
} catch(e) { /* Some browsers block storage for local files. */ }
// Older preview versions may have stored incomplete records. Keep a backup
// before excluding records that cannot be displayed.
const validPlans=previewData.plans.filter(p=>p && Number.isInteger(p.id) &&
 p.brief && Array.isArray(p.options) && Array.isArray(p.assets) && Array.isArray(p.audit) &&
 p.options.every(o=>o && previewChannels[o.channel]) &&
 p.assets.every(a=>a && a.content && typeof a.kind==='string'));
if(validPlans.length!==previewData.plans.length){
 try{localStorage.setItem(previewStore+'-recovery-backup',JSON.stringify(previewData))}catch(e){}
 previewData.plans=validPlans;
}
if(!['marketing','advisor'].includes(previewData.role))previewData.role=null;
for(const p of previewData.plans){
 for(const o of p.options){
  const c=previewChannels[o.channel];
  if(!c)continue;
  if(p.status==='planning')o.cpr=c.cpr;
  o.basis=o.cpr===c.cpr?(c.basis||'Illustrative planning assumption'):'Historical planning assumption';
  o.source=o.cpr===c.cpr?(c.source||null):null;
 }
 for(const a of p.assets)if(!Array.isArray(a.issues))a.issues=previewIssues(a);
}
function previewSave(){
 try { localStorage.setItem(previewStore,JSON.stringify(previewData)); } catch(e) { /* Keep the demo in memory. */ }
}
function previewLog(p,action,detail=''){p.audit.unshift({user:'marketing@example.edu',time:new Date().toISOString(),action,detail})}
function previewIssues(a){
 let c=a.content, out=[];
 if(a.kind==='ad' && a.channel==='google'){
  if((c.headline||'').length>30)out.push('Google headline must be 30 characters or fewer.');
  if((c.description||'').length>90)out.push('Google description must be 90 characters or fewer.');
 }
 if(a.kind==='form' && (!c.emailConsent || !c.consentText?.trim()))out.push('Registration requires email consent.');
 if(/guarantee(d|s)?\s+(\w+\s+){0,2}(admission|acceptance|job|employment|salary|outcomes?|success)|you will be admitted|100\s*%\s*(admission|employment|placement)/i.test(JSON.stringify(c)))out.push('Copy must not promise admission or outcomes.');
 return out;
}
function previewAssets(p,revision=0){
 let b=p.brief, result=p.options.filter(o=>o.selected).map(o=>({kind:'ad',channel:o.channel,label:previewChannels[o.channel].name+' ad',
 content:o.channel==='google'?{headline:('Explore '+b.program).slice(0,30),description:(revision%2?'Save your seat for '+b.title+'.':'Join Connected University for '+b.title+'. Register to attend.').slice(0,90)}:
 {headline:('Discover '+b.program).slice(0,100),description:revision%2?'Save your seat for '+b.title+'.':'Join Connected University for '+b.title+'. Explore '+b.program+'.'}}));
 result.push({kind:'landing',channel:'',label:'Landing page',content:{headline:b.title,body:(revision%2?'Meet the community for ':'Explore ')+b.program+' at Connected University on '+b.date+' at '+b.time+'.'}});
 result.push({kind:'form',channel:'',label:'Registration form',content:{fields:['Full name','Email'],emailConsent:true,consentText:revision%2?'I consent to event-related emails from Connected University.':'I agree to receive email about this event.'}});
 return result;
}
async function previewFetch(url,opts={}){
 let path=url.replace(/^\/api/,''), body=opts.body?JSON.parse(opts.body):{}, method=opts.method||'GET', value;
 const reply=(status,data)=>({ok:status<400,status,json:async()=>JSON.parse(JSON.stringify(data))});
 const fail=msg=>reply(400,{error:msg});
 if(path==='/session')return reply(200,{role:previewData.role});
 if(path==='/login'){
  if(!['marketing','advisor'].includes(body.role))return fail('Choose a demo role.');
  previewData.role=body.role;previewSave();return reply(200,{role:body.role});
 }
 if(path==='/logout'){previewData.role=null;previewSave();return reply(200,{ok:true})}
 if(previewData.role!=='marketing')return reply(403,{error:'Marketing access required.'});
 if(path==='/config')return reply(200,{channels:previewChannels});
 function options(b){return Object.entries(previewChannels).map(([k,c])=>({channel:k,cpr:c.cpr,basis:c.basis||'Illustrative planning assumption',source:c.source||null,budget:Math.round(b.budget*({google:.4,meta:.35,linkedin:.25}[k]||0)*100)/100,selected:k==='google'||k===(/professional|working|executive/i.test(b.audience)?'linkedin':'meta'),audience:b.audience,reason:c.reason+' Promote '+b.program+'.'}))}
 if(path==='/plans'&&method==='GET')return reply(200,previewData.plans.map(p=>({id:p.id,title:p.brief.title,status:p.status})).reverse());
 if(path==='/plans'&&method==='POST'){
  let b=body.brief;if(!b||!['type','program','title','date','time','audience'].every(k=>b[k])||Number(b.goal)<1||Number(b.budget)<0)return fail('Complete the brief.');
  b.goal=Number(b.goal);b.budget=Number(b.budget);
  value={id:previewData.next++,brief:b,options:options(b),status:'planning',assets:[],audit:[]};previewLog(value,'brief.created');previewData.plans.push(value);
 }else{
  let m=path.match(/^\/plans\/(\d+)(?:\/(.*))?$/);if(!m)return fail('Unknown preview action.');
  value=previewData.plans.find(p=>p.id===Number(m[1]));if(!value)return fail('Plan not found.');
  let action=m[2];if(!action)return reply(200,value);
  if(action==='brief'&&value.status==='planning'){let b=body.brief;b.goal=Number(b.goal);b.budget=Number(b.budget);value.brief=b;value.options=options(b);previewLog(value,'brief.edited')}
  else if(action==='options'&&value.status==='planning'){
   if(!Array.isArray(body.options)||body.options.some(o=>!Number.isFinite(o.budget)||o.budget<0)||body.options.filter(o=>o.selected).reduce((s,o)=>s+o.budget,0)>value.brief.budget)return fail('Selected budgets exceed the paid budget.');
   value.options=body.options;previewLog(value,'options.edited');
  }else if(action==='approve'&&value.status==='planning'){
   if(!value.options.some(o=>o.selected))return fail('Select at least one channel.');
   value.assets=previewAssets(value).map((a,i)=>({...a,id:i+1,approved:false,revision:0}));value.status='drafting';previewLog(value,'plan.approved');
  }else if(action==='launch'&&value.status==='drafting'){
   if(!body.confirm||value.assets.some(a=>!a.approved||previewIssues(a).length))return fail('Confirm launch after approving all assets.');
   value.status='launched';previewLog(value,'campaign.launched',value.assets.map(a=>a.label).join(', '));
  }else if(action.startsWith('assets/')&&value.status==='drafting'){
   let [,id,op]=action.split('/'),a=value.assets.find(a=>a.id===Number(id));if(!a)return fail('Asset not found.');
   if(op==='approve'){if(previewIssues(a).length)return fail(previewIssues(a).join(' '));a.approved=true;previewLog(value,'asset.approved',a.label)}
   else if(op==='edit'||op==='regenerate'){
    a.revision++;a.content=op==='edit'?body.content:previewAssets(value,a.revision).find(x=>x.kind===a.kind&&x.channel===a.channel).content;
    a.approved=false;previewLog(value,op==='edit'?'asset.edited':'asset.regenerated',a.label);
   }else return fail('Unknown asset action.');
  }else return fail('Action unavailable.');
 }
 value.assets.forEach(a=>a.issues=previewIssues(a));previewSave();return reply(200,value);
}
