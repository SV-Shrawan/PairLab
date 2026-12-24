'use strict';
const ui = Object.fromEntries([...document.querySelectorAll('[id]')].map(node=>[node.id,node]));
function el(tag,text){
  const node=document.createElement(tag);
  node.textContent=text;
  return node;
}
function show(page){
  for(const id of ['auth','lobby','workspace']) ui[id].hidden=page!==id;
  ui.error.hidden=true;
}
function fail(message){
  ui.error.textContent=message;
  ui.error.hidden=false;
}
function numbers(){
  ui.nums.textContent=ui.code.value.split('\n').map((_,i)=>i+1).join('\n');
  ui.nums.scrollTop=ui.code.scrollTop;
}
ui.code.onscroll=numbers;
function setText(text){
  const pos=ui.code.selectionStart;
  ui.code.value=text;
  ui.code.setSelectionRange(pos,pos);
  numbers();
}
function historyView(jobs){
  ui.jobs.replaceChildren();
  if(!jobs.length)ui.jobs.append(el('p','Review the sample function to check for a mutable default argument.'));
  for(const {rev,state,result} of jobs){
    const article=el('article','');
    const flagged=result.startsWith('Line ')||state==='error';
    const label=el('b','v'+rev+'  ·  '+(state==='done'?(flagged?'Check this':'Checks passed'):state));
    if(flagged)label.className='warn';
    article.append(label,el('pre',result));
    ui.jobs.append(article);
  }
}
function compareView({versions,rows}){
  ui.feedback.replaceChildren();
  ui.changes.replaceChildren();
  if(!versions.length){
    ui.hint.textContent='Finish reviews on two different versions first.';
    return;
  }
  versions.forEach(({rev,result},index)=>{
    const panel=el('div','');
    panel.append(el('b',(index?'After':'Before')+' · v'+rev),el('pre',result));
    ui.feedback.append(panel);
  });
  if(!rows){
    ui.hint.textContent='Code comparison is limited to 1,500 lines per version.';
    return;
  }
  const fragment=document.createDocumentFragment();
  let added=0,removed=0;
  for(const [op,left,a,right,b] of rows){
    const line=el('div','');
    line.className='pair';
    for(const [number,source,side] of [[left,a,'minus'],[right,b,'plus']]){
      const cell=el('code','');
      let sign=' ';
      if(op!=='equal' && number!==null){
        cell.className=side;
        if(side==='plus'){added++;sign='+'}else{removed++;sign='−'}
      }
      cell.append(el('span',number===null?'':number+' '+sign),document.createTextNode(source));
      line.append(cell);
    }
    fragment.append(line);
  }
  ui.hint.textContent=added||removed?added+' added · '+removed+' removed':'No code changes between these versions.';
  ui.changes.append(fragment);
}
function demo(samples){
  show('workspace');
  ui.identity.textContent='Interactive demo';
  ui.eyebrow.textContent='PYTHON  /  GUIDED EXAMPLES';
  ui.roomTitle.textContent='Fix a Python bug';
  ui.rooms.hidden=ui.invite.hidden=true;
  ui.presets.hidden=ui.reset.hidden=false;
  ui.code.readOnly=true;
  ui.code.disabled=false;
  ui.run.disabled=false;
  ui.scope.textContent='These examples use saved PairLab reviews. Run the project from GitHub for free editing, live rooms and optional local AI.';
  let selected=0;
  function choose(index){
    selected=index;
    const sample=samples[index];
    [...ui.presets.children].forEach((b,i)=>b.setAttribute('aria-pressed',i===index));
    ui.file.textContent=sample.file;
    ui.status.textContent='Original · v1';
    ui.presence.textContent='Read-only example';
    ui.run.textContent='Apply fix';
    ui.run.disabled=false;
    setText(sample.before);
    historyView([sample.jobs[1]]);
    compareView({versions:[]});
    ui.hint.textContent='Apply the fix to see both versions side by side.';
    ui.compare.disabled=true;
    ui.run.onclick=()=>{
      setText(sample.after);
      ui.status.textContent='Fixed · v2';
      ui.run.disabled=true;
      ui.run.textContent='Fix applied';
      ui.compare.disabled=false;
      historyView(sample.jobs);
      compareView(sample.diff);
    };
  }
  samples.forEach(({name},i)=>{
    const button=el('button',name);
    button.onclick=()=>choose(i);
    ui.presets.append(button);
  });
  ui.compare.onclick=()=>ui.changes.scrollIntoView({block:'center'});
  ui.reset.onclick=()=>choose(selected);
  choose(0);
}

let ws,room,rev=0,dirty=false,pending=null,blocked=false,timer,reviewing=false;
async function api(action,data){
  const response=await fetch('/api/'+action,data?{
    method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)
  }:{});
  if(!response.ok)throw Error((await response.text()).slice(0,150));
  return response.json();
}
function secret(title,info,value){
  ui.secretTitle.textContent=title;
  ui.secretInfo.textContent=info;
  ui.secretValue.value=value;
  ui.copy.textContent='Copy';
  ui.secret.showModal();
}
ui.secret.onclose=()=>ui.secretValue.value='';
ui.copy.onclick=async()=>{
  ui.secretValue.select();
  try{await navigator.clipboard.writeText(ui.secretValue.value);ui.copy.textContent='Copied'}
  catch{ui.copy.textContent='Select and copy manually'}
};
function lobby(data){
  ui.exit.hidden=!data.name;
  ui.identity.textContent=data.name||'';
  show(data.name?'lobby':'auth');
  ui.roomList.replaceChildren();
  for(const item of data.rooms||[]){
    const button=el('button',item.name);
    button.onclick=()=>openRoom(item);
    ui.roomList.append(button);
    if(item.id===data.room)openRoom(item);
  }
  if(data.key)secret('Save your sign-in key','Keep this private. You need it after signing out or when your session expires. There is no key recovery.',data.key);
}
for(const action of ['register','login','create','join']){
  ui[action].onsubmit=async event=>{
    event.preventDefault();
    const form=event.target;
    const submit=form.querySelector('button');
    submit.disabled=true;
    try{
      const data=await api(action,Object.fromEntries(new FormData(form)));
      form.reset();
      lobby(data);
    }catch(e){fail(e.message)}
    finally{submit.disabled=false}
  };
}
ui.invite.onclick=async()=>{
  try{
    const result=await api('invite',{room:room.id});
    secret('Invite a collaborator','Send this one-time code privately. A new code replaces any unused invite.',result.invite);
  }catch(e){fail(e.message)}
};
async function leave(logout){
  if((dirty||pending||blocked)&&!confirm('Leave and discard your unsaved edits?'))return;
  clearTimeout(timer);
  room=null;
  ws?.close();
  ws=null;
  dirty=blocked=false;
  pending=null;
  setText('');
  ui.remote.textContent='';
  historyView([]);
  compareView({versions:[]});
  show('auth');
  try{lobby(logout?await api('logout',{}):await api('me'))}catch(e){fail(e.message)}
}
ui.rooms.onclick=()=>leave(false);
ui.exit.onclick=()=>leave(true);
window.addEventListener('beforeunload',event=>{
  if(dirty||pending||blocked){event.preventDefault();event.returnValue=''}
});
function refresh(){
  const online=ws?.readyState===1 && rev>0;
  ui.status.textContent=!online?'Reconnecting…':blocked?'Conflict':pending?'Saving…':dirty?'Unsaved':'Synced · v'+rev;
  ui.run.disabled=!online||dirty||!!pending||blocked||reviewing;
  ui.cloud.disabled=ui.run.disabled;
  ui.compare.disabled=!online;
}
function send(action,cloud=false){
  if(ws?.readyState!==1||pending||blocked||!rev)return;
  pending={action,cloud,rev,src:ui.code.value};
  ws.send(JSON.stringify(pending));
  refresh();
}
function schedule(){
  clearTimeout(timer);
  if(dirty&&!blocked)timer=setTimeout(()=>send('save'),400);
  refresh();
}
ui.code.oninput=()=>{dirty=true;numbers();schedule()};
ui.run.onclick=()=>send('review');
ui.cloud.onclick=()=>{
  if(confirm('Send this entire file to OpenRouter and its free providers? Remove private data first. Feedback is shared with room members.'))send('review',true);
};
ui.compare.onclick=()=>ws.send(JSON.stringify({action:'compare'}));
function resolve(keep){
  if(!keep)setText(ui.remote.textContent);
  rev=Number(ui.remote.dataset.rev);
  dirty=keep;
  ui.conflict.hidden=true;
  blocked=false;
  ui.code.disabled=false;
  if(keep){
    blocked=true;
    ui.status.textContent='Edit to resolve';
    ui.code.oninput=()=>{blocked=false;dirty=true;numbers();schedule()};
  }else refresh();
}
ui.keep.onclick=()=>resolve(true);
ui.discard.onclick=()=>resolve(false);
function receive(data){
  if(data.comparison)return compareView(data.comparison);
  if(data.error){pending=null;fail(data.error);refresh();return}
  ui.error.hidden=true;
  if(data.conflict){
    pending=null;
    blocked=true;
    ui.conflict.hidden=false;
    ui.remote.textContent=data.src;
    ui.remote.dataset.rev=data.rev;
    ui.code.disabled=true;
  }else if(data.ack){
    if(pending && pending.src===ui.code.value){
      rev=data.rev;
      dirty=false;
      if(ui.code.value!==data.src)setText(data.src);
      if(data.merged)ui.presence.textContent='Independent edits merged';
    }else if(!data.merged)rev=data.rev;
    else{
      pending=null;
      return receive({...data,ack:false,conflict:true});
    }
    pending=null;
    schedule();
  }else{
    if(!dirty&&!pending&&!blocked&&data.rev>=rev){
      rev=data.rev;
      if(ui.code.value!==data.src)setText(data.src);
      ui.code.disabled=false;
    }
    if(blocked&&!ui.conflict.hidden&&data.rev>=Number(ui.remote.dataset.rev)){
      ui.remote.textContent=data.src;
      ui.remote.dataset.rev=data.rev;
    }
    ui.presence.textContent=data.peers.join(' · ');
    ui.cloud.hidden=!data.cloud;
    ui.mode.textContent=data.model?'AI · '+data.model:'Python checks';
    reviewing=data.jobs.some(j=>['queued','running'].includes(j.state));
    historyView(data.jobs);
  }
  refresh();
}
function connect(){
  const socket=new WebSocket((location.protocol==='https:'?'wss://':'ws://')+location.host+'/ws/'+room.id);
  ws=socket;
  socket.onmessage=e=>{if(socket===ws)receive(JSON.parse(e.data))};
  socket.onopen=()=>{if(socket===ws)schedule()};
  socket.onclose=()=>{
    if(socket!==ws)return;
    pending=null;
    refresh();
    setTimeout(async()=>{
      if(socket!==ws)return;
      try{
        const me=await api('me');
        if(socket!==ws)return;
        if(!me.name){fail('Session ended. Copy your draft before signing in again.');return}
      }catch{}
      connect();
    },2000);
  };
}
function openRoom(item){
  room=item;
  rev=0;
  ui.code.disabled=true;
  ui.roomTitle.textContent=item.name;
  ui.invite.hidden=!item.admin;
  ui.conflict.hidden=true;
  ui.scope.textContent='Autosaves after a pause. Only room members can access this file. Reviews inspect Python without running it.';
  show('workspace');
  connect();
  refresh();
}
if(window.samples)demo(window.samples);
else api('me').then(lobby).catch(e=>fail(e.message));
