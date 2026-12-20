// NativeVoiceInput: IRIS records server-side when the page cannot open the microphone.
const assert=require('node:assert/strict');
const {NativeVoiceInput}=require('../web/voice-input.js');

function fixture(reply) {
  const result={texts:[],errors:[],states:[],silences:0,backends:[],requests:[]};
  result.input=new NativeVoiceInput({
    request:async(path,options)=>{result.requests.push({path,body:JSON.parse(options.body),headers:options.headers});
      if(path!=='/api/listen')return {ok:true,json:async()=>({ok:true})};
      return reply instanceof Function?reply():reply;},
    onState:s=>result.states.push(s),onText:s=>result.texts.push(s),onError:s=>result.errors.push(s),
    onSilence:()=>result.silences++,onBackend:s=>result.backends.push(s)});
  return result;
}
const ok=body=>({ok:true,json:async()=>body});

(async()=>{
  const spoken=fixture(ok({status:'speech',text:' what is on my plate ',speech:{engine:'local'}}));
  await spoken.input.start(30000,'Microphone Array',{autoStop:true,initialSilenceMs:5000});
  assert.deepEqual(spoken.texts,['what is on my plate']);
  assert.deepEqual(spoken.backends,[{engine:'local'}]);
  assert.deepEqual(spoken.requests[0].body,{device:'Microphone Array',auto_stop:true,initial_silence_ms:5000,max_ms:30000});
  assert.equal(spoken.requests[0].headers['X-IRIS-Request'],'1');
  assert.deepEqual(spoken.states,['listening','idle']);
  assert.equal(spoken.input.active,false);

  const quiet=fixture(ok({status:'quiet'}));
  await quiet.input.start(30000,null,{autoStop:true});
  assert.equal(quiet.silences,1);assert.deepEqual(quiet.texts,[]);assert.deepEqual(quiet.errors,[]);

  const manualQuiet=fixture(ok({status:'quiet'}));
  await manualQuiet.input.start(30000,null,{});
  assert.equal(manualQuiet.errors.length,1);

  const failed=fixture({ok:false,json:async()=>({error:'IRIS could not open the microphone: OSError.'})});
  await failed.input.start();
  assert.deepEqual(failed.errors,['IRIS could not open the microphone: OSError.']);

  let release;
  const pending=fixture(()=>new Promise(resolve=>{release=()=>resolve(ok({status:'speech',text:'late'}));}));
  const started=pending.input.start(30000,null,{autoStop:true});
  pending.input.cancel();
  assert.equal(pending.requests[1].path,'/api/listen/cancel');
  release();await started;
  assert.deepEqual(pending.texts,[],'a cancelled request never sends its late transcript');

  const stopping=fixture(()=>new Promise(()=>{}));
  stopping.input.start(30000,null,{});
  stopping.input.stop();
  assert.equal(stopping.requests[1].path,'/api/listen/stop');
  console.log('native voice checks passed');
})().catch(error=>{console.error(error);process.exit(1);});
