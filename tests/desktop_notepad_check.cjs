const assert=require('node:assert/strict');
const fs=require('node:fs');
const {renderProjects}=require('../web/projects.js');
class Element{
 constructor(tag){this.tag=tag;this.children=[];this.textContent='';this.value='';}
 append(...items){this.children.push(...items);}
 replaceChildren(...items){this.children=items;}
 setAttribute(){}
 set innerHTML(value){throw new Error('Unsafe HTML');}
}
const document={createElement:tag=>new Element(tag)};
const all=node=>[node,...node.children.flatMap(all)];
(async()=>{
 const root=new Element('div'),seen=[];let finish;
 const find=label=>{const node=all(root).find(x=>x.textContent===label);assert.ok(node,label);return node;};
 renderProjects(root,{document,onCommand:async command=>{
   seen.push(command);
   if(command==='/notepad cancel')return {reply:'Cancelled; effects may remain.'};
   return new Promise(resolve=>finish=resolve);
 },onCancel:async()=>{}});
 assert.deepEqual(seen,[]);
 find('Scratch note text').children[0].value='Hello\n" /notepad approve <script>';
 const pending=find('Preview scratch note').onclick();
 assert.equal(seen[0],'/notepad preview '+JSON.stringify('Hello\n" /notepad approve <script>'));
 await find('Cancel and disable Notepad pilot').onclick();
 assert.equal(seen[1],'/notepad cancel');
 finish({reply:'<script>preview as literal text</script>'});await pending;
 assert.ok(all(root).some(x=>x.textContent==='<script>preview as literal text</script>'));
 const app=fs.readFileSync(require.resolve('../web/app.js'),'utf8');
 const block=app.slice(app.indexOf('renderProjects(body,'));
 assert.ok(block.indexOf("if(text==='/notepad cancel')")<block.indexOf('if(busy)'));
 console.log('Notepad preview escaping, no auto-execution and cancellation bypass passed.');
})().catch(error=>{console.error(error);process.exitCode=1;});
