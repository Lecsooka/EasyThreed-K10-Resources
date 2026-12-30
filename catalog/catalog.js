'use strict';
const el=id=>document.getElementById(id);
const rows=inventory.map(([id,folder,hash,status,group,topics,uncertain,dx,dy,file,image,title,digest,save,grams,minutes])=>{
 const name=title||'';
 return {id,folder,hash,status,group,topics:topics.split(' / '),uncertain,dx,dy,name,image,file,digest,save,grams,minutes,
 text:[id,folder,hash,name,file,topics,digest].join(' ').toLowerCase()};
});
for(const key of ['status','topic','group']){
 const values=new Set(rows.flatMap(r=>key==='topic'?r.topics:r[key]));
 for(const v of [...values].filter(Boolean).sort())el(key).add(new Option(v,v));
}
const full=rows.some(r=>r.digest);
const initial=full&&rows.some(r=>r.status==='Screened')?'Screened':'';
el('status').value=initial;
if(full)el('heading').textContent='Toy123D model gallery';
if(!rows.some(r=>r.save))el('available').parentElement.hidden=true;
if(full)el('note').textContent='Select a picture to rotate it. Searching opens all statuses. A and B save the modified copy only. Check every file before printing.';
else if(rows.some(r=>r.file))el('note').textContent='Local edition. Only matching source hashes have been included. Images show selected extrusion paths. Keep private copies out of the public repository.';
let page=0;
function add(parent,tag,text){const node=document.createElement(tag);node.textContent=text;parent.append(node);return node}
function render(){
 const q=el('query').value.trim().toLowerCase();
 const seen=new Set();
 const found=rows.filter(r=>r.text.includes(q)&&['status','group'].every(k=>!el(k).value||el(k).value===r[k])&&(!el('topic').value||r.topics.includes(el('topic').value))&&(!el('uncertain').checked||r.uncertain)&&(!el('light').checked||(r.grams!=null&&r.grams<=5))&&(!el('available').checked||r.save)&&(!el('unique').checked||(!seen.has(r.hash)&&seen.add(r.hash))));
 const sort=el('sort').value;
 if(sort==='name')found.sort((a,b)=>a.name.localeCompare(b.name,'en'));
 if(sort==='grams'||sort==='minutes')found.sort((a,b)=>(a[sort]??Infinity)-(b[sort]??Infinity));
 const start=page*24;
 el('total').textContent=found.length+' entries · Page '+(page+1)+' of '+Math.max(1,Math.ceil(found.length/24));
 el('prev').disabled=!page;el('next').disabled=start+24>=found.length;
 const items=el('items');items.replaceChildren();
 for(const r of found.slice(start,start+24)){
  const a=add(items,'article','');
  add(a,'small',r.folder+' / #'+r.id+(r.group?' · Y150 group '+r.group:''));
  if(r.image){const im=add(a,'img','');im.src=r.image;im.loading='lazy';im.alt=r.name||r.file;if(r.digest){im.className='open';im.onclick=()=>openView(r)}}
  add(a,'h2',r.name||r.file||r.topics[0]);
  if(r.file)add(a,'small',r.file);
  add(a,'b',r.status).className=r.status==='Screened'?'':'warn';
  add(a,'p',r.topics.join(' · '));
  if(r.uncertain)add(a,'div','Object identification uncertain');
  if(r.group==='B')add(a,'div','Experimental offset in mm · X '+r.dx+' / Y '+r.dy);
  if(r.grams||r.minutes)add(a,'small',[r.grams&&r.grams+' g',r.minutes&&r.minutes+' min'].filter(Boolean).join(' · ')+' estimated');
  if(r.digest){
    add(a,'button','View in 3D').onclick=()=>openView(r);
    if(r.save){
      const b=add(a,'button',r.group?'Save '+r.group+' G-code':'Save G-code');
      b.className='primary';
      const note=add(a,'div',r.group?'Modified copy only. No confirmed print.':'Screened original. Check end homing.');
      note.className='notice';
      b.onclick=()=>saveGcode({digest:r.digest,saveAs:(r.group||'k').toLowerCase()+String(r.id).padStart(4,'0')+'.gcode'},b,note);
    }else add(a,'div','View only · no print download');
  }
  const d=add(a,'details','');add(d,'summary','Original SHA-256');add(d,'code',r.hash);
 }
}
for(const id of ['query','status','group','topic','uncertain','available','unique','light','sort'])el(id).oninput=()=>{
 if(id==='query'||id==='group'||id==='available'||id==='uncertain')el('status').value='';
 page=0;render()
};
el('reset').onclick=()=>{for(const id of ['query','status','topic','group'])el(id).value='';el('status').value=initial;el('sort').value='id';el('uncertain').checked=el('unique').checked=el('available').checked=el('light').checked=false;page=0;render()};
el('prev').onclick=()=>{page--;render()};el('next').onclick=()=>{page++;render()};render();

function openView(r){viewModel({title:r.name||r.file,name:r.file,digest:r.digest,pose:({21:'side',32:'side',80:'top'})[r.id]})}
