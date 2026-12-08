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
 await find(root,'Cancel inspection').onclick();assert.equal(cancelled,true);
 finish({reply:'<script>untrusted document claim</script>'});await pending;
 assert.ok(all(root).some(x=>x.textContent==='<script>untrusted document claim</script>'));
 assert.equal(button.disabled,false);
 assert.equal(commands[0],'/assist select D:\\Synthetic');
 console.log('Project selection, duplicate suppression, cancellation and safe report rendering passed.');
})().catch(error=>{console.error(error);process.exitCode=1;});
