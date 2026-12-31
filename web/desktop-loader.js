'use strict';

// A received resource is not proof that its code initialized in WebView2.
function loadDesktopScript(doc, source, ready, timers=globalThis, limit=10000) {
  if(ready())return Promise.resolve();
  return new Promise((resolve,reject)=>{
    const script=doc.createElement('script');let finished=false,timer,probe;
    const finish=error=>{
      if(finished)return;finished=true;
      timers.clearTimeout(timer);timers.clearInterval(probe);
      script.onload=null;script.onerror=null;
      if(error)reject(error);else resolve();
    };
    const check=()=>{if(ready())finish();};
    script.src=source;script.async=false;
    script.onload=()=>ready()?finish():finish(Error('Dependency did not initialize: '+source));
    script.onerror=()=>finish(Error('Dependency could not load: '+source));
    timer=timers.setTimeout(()=>finish(Error('Dependency timed out: '+source)),limit);
    probe=timers.setInterval(check,50);
    doc.head.append(script);
  });
}

// A localhost reply is occasionally lost, which left the whole window unusable. Loading the same
// script again is safe: ready() is checked first, and a late duplicate cannot redeclare its names.
async function loadWithRetry(doc,source,ready,timers=globalThis) {
  for(const [suffix,limit] of [['',4000],['?retry=1',4000]]){
    try{return await loadDesktopScript(doc,source+suffix,ready,timers,limit);}
    catch(error){if(ready())return;console.warn('IRIS is loading again:',error.message);}
  }
  return loadDesktopScript(doc,source+'?retry=2',ready,timers);
}

async function initializeDesktop(doc,scope,dependencies,load=loadWithRetry) {
  const status=doc.getElementById('desktopStartupText'),retry=doc.getElementById('desktopReload');
  let stopped=false;
  scope.addEventListener('pagehide',()=>{stopped=true;});
  retry.onclick=()=>scope.location.reload();
  try{
    const paired=await (scope.irisPairing||Promise.resolve('ready'));
    if(stopped||paired!=='ready')return;
    for(const [source,ready] of dependencies){
      await load(doc,source,ready);
      if(stopped)return;
    }
    for(const element of doc.querySelectorAll('main,footer'))element.inert=false;
    doc.getElementById('desktopStartup').hidden=true;
    doc.documentElement.dataset.desktopState='ready';
    // Optional typography must never block the local application.
    const font=doc.createElement('link');font.rel='stylesheet';
    font.href='https://fonts.googleapis.com/css2?family=Orbitron:wght@400;500;700&family=Rajdhani:wght@400;500;600&display=swap';
    doc.head.append(font);
  }catch(error){
    if(stopped)return;
    doc.documentElement.dataset.desktopState='asset-error';
    status.textContent='The local interface did not finish loading. Reload to retry. No action was retried.';
    retry.hidden=false;
    console.warn('IRIS startup unavailable:',error.message);
  }
}

if(typeof module!=='undefined')module.exports={loadDesktopScript,loadWithRetry,initializeDesktop};
if(typeof window!=='undefined'&&document.getElementById('desktopStartup')){
  initializeDesktop(document,window,[
    ['/clap.js',()=>typeof DoubleClapDetector==='function'],
    ['/voice-input.js',()=>typeof RecordedVoiceInput==='function'],
    ['/standby.js',()=>typeof parseVoiceCommand==='function'],
    ['/native-standby.js',()=>typeof NativeStandbyMonitor==='function'],
    ['/dashboard.js',()=>typeof DashboardWidgets==='function'],
    ['/organizer.js',()=>typeof OrganizationFeed==='function'],
    ['/jobs.js',()=>typeof JobsFeed==='function'],
    ['/experiences.js',()=>typeof renderExperiences==='function'],
    ['/business.js',()=>typeof renderBusiness==='function'],
    ['/visuals.js',()=>typeof renderVisual==='function'],
    ['/projects.js',()=>typeof renderProjects==='function'],
    ['/app.js',()=>window.irisDesktopReady===true],
  ]);
}
