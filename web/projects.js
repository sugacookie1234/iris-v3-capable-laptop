(function(root){
  function renderProjects(container,{document,onCommand,onCancel,onStatus,onWindowsStatus,initial}){
    container.replaceChildren();
    function text(tag,value){const node=document.createElement(tag);node.textContent=value;container.append(node);return node;}
    text('p','Choose one local project. Inspection is read-only and asks for approval. Asking for a model proposal requires separate approval to share the selected files.');
    function input(label,placeholder){const node=text('label',label),field=document.createElement('input');field.placeholder=placeholder;node.className='project-field';node.append(field);return field;}
    const folder=input('Project folder','D:\\Projects\\Example');
    const documents=input('Exact documentation paths, separated by |','README.md | docs/VALIDATION.md');
    const request=input('Describe the problem or desired change','Make both example files use version 2');
    const patch=input('Exact patch JSON','path, base_sha256 and replacement');
    const test=input('Fixed offline check JSON','{"name":"python-syntax"}');
    const execute=input('Exact execution ID and digest','Copy both values from the execution preview');
    const changes=input('Coordinated change manifest JSON','Array of path, base_sha256 and replacement objects');
    const transaction=input('Transaction ID','Full ID from the multi-file preview');
    const transactionApproval=input('Exact transaction or recovery ID and digest','Copy both values from its preview');
    const testConfig=input('Transaction test configuration JSON','{"name":"json-contract","expected":{"a.json":{},"b.json":{}}}');
    const testApproval=input('Exact test run ID and digest','Copy both values from the test preview');
    const run=input('Saved test run ID','For revision-bound result recall');
    const checkpoint=input('Saved checkpoint ID','Paste the full ID from a saved checkpoint');
    const result=text('pre','No project selected.');result.className='note-content';result.setAttribute('role','status');
    const next=text('div','');
    let pending=false;
    function display(value){
      result.textContent=value.reply||'No report returned.';next.replaceChildren();
      for(const action of (Array.isArray(value.windows_next)?value.windows_next:[]).slice(0,3)){
        if(typeof action.label!=='string'||typeof action.command!=='string'||
          !/^\/windows (?:confirm [a-f0-9]{32} [a-f0-9]{64}|open \.|find README\.md)$/.test(action.command))continue;
        const control=document.createElement('button');control.textContent=action.label;
        control.onclick=()=>submit(control,action.command);next.append(control);
      }
      for(const action of (Array.isArray(value.project_next)?value.project_next:[]).slice(0,3)){
        if(typeof action.label!=='string'||typeof action.command!=='string'||
           !/^\/assist (?:apply-transaction [a-f0-9]{32} [a-f0-9]{64}|run-test [a-f0-9]{32} [a-f0-9]{64}|test-preview [a-f0-9]{32} \{[^]*\})$/.test(action.command))continue;
        const control=document.createElement('button');control.textContent=action.label;
        control.onclick=()=>submit(control,action.command);next.append(control);
      }
    }
    async function submit(button,command){
      if(pending)return;pending=true;button.disabled=true;result.textContent='Waiting for your review or the operation result…';next.replaceChildren();
      try{display(await onCommand(command));}
      catch(error){result.textContent=error.message||'Request unavailable. No completion is assumed.';}
      finally{pending=false;button.disabled=false;}
    }
    function button(label,command){const button=text('button',label);button.onclick=async()=>{
      await submit(button,command());
    };return button;}
    button('Select project',()=>'/assist select '+folder.value.trim());
    button('Inspect selected files',()=>'/assist inspect '+documents.value.trim());
    button('Ask for a proposed change',()=>'/assist discuss '+request.value.trim());
    button('Preview patch',()=>'/assist patch '+patch.value.trim());
    button('Prepare disposable execution',()=>'/assist prepare-execution '+test.value.trim());
    button('Approve exact execution',()=>'/assist execute '+execute.value.trim());
    button('Execution status',()=>'/assist execution-status');
    button('Preview coordinated changes',()=>'/assist transaction '+changes.value.trim());
    button('Apply approved transaction',()=>'/assist apply-transaction '+transactionApproval.value.trim());
    button('Preview transaction test',()=>'/assist test-preview '+transaction.value.trim()+' '+testConfig.value.trim());
    button('Run approved transaction test',()=>'/assist run-test '+testApproval.value.trim());
    button('Recall exact test result',()=>'/assist test-status '+transaction.value.trim()+' '+run.value.trim());
    button('Preview recovery',()=>'/assist recovery-preview '+transaction.value.trim());
    button('Approve exact recovery',()=>'/assist recover-transaction '+transactionApproval.value.trim());
    const progress=text('button','Refresh transaction progress');progress.onclick=async()=>{
      try{const value=onStatus?await onStatus(transaction.value.trim()):await onCommand('/assist transaction-status '+transaction.value.trim());result.textContent=value.reply||'No verified progress.';}
      catch{result.textContent='Progress unavailable; no completion is assumed.';}
    };
    button('Save approved checkpoint',()=>'/assist checkpoint');
    button('List saved checkpoints',()=>'/assist checkpoints');
    button('Recall checkpoint',()=>'/assist recall '+checkpoint.value.trim());
    button('OpenJarvis offline brief',()=>'/assist brief openjarvis');
    button('Deselect project',()=>'/assist clear');
    const cancel=text('button','Cancel operation');cancel.onclick=async()=>{
      try{await onCancel();result.textContent='Cancellation requested. Wait for the operation’s final result.';}
      catch{result.textContent='Cancellation unavailable; completion is unknown.';}
    };
    text('h3','Windows productivity');
    text('p','Review every action before it runs. Work happens only in a new disposable workspace; your selected project stays read-only. Live Windows 11 acceptance is pending. No model is needed.');
    const winText=input('Text for disposable document','Type the note or complete replacement');
    const winFile=input('Disposable document filename','note.txt or README.md');winFile.value='note.txt';
    const winFind=input('Exact text to select','One unique phrase in the current document');
    const winReplacement=input('Replacement for selected text','New text for that phrase');
    const winExpression=input('Calculator expression','125 times 48');
    const winFolder=input('Folder inside disposable workspace','. or docs');winFolder.value='.';
    button('Create demo workspace',()=>'/windows demo');
    button('Prepare selected project README copy',()=>'/windows project');
    button('Preview Notepad document',()=>'/windows note '+JSON.stringify({file:winFile.value,text:winText.value}));
    button('Preview selected-text edit',()=>'/windows note '+JSON.stringify({file:winFile.value,find:winFind.value,replacement:winReplacement.value}));
    button('Preview README replacement',()=>'/windows note '+JSON.stringify({file:'README.md',text:winText.value}));
    button('Preview Calculator',()=>'/windows calculate '+winExpression.value);
    button('Preview folder navigation',()=>'/windows open '+winFolder.value);
    button('Find README in workspace',()=>'/windows find README.md');
    const winStatus=text('button','Windows operation progress');winStatus.onclick=async()=>{
      try{const value=onWindowsStatus?await onWindowsStatus():await onCommand('/windows status');display(value);}
      catch{result.textContent='Progress unavailable. No completion is assumed.';}
    };
    const winCancel=text('button','Cancel current Windows operation');winCancel.onclick=async()=>{
      try{display(await onCommand('/windows cancel'));}catch{result.textContent='Cancellation unavailable; effects may remain.';}
    };
    text('h3','Notepad scratch-note pilot');
    text('p','Default off. Hardware acceptance pending; Windows 10 classic Notepad only. Creates a new disposable note after exact approval. No typing into existing windows. Files/windows remain for manual cleanup.');
    const note=input('Scratch note text','Non-sensitive text for a new disposable note');
    const noteDigest=input('Exact scratch-note digest','Copy the digest from the preview');
    button('Enable Notepad pilot',()=>'/notepad enable');
    button('Preview scratch note',()=>'/notepad preview '+JSON.stringify(note.value));
    button('Approve scratch note',()=>'/notepad approve '+noteDigest.value.trim());
    button('Notepad pilot status',()=>'/notepad status');
    const cancelNote=text('button','Cancel and disable Notepad pilot');
    cancelNote.onclick=async()=>{
      try{const value=await onCommand('/notepad cancel');result.textContent=value.reply;}
      catch{result.textContent='Cancellation unavailable. Effects may remain; check manually.';}
    };
    if(initial&&typeof initial.reply==='string')display(initial);
    text('p','Natural project help asks separately before sending the selected file snapshots to your configured model. A model suggestion is not a verified diagnosis. Guided buttons keep exact approvals attached to the proposal; applying a change and running a check remain separate.');
    text('p','Reports identify selected excerpts and receipts. Saved checkpoints are historical; restart never restores permissions. Approved execution creates a disposable copy only. Fixed JSON equality or Python syntax checks run without executing project code. Multi-file transactions stage and publish a disposable project together. Tests need a separate exact approval; only trusted offline fixtures are enabled. Recovery never overwrites concurrent changes. Originals stay read-only; no automatic retry.');
  }
  if(typeof module!=='undefined'&&module.exports)module.exports={renderProjects};else root.renderProjects=renderProjects;
})(typeof globalThis!=='undefined'?globalThis:this);
