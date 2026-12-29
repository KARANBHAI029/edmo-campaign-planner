const fs=require('fs'),vm=require('vm'),path=require('path');
const html=fs.readFileSync(path.join(__dirname,'..','preview.html'),'utf8');
const source=html.split('<script>')[1].split('</script>')[0];
const storage=new Map(), app={innerHTML:''}, notice={textContent:'',className:''};
const menu={hidden:true}, toggle={setAttribute(k,v){this[k]=v}}, handlers={};
const ctx=vm.createContext({
 console,Intl,Date,setTimeout,clearTimeout,
 localStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v)},
 document:{
  querySelector:s=>({'#app':app,'#notice':notice,'#account-menu':menu,'[data-action="account-toggle"]':toggle}[s]||null),
  addEventListener:(type,fn)=>{handlers[type]=fn}
 }
});
vm.runInContext(source,ctx);
async function click(action,id){
 const button=action==='account-toggle'?Object.assign(toggle,{dataset:{action}}):{dataset:{action,id:String(id)}};
 handlers.click({target:{closest:()=>button}});
 await new Promise(resolve=>setImmediate(resolve));
}
(async()=>{
 await vm.runInContext(`(async()=>{
  await enter();
  if(!root.innerHTML.includes('Workspace access') || !root.innerHTML.includes('Enter workspace'))throw Error('Initial sign-in screen is blank');
  await previewFetch('/api/login',{method:'POST',body:JSON.stringify({role:'marketing'})});
  await enter();
  if(!root.innerHTML.includes('Event brief'))throw Error('Brief did not render');
 })()`,ctx);
 await click('step',3);
 if(!app.innerHTML.includes('Launch review is not ready'))throw Error('Locked step did not explain gate');
 await click('back');
 if(!app.innerHTML.includes('Event brief'))throw Error('Back did not restore brief');
 await vm.runInContext(`(async()=>{
  const brief={type:'Webinar',program:'Online MBA',title:'MBA Session',date:'2027-01-14',time:'17:00',audience:'Professionals',goal:120,budget:4000};
  step=1;await update(await api('/plans',{brief}));
  if(!root.innerHTML.includes('Channel recommendations'))throw Error('Options did not render');
  step=2;await update(await api('/plans/'+plan.id+'/approve',{}));
  if(!root.innerHTML.includes('Asset studio'))throw Error('Assets did not render');
  editing.add(plan.assets[0].id);render();editing.clear();render();
  for(const a of [...plan.assets])await update(await api('/plans/'+plan.id+'/assets/'+a.id+'/approve',{}));
  step=3;render();
  if(!root.innerHTML.includes('Launch review'))throw Error('Review did not render');
  await update(await api('/plans/'+plan.id+'/launch',{confirm:true}));
  if(!root.innerHTML.includes('Launch complete'))throw Error('Launch did not render');
 })()`,ctx);
 for(const [id,label] of [[0,'Event brief'],[1,'Selected channels'],[2,'Asset studio'],[3,'Launch complete']]){
  await click('step',id);
  if(!app.innerHTML.includes(label))throw Error('Step click failed: '+label);
 }
 await click('step',0);
 await click('back');
 if(!app.innerHTML.includes('Launch complete'))throw Error('Back did not restore prior step');
 await click('account-toggle');
 if(menu.hidden)throw Error('Account menu did not open');
 await click('account-toggle');
 if(!menu.hidden)throw Error('Account menu did not close');
 await click('audit');
 if(!app.innerHTML.includes('campaign.launched'))throw Error('Activity log did not render');
 await click('back');
 if(!app.innerHTML.includes('Launch complete'))throw Error('Back from activity log failed');
 console.log('UI workflow, step clicks, Back, account menu and activity log passed');
})().catch(e=>{console.error(e);process.exitCode=1});
