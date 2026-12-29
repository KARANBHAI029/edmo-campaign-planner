const fs=require('fs'),vm=require('vm'),path=require('path');
const html=fs.readFileSync(path.join(__dirname,'..','preview.html'),'utf8');
const source=html.split('<script>')[1].split('</script>')[0];
const storage=new Map(), app={innerHTML:''}, notice={textContent:'',className:''};
const ctx=vm.createContext({
 console,Intl,Date,setTimeout,clearTimeout,
 localStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v)},
 document:{querySelector:s=>s==='#app'?app:notice,addEventListener:()=>{}}
});
vm.runInContext(source,ctx);
(async()=>{
 await vm.runInContext(`(async()=>{
  await previewFetch('/api/login',{method:'POST',body:JSON.stringify({role:'marketing'})});
  await enter();
  if(!root.innerHTML.includes('Event brief'))throw Error('Brief did not render');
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
  view='audit';render();
  if(!root.innerHTML.includes('campaign.launched'))throw Error('Audit did not render');
 })()`,ctx);
 console.log('UI rendering smoke test passed across all workflow stages');
})().catch(e=>{console.error(e);process.exitCode=1});
