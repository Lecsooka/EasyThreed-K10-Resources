let token=0,scene=null,frame=0
const modal=el('viewer'),cv=el('model'),ctx=cv.getContext('2d'),W=cv.width,H=cv.height
const depth=new Float32Array(W*H),pixels=ctx.createImageData(W,H)
function draw(){
 if(!scene)return
 let {az,tilt,zoom,points,scale}=scene
 let ca=Math.cos(az),sa=Math.sin(az),ct=Math.cos(tilt),st=Math.sin(tilt),s=scale*zoom
 const radius=Math.min(10,Math.max(1,Math.ceil(s*.95))),R=radius*radius
 depth.fill(-1e6)
 const zlimit=scene.range*(el('cut').value/100-.5)+.01
 for(let i=0;i<points.length;i+=3){
  let x=points[i],y=points[i+1],z=points[i+2]
  if(z>zlimit)continue
  let v=y*ca-x*sa,xx=Math.round(W/2+(x*ca+y*sa)*s),yy=Math.round(H/2-(z*ct+v*st)*s)
  if(xx<radius||xx>=W-radius||yy<radius||yy>=H-radius)continue
  let d=(z*st-v*ct)*s,k=xx+W*yy
  if(depth[k]>d+radius+2)continue
  for(let dy=-radius;dy<=radius;dy++){
   let edge=Math.floor(Math.sqrt(R-dy*dy)),q=k+dy*W
   for(let j=q-edge;j<=q+edge;j++)if(depth[j]<d)depth[j]=d
  }
 }
 const rgb=pixels.data
 for(let i=0;i<depth.length;i++){
  const n=i*4,t=depth[i];rgb[n+3]=255
  if(t<-1e5){rgb[n]=240;rgb[n+1]=246;rgb[n+2]=247;continue}
  let l=depth[i-2],r=depth[i+2],a=depth[i-W*2],b=depth[i+W*2]
  let dx=Math.min(5,Math.max(-5,(r-l)*.25||0)),dy=Math.min(5,Math.max(-5,(b-a)*.25||0))
  let shade=Math.min(1,Math.max(.05,.24+(.59+.34*dx+.46*dy)/Math.sqrt(1+dx*dx+dy*dy)+.0005*t))
  rgb[n]=10+72*shade;rgb[n+1]=49+147*shade;rgb[n+2]=60+139*shade
 }
 ctx.putImageData(pixels,0,0)
}
function paint(){if(!frame)frame=requestAnimationFrame(()=>{frame=0;draw()})}
function aim(az,tilt){if(scene){Object.assign(scene,{az,tilt,zoom:1});paint()}}
function loadShape(h,encoded){
 if(h!==modal.dataset.key||!modal.open)return
 const id=token
 ;(async()=>{
  const bytes=Uint8Array.from(atob(encoded),s=>s.charCodeAt(0))
  const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))
  const points=new Float32Array(new Int16Array(await new Response(stream).arrayBuffer()))
  if(id!==token)return
  let min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity]
  for(let i=0;i<points.length;i++){
   let k=i%3,v=points[i]+(i<3?0:points[i-3]);points[i]=v
   if(v<min[k])min[k]=v;if(v>max[k])max[k]=v
  }
  let center=min.map((v,k)=>(v+max[k])/2),extent=max.map((v,k)=>v-min[k])
  for(let i=0;i<points.length;i++)points[i]-=center[i%3]
  scene={points,range:extent[2],scale:.91*Math.min(W,H)/Math.max(1,Math.hypot(...extent))}
  el('shapeInfo').textContent='Outer wall and skin · approx. '+extent.map(v=>(v/5).toFixed(1)).join(' × ')+' mm'
  aim(...viewAngles())
 })().catch(()=>{el('shapeInfo').textContent='Unable to decode the shape.'})
}
function viewAngles(){return modal.dataset.pose==='top'?[0,Math.PI/2]:modal.dataset.pose==='side'?[Math.PI/2,.12]:[-.64,.42]}
function viewModel(r){
 token++;scene=null;cv.width=W
 modal.dataset.key=r.digest||r.h;modal.dataset.pose=r.pose||''
 el('shapeTitle').textContent=r.title
 el('shapeFile').textContent=r.name
 el('shapeInfo').textContent='Loading paths...'
 el('cut').value=100;modal.showModal()
 const script=document.createElement('script')
 script.src='shapes/'+modal.dataset.key+'.js'
 script.onerror=()=>{el('shapeInfo').textContent='Shape file missing. Keep the shapes folder beside this page.';script.remove()}
 script.onload=()=>script.remove()
 document.head.append(script)
}
modal.onclose=()=>{scene=null;token++}
el('closeModel').onclick=()=>modal.close()
el('cut').oninput=paint
el('topView').onclick=()=>aim(0,Math.PI/2)
el('sideView').onclick=()=>aim(Math.PI/2,0)
el('frontView').onclick=()=>aim(0,0)
el('homeView').onclick=()=>{el('cut').value=100;aim(...viewAngles())}
function magnify(f){if(scene){scene.zoom=Math.max(.5,Math.min(4,scene.zoom*f));paint()}}
el('zoomIn').onclick=()=>magnify(1.2);el('zoomOut').onclick=()=>magnify(1/1.2)
cv.onwheel=e=>{e.preventDefault();magnify(e.deltaY<0?1.12:1/1.12)}
let drag
cv.onpointerdown=e=>{cv.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY]}
cv.onpointermove=e=>{
 if(!scene||!drag||!cv.hasPointerCapture(e.pointerId))return
 scene.az-=(e.clientX-drag[0])*.012
 scene.tilt=Math.max(-Math.PI/2,Math.min(Math.PI/2,scene.tilt+(e.clientY-drag[1])*.012))
 drag=[e.clientX,e.clientY];paint()
}
cv.onlostpointercapture=()=>drag=null

const pendingFiles=new Map()
function jobBytes(hash,b64){pendingFiles.get(hash)?.(b64)}
async function binaryFile(r){
 const hash=r.digest||r.h
 if(!/^[a-f0-9]{64}$/.test(hash))throw Error('Invalid hash')
 const packed=await new Promise((resolve,reject)=>{
  const script=document.createElement('script')
  const finish=value=>{pendingFiles.delete(hash);script.remove();value?resolve(value):reject(Error('Missing file data'))}
  if(pendingFiles.has(hash))return reject(Error('Already loading'))
  pendingFiles.set(hash,finish)
  script.src='jobs/'+hash+'.js'
  script.onerror=()=>finish(null)
  script.onload=()=>{if(pendingFiles.has(hash))finish(null)}
  document.head.append(script)
 })
 const s=atob(packed),bytes=new Uint8Array(s.length)
 for(let i=0;i<s.length;i++)bytes[i]=s.charCodeAt(i)
 const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))
 const data=await new Response(stream).arrayBuffer()
 const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',data))
 if(Array.from(digest,x=>x.toString(16).padStart(2,'0')).join('')!==hash)throw Error('Integrity check failed')
 return new Blob([data],{type:'application/octet-stream'})
}
async function saveGcode(r,btn,note){
 btn.disabled=true
 let handle
 try{
  if(typeof window.showSaveFilePicker==='function'){
   try{
    handle=await window.showSaveFilePicker({suggestedName:r.saveAs,types:[{description:'G-code',accept:{'application/octet-stream':['.gcode']}}],excludeAcceptAllOption:true})
   }catch(e){if(e.name==='AbortError')throw e}
  }
  if(handle&&!/\.gcode$/i.test(handle.name)){note.textContent='Choose a .gcode extension. Nothing was written.';return}
  note.textContent='Checking file...'
  const blob=await binaryFile(r)
  if(handle){
   const writer=await handle.createWritable()
   try{await writer.write(blob);await writer.close()}catch(e){await writer.abort().catch(()=>{});throw e}
   note.textContent='Saved · '+handle.name
  }else{
   const url=URL.createObjectURL(blob),a=document.createElement('a')
   a.href=url;a.download=r.saveAs;a.target='_blank';a.rel='noopener'
   document.body.append(a);a.click();a.remove()
   setTimeout(()=>URL.revokeObjectURL(url),60000)
   note.textContent='Download requested · '+r.saveAs+' - check your Downloads folder.'
  }
 }catch(e){note.textContent=e.name==='AbortError'?'Save cancelled.':handle&&e.name!=='Error'?'Write failed. Check available space and permissions.':'Check the jobs folder and open this page in Edge or Chrome.'}
 finally{btn.disabled=false}
}
