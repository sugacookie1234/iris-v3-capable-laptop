const assert=require('node:assert/strict'),fs=require('node:fs');
const {renderProjects}=require('../web/projects.js');
class Element{constructor(tag){this.tag=tag;this.children=[];this.textContent='';this.value='';}append(...v){this.children.push(...v);}replaceChildren(...v){this.children=v;}setAttribute(){}set innerHTML(v){throw Error('Unsafe HTML');}}
const document={createElement:t=>new Element(t)},all=n=>[n,...n.children.flatMap(all)];
(async()=>{
 const root=new Element('div'),commands=[];let finish;
 const find=t=>{const n=all(root).find(x=>x.textContent===t);assert.ok(n,t);return n;};
 const confirm='/windows confirm '+'a'.repeat(32)+' '+'b'.repeat(64);
 renderProjects(root,{document,initial:{reply:'Preview only',windows_next:[{label:'Review and run this action',command:confirm},{label:'Unsafe',command:'/shell bad'}]},
 onCommand:async c=>{commands.push(c);if(c==='/windows cancel')return {reply:'Cancelled; effects remain'};return new Promise(r=>finish=r);},onCancel:async()=>{},onWindowsStatus:async()=>({reply:'Executing approved steps; not complete'})});
 assert.deepEqual(commands,[]);assert.equal(all(root).some(n=>n.textContent==='Unsafe'),false);
 const waiting=find('Review and run this action').onclick();assert.equal(commands[0],confirm);
 await find('Windows operation progress').onclick();assert.ok(all(root).some(n=>n.textContent==='Executing approved steps; not complete'));
 await find('Cancel current Windows operation').onclick();assert.equal(commands[1],'/windows cancel');
 finish({reply:'Not verified; effects may remain'});await waiting;
 find('Text for disposable document').children[0].value='<script>literal</script>';
 const note=find('Preview Notepad document').onclick();
 assert.deepEqual(JSON.parse(commands[2].slice('/windows note '.length)),{file:'note.txt',text:'<script>literal</script>'});finish({reply:'Review literal data'});await note;
 const app=fs.readFileSync(require.resolve('../web/app.js'),'utf8');
 assert.ok(app.includes('data.windows_productivity'));
 assert.ok(app.includes("text==='/windows cancel'"));
 console.log('Integrated Windows review buttons, escaping, progress, cancellation and natural-command panel routing passed.');
})().catch(e=>{console.error(e);process.exitCode=1;});
