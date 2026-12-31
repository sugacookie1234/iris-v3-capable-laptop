const assert=require('node:assert/strict');
const {loadDesktopScript,loadWithRetry,initializeDesktop}=require('../web/desktop-loader.js');

async function main(){
  let script,ready=false,timeout,probe;
  const timers={setTimeout(fn){timeout=fn;return 1;},setInterval(fn){probe=fn;return 2;},clearTimeout(){},clearInterval(){}};
  const doc={createElement:()=>({}),head:{append(item){script=item;}}};
  const pending=loadDesktopScript(doc,'/fixture.js',()=>ready,timers);
  assert.equal(script.async,false);
  ready=true;probe();await pending; // Execution signal without resource callback.
  ready=false;
  const missing=loadDesktopScript(doc,'/missing.js',()=>ready,timers);
  script.onload();await assert.rejects(missing,/did not initialize/);
  const failed=loadDesktopScript(doc,'/failed.js',()=>ready,timers);
  script.onerror();await assert.rejects(failed,/could not load/);
  const hung=loadDesktopScript(doc,'/hung.js',()=>ready,timers);
  timeout();await assert.rejects(hung,/timed out/);

  const settle=()=>new Promise(resolve=>setImmediate(resolve));const asked=[];
  const lossy={createElement:()=>({}),head:{append(item){script=item;asked.push(item.src);}}};
  ready=false;const lost=loadWithRetry(lossy,'/voice-input.js',()=>ready,timers);
  timeout();await settle();ready=true;script.onload();await lost;
  assert.deepEqual(asked,['/voice-input.js','/voice-input.js?retry=1'],'A lost file is requested again');
  ready=false;asked.length=0;const gone=assert.rejects(loadWithRetry(lossy,'/gone.js',()=>ready,timers),/timed out/);
  for(let i=0;i<3;i++){timeout();await settle();}
  await gone;assert.equal(asked.length,3,'It gives up after three attempts');

  const elements={desktopStartupText:{},desktopReload:{hidden:true},desktopStartup:{hidden:false}};
  const controls=[{inert:true},{inert:true}],calls=[];let pagehide,reload=0,release;
  const scope={irisPairing:new Promise(resolve=>release=resolve),addEventListener(n,fn){pagehide=fn;},location:{reload(){reload++;}}};
  const ui={getElementById:id=>elements[id],querySelectorAll:()=>controls,documentElement:{dataset:{}},createElement:()=>({}),head:{append(){}}};
  const start=initializeDesktop(ui,scope,[['first',()=>true],['app',()=>true]],async(d,src)=>calls.push(src));
  await Promise.resolve();assert.deepEqual(calls,[]);
  release('ready');await start;
  assert.deepEqual(calls,['first','app']);assert.equal(ui.documentElement.dataset.desktopState,'ready');
  assert.ok(controls.every(x=>!x.inert));

  controls.forEach(x=>x.inert=true);calls.length=0;
  await initializeDesktop(ui,scope,[['missing',()=>false],['app',()=>true]],async(d,src)=>{calls.push(src);throw Error('fixture');});
  assert.deepEqual(calls,['missing']);assert.ok(controls.every(x=>x.inert));
  assert.equal(ui.documentElement.dataset.desktopState,'asset-error');assert.equal(elements.desktopReload.hidden,false);
  elements.desktopReload.onclick();assert.equal(reload,1);

  calls.length=0;
  scope.irisPairing=new Promise(resolve=>release=resolve);
  const stopped=initializeDesktop(ui,scope,[['app',()=>true]],async(d,src)=>calls.push(src));
  pagehide();release('ready');await stopped;assert.deepEqual(calls,[]);
  console.log('Desktop startup verifies execution, gates pairing and controls, reports failed assets, and stops after page exit.');
}
main().catch(error=>{console.error(error);process.exitCode=1;});
