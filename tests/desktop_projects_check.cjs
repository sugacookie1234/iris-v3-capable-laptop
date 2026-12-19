const assert=require('node:assert/strict');
const {renderProjects}=require('../web/projects.js');
class Element{
 constructor(tag){this.tag=tag;this.children=[];this.textContent='';this.value='';}
 append(...items){this.children.push(...items);}
 replaceChildren(...items){this.children=items;}
 setAttribute(){}
 set innerHTML(value){throw new Error('Unsafe HTML');}
}
const document={createElement:tag=>new Element(tag)};
function all(node){return [node,...node.children.flatMap(all)];}
function find(node,text){const item=all(node).find(x=>x.textContent===text);assert.ok(item,text);return item;}
(async()=>{
 const root=new Element('div'),commands=[];let finish,cancelled=false;
 renderProjects(root,{document,onCommand:async command=>{commands.push(command);return await new Promise(resolve=>finish=resolve);},onCancel:async()=>{cancelled=true;}});
 find(root,'Project folder').children[0].value='D:\\Synthetic';
 const button=find(root,'Select project');const pending=button.onclick();await button.onclick();assert.equal(commands.length,1);assert.equal(button.disabled,true);
 await find(root,'Cancel operation').onclick();assert.equal(cancelled,true);
 finish({reply:'<script>untrusted document claim</script>'});await pending;
 assert.ok(all(root).some(x=>x.textContent==='<script>untrusted document claim</script>'));
 assert.equal(button.disabled,false);
 assert.equal(commands[0],'/assist select D:\\Synthetic');
 const second=new Element('div'),seen=[];
 renderProjects(second,{document,onCommand:async command=>{seen.push(command);return {reply:'PROPOSED: not executed'};},onCancel:async()=>{}});
 find(second,'Fixed offline check JSON').children[0].value='{"name":"python-syntax"}';
 await find(second,'Prepare disposable execution').onclick();
 assert.equal(seen[0],'/assist prepare-execution {"name":"python-syntax"}');
 find(second,'Exact execution ID and digest').children[0].value='exact-id exact-digest';
 await find(second,'Approve exact execution').onclick();
 assert.equal(seen[1],'/assist execute exact-id exact-digest');
 const third=new Element('div'),txCommands=[];let txFinish;
 renderProjects(third,{document,onCommand:command=>{txCommands.push(command);return new Promise(resolve=>txFinish=resolve);},onCancel:async()=>{},onStatus:async id=>({reply:'STAGING '+id})});
 find(third,'Coordinated change manifest JSON').children[0].value='[{"path":"a.json"},{"path":"b.json"}]';
 find(third,'Transaction ID').children[0].value='transaction-id';
 const txPending=find(third,'Preview coordinated changes').onclick();
 await find(third,'Refresh transaction progress').onclick();
 assert.ok(all(third).some(x=>x.textContent==='STAGING transaction-id'));
 assert.equal(txCommands[0],'/assist transaction [{"path":"a.json"},{"path":"b.json"}]');
 txFinish({reply:'APPLIED; tests not run'});await txPending;
 assert.ok(all(third).some(x=>x.textContent==='APPLIED; tests not run'));
 const guided=new Element('div'),guidedCommands=[];
 const apply='/assist apply-transaction '+'a'.repeat(32)+' '+'b'.repeat(64);
 renderProjects(guided,{document,initial:{reply:'MODEL SUGGESTION: not verified',project_next:[{label:'Review exact change',command:apply},{label:'Unsafe action',command:'/ufo enable'}]},
   onCommand:async command=>{guidedCommands.push(command);return {reply:'APPLIED; tests not run',project_next:[]};},onCancel:async()=>{}});
 assert.equal(guidedCommands.length,0);
 assert.equal(all(guided).some(x=>x.textContent==='Unsafe action'),false);
 await find(guided,'Review exact change').onclick();
 assert.deepEqual(guidedCommands,[apply]);
 find(guided,'Describe the problem or desired change').children[0].value='Synchronize both versions';
 await find(guided,'Ask for a proposed change').onclick();
 assert.equal(guidedCommands[1],'/assist discuss Synchronize both versions');
 console.log('Project selection, duplicate suppression, cancellation and safe report rendering passed.');
})().catch(error=>{console.error(error);process.exitCode=1;});
