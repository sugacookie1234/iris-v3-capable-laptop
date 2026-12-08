(function(root){
  function renderProjects(container,{document,onCommand,onCancel}){
    container.replaceChildren();
    function text(tag,value){const node=document.createElement(tag);node.textContent=value;container.append(node);return node;}
    text('p','Choose one local project. Inspection is read-only and asks for approval. Nothing is sent to a model.');
    function input(label,placeholder){const node=text('label',label),field=document.createElement('input');field.placeholder=placeholder;node.className='project-field';node.append(field);return field;}
    const folder=input('Project folder','D:\\Projects\\Example');
    const documents=input('Exact documentation paths, separated by |','README.md | docs/VALIDATION.md');
    const checkpoint=input('Saved checkpoint ID','Paste the full ID from a saved checkpoint');
    const result=text('pre','No project selected.');result.className='note-content';result.setAttribute('role','status');
    let pending=false;
    function button(label,command){const button=text('button',label);button.onclick=async()=>{
      if(pending)return;pending=true;button.disabled=true;result.textContent='Waiting for inspection or your approval…';
      try{const value=await onCommand(command());result.textContent=value.reply||'No report returned.';}
      catch(error){result.textContent=error.message||'Project request unavailable. No completion is assumed.';}
      finally{pending=false;button.disabled=false;}
    };return button;}
    button('Select project',()=>'/assist select '+folder.value.trim());
    button('Inspect selected files',()=>'/assist inspect '+documents.value.trim());
    button('Save approved checkpoint',()=>'/assist checkpoint');
    button('List saved checkpoints',()=>'/assist checkpoints');
    button('Recall checkpoint',()=>'/assist recall '+checkpoint.value.trim());
    button('OpenJarvis offline brief',()=>'/assist brief openjarvis');
    button('Deselect project',()=>'/assist clear');
    const cancel=text('button','Cancel inspection');cancel.onclick=async()=>{
      try{await onCancel();result.textContent='Cancellation requested. Wait for the operation’s final result.';}
      catch{result.textContent='Cancellation unavailable; completion is unknown.';}
    };
    text('p','Reports identify selected excerpts and receipts. Saved checkpoints are historical; restart never restores permissions. Patch execution and project tests are not enabled.');
  }
  if(typeof module!=='undefined'&&module.exports)module.exports={renderProjects};else root.renderProjects=renderProjects;
})(typeof globalThis!=='undefined'?globalThis:this);
