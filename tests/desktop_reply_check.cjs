// The window's side of a lost chat reply: collect it, never send the message again, and never wait for good.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const source=fs.readFileSync(path.join(__dirname,'../web/app.js'),'utf8').match(/async function chat\([\s\S]*?\r?\n\}\r?\n/)[0];
const build=api=>new Function('api',source+'return chat;')(api);
const never=()=>new Promise(()=>{});
const run=async(post,look)=>{const sent=[],asked=[];
  const chat=build((url,data)=>{if(data){sent.push(data);return post(data);}asked.push(url);return look(asked.length,url);});
  let value,error;try{value=await Promise.race([chat('Add a task','auto',5),new Promise((_,no)=>setTimeout(()=>no(new Error('HUNG')),3000))]);}catch(e){error=e.message;}
  return {value,error,sent,asked};};
(async()=>{
  let r=await run(async()=>({reply:'Hello.'}),never);
  assert.equal(r.value.reply,'Hello.');assert.match(r.sent[0].turn,/^[a-f0-9]{32}$/);
  // The reply is lost silently, then with a connection error, then cut off half-way.
  for(const post of [never,async()=>{throw new TypeError('Failed to fetch');},async()=>{throw new SyntaxError('Unexpected end');}]){
    r=await run(post,async n=>n<3?{state:'working'}:{state:'done',status:200,reply:{reply:'Task added, sir.'}});
    assert.equal(r.value?.reply,'Task added, sir.',r.error);assert.equal(r.sent.length,1,'The message must be sent once');
    assert(r.asked.every(url=>url.includes(r.sent[0].turn)));}
  r=await run(never,async()=>({state:'done',status:400,reply:{error:'Not allowed.'}}));assert.equal(r.error,'Not allowed.');
  // An answer from IRIS itself, such as a refusal, is shown as it is.
  r=await run(async()=>{throw new Error('IRIS is busy.');},never);assert.equal(r.error,'IRIS is busy.');
  r=await run(never,async()=>({state:'unknown'}));
  assert.match(r.error,/did not reach IRIS/);assert(r.asked.at(-1).endsWith('&give_up=1'),'IRIS must refuse it if it arrives late');assert.equal(r.sent.length,1);
  r=await run(never,async()=>{throw new Error('down');});assert.match(r.error,/stopped responding/);
  // A long job that IRIS is still working on is never given up on.
  r=await run(never,async n=>n<60?{state:'working'}:{state:'done',status:200,reply:{reply:'Done.'}});assert.equal(r.value.reply,'Done.');
  console.log('Lost chat replies: collected once, never repeated, never endless.');
})().catch(error=>{console.error(error);process.exit(1);});
