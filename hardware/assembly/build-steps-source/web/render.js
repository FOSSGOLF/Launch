const T=THREE,S=2;let man,bodies={},order=[],W=1400,H=1050;
const cv=document.getElementById('c'),glc=document.createElement('canvas');
const R=new T.WebGLRenderer({canvas:glc,antialias:true,preserveDrawingBuffer:true,alpha:true});
R.shadowMap.enabled=true;R.shadowMap.type=T.PCFSoftShadowMap;R.toneMapping=T.NoToneMapping;
const scene=new T.Scene(),cam=new T.PerspectiveCamera(16,W/H,10,20000);cam.up.set(0,0,1);
const hemi=new T.HemisphereLight(0xffffff,0xa9b2ba,1.8);hemi.position.set(0,0,1);scene.add(hemi);
const key=new T.DirectionalLight(0xffffff,2.1);key.castShadow=true;key.shadow.mapSize.set(4096,4096);key.shadow.radius=5;key.shadow.bias=-.0006;key.shadow.normalBias=.25;scene.add(key,key.target);
const fill=new T.DirectionalLight(0xffffff,.85);scene.add(fill,fill.target);
const ground=new T.Mesh(new T.PlaneGeometry(6000,6000),new T.ShadowMaterial({opacity:.22}));ground.receiveShadow=true;scene.add(ground);
const mWhite=new T.MeshBasicMaterial({color:0xffffff,side:2}),mBlack=new T.MeshBasicMaterial({color:0,side:2});
async function init(){
  man=await(await fetch('geo.json')).json();const b=await(await fetch('geo.bin')).arrayBuffer();
  for(const m of man){const n=m.k*3,g=new T.BufferGeometry();
    g.setAttribute('position',new T.BufferAttribute(new Float32Array(b,m.off,n),3));g.setAttribute('normal',new T.BufferAttribute(new Float32Array(b,m.off+n*4,n),3));g.setAttribute('color',new T.BufferAttribute(new Float32Array(b,m.off+n*8,n),3));
    const c=new T.Color(m.c||'#999'),dark=(c.r+c.g+c.b)/3<.06,metal=['#aeb4bb','#b4b9bf','#c9a24a','#8f959c','#c3c7cc','#c3c8cf'].includes(m.c);
    const mat=new T.MeshStandardMaterial({vertexColors:true,roughness:metal?.35:.62,metalness:metal?.25:0,side:2});
    const e=new T.Mesh(g,mat);e.castShadow=e.receiveShadow=true;const G=new T.Group();G.add(e);G.matrixAutoUpdate=false;scene.add(G);
    bodies[m.n]={m,G,e,mat,dark,metal,edge:null};order.push(m.n)}
}
const rx=p=>new RegExp('^'+p.replace(/[.\[\]]/g,'\\$&').replace(/\*/g,'.*')+'(\\[\\d+\\])?$');
function pick(l){const s=new Set();for(const p of l||[]){const neg=p[0]=='-',r=rx(neg?p.slice(1):p);let k=0;for(const n of order)if(r.test(n)){neg?s.delete(n):s.add(n);k++}if(!k)console.log('ERR no part '+p)}return s}
function edges(b){if(!b.edge){const g=new T.EdgesGeometry(b.e.geometry,/^wire|^ribbon/.test(b.m.n)?60:24);b.edge=new T.LineSegments(g,new T.LineBasicMaterial({color:b.dark?0x6a6e76:0x2a3036,transparent:true,opacity:b.dark?.75:.6}));b.G.add(b.edge)}return b.edge}
const V=a=>new T.Vector3(...a);
window.shot=function(s){
  W=s.w||1400;H=s.h||s._h||1050;
  const show=pick(s.show),hot=pick(s.hot),ghost=pick(s.ghost);for(const n of hot)show.add(n);for(const n of ghost)show.add(n);
  const off={};
  for(const n of order){const b=bodies[n];b.G.matrix.identity();b.G.visible=show.has(n);off[n]=[0,0,0]}
  for(const [p,d] of s.move||[])for(const n of pick([p]))off[n]=off[n].map((v,i)=>v+d[i]);
  const pl={};for(const n of order)pl[n]=[0,0,0];for(const [p,d] of s.place||[])for(const n of pick([p]))pl[n]=pl[n].map((v,i)=>v+d[i]);
  const fr={},to={};
  for(const n of order){const M=new T.Matrix4().makeTranslation(...pl[n]);for(const [p,r] of s.rot||[])if(rx(p).test(n)){const a=r.a||'x',c=V(r.c);M.premultiply(new T.Matrix4().makeTranslation(-c.x,-c.y,-c.z)).premultiply(new T.Matrix4()['makeRotation'+a.toUpperCase()](r.d*Math.PI/180)).premultiply(new T.Matrix4().makeTranslation(c.x,c.y,c.z))}
    const mid=V(bodies[n].m.lo).add(V(bodies[n].m.hi)).multiplyScalar(.5);to[n]=mid.clone().applyMatrix4(M);M.premultiply(new T.Matrix4().makeTranslation(...off[n]));fr[n]=mid.clone().applyMatrix4(M);
    const g=bodies[n].G;if(s.all){} g.matrix.copy(M);g.matrixWorldNeedsUpdate=true}
  if(s.turn){const A=new T.Matrix4();for(const r of s.turn){const c=V(r.c);A.premultiply(new T.Matrix4().makeTranslation(-c.x,-c.y,-c.z)).premultiply(new T.Matrix4()['makeRotation'+(r.a||'x').toUpperCase()](r.d*Math.PI/180)).premultiply(new T.Matrix4().makeTranslation(c.x,c.y,c.z))}
    for(const n of order){bodies[n].G.matrix.premultiply(A);bodies[n].G.matrixWorldNeedsUpdate=true;fr[n].applyMatrix4(A);to[n].applyMatrix4(A)} s._A=A}else s._A=new T.Matrix4();
  scene.updateMatrixWorld(true);
  for(const n of show){const b=bodies[n],g=ghost.has(n),e=edges(b);b.mat.transparent=g;b.mat.opacity=g?.13:1;b.mat.depthWrite=!g;b.e.castShadow=!g;b.e.receiveShadow=!g;b.e.renderOrder=g?2:0;e.renderOrder=g?3:1;e.visible=!/^wire/.test(n);e.material.opacity=g?.35:(b.dark?.75:.6);b.mat.color.set(0xffffff);b.mat.needsUpdate=true}
  for(const [p,c] of s.tint||[])for(const n of pick([p]))bodies[n].mat.color.set(c);
  // bounds
  const pts=[];let lo=new T.Vector3(1e9,1e9,1e9),hi=lo.clone().negate();
  const fit=s.cam.fit?pick(s.cam.fit):show;const box=n=>{const b=bodies[n],o=[],a=b.m.lo,h=b.m.hi;for(let i=0;i<8;i++)o.push(new T.Vector3(i&1?h[0]:a[0],i&2?h[1]:a[1],i&4?h[2]:a[2]).applyMatrix4(b.G.matrix));return o};
  for(const n of fit)pts.push(...box(n));for(const p of s.cam.pts||[])pts.push(V(p).applyMatrix4(s._A));
  for(const n of show)for(const p of box(n)){lo.min(p);hi.max(p)}
  const az=s.cam.az*Math.PI/180,el=s.cam.el*Math.PI/180,dir=new T.Vector3(Math.sin(az)*Math.cos(el),-Math.cos(az)*Math.cos(el),Math.sin(el));
  cam.up.set(0,0,1);if(Math.abs(s.cam.el)>85)cam.up.set(-Math.sin(az),Math.cos(az),0);
  cam.aspect=W/H;cam.fov=s.cam.fov||16;cam.updateProjectionMatrix();
  const c=new T.Vector3();for(const p of pts)c.add(p);c.divideScalar(pts.length);let D=1500;const pad=s.cam.pad??.1,q=new T.Vector3(),t=Math.tan(cam.fov*Math.PI/360);
  for(let i=0;i<14;i++){cam.position.copy(c).addScaledVector(dir,D);cam.lookAt(c);cam.updateMatrixWorld();let x0=9,x1=-9,y0=9,y1=-9;for(const p of pts){q.copy(p).project(cam);x0=Math.min(x0,q.x);x1=Math.max(x1,q.x);y0=Math.min(y0,q.y);y1=Math.max(y1,q.y)}
    const rt=new T.Vector3().setFromMatrixColumn(cam.matrixWorld,0),up=new T.Vector3().setFromMatrixColumn(cam.matrixWorld,1);c.addScaledVector(rt,(x0+x1)/2*D*t*cam.aspect).addScaledVector(up,(y0+y1)/2*D*t);
    D*=Math.max((x1-x0)/2,(y1-y0)/2)/(1-2*pad)}
  if(!s.h&&!s._h){let x0=9,x1=-9,y0=9,y1=-9;for(const p of pts){q.copy(p).project(cam);x0=Math.min(x0,q.x);x1=Math.max(x1,q.x);y0=Math.min(y0,q.y);y1=Math.max(y1,q.y)}const wx=(x1-x0)/2*W,hy=(y1-y0)/2*H,k=(1-2*pad);const need=wx>=hy*W/H*.999?hy+W*2*pad:H;s._h=Math.round(Math.max(s.minh||640,Math.min(1050,need)));if(s._h!=H)return shot(s)}
  if(s.cam.shift){const rt=new T.Vector3().setFromMatrixColumn(cam.matrixWorld,0),up=new T.Vector3().setFromMatrixColumn(cam.matrixWorld,1);c.addScaledVector(rt,-s.cam.shift[0]*2*D*t*cam.aspect).addScaledVector(up,s.cam.shift[1]*2*D*t)}
  cam.position.copy(c).addScaledVector(dir,D);cam.near=Math.max(5,D-3000);cam.far=D+4000;cam.lookAt(c);cam.updateProjectionMatrix();cam.updateMatrixWorld();
  const mid=lo.clone().add(hi).multiplyScalar(.5),rad=lo.distanceTo(hi)/2,rt=new T.Vector3().setFromMatrixColumn(cam.matrixWorld,0),up2=new T.Vector3().setFromMatrixColumn(cam.matrixWorld,1);
  const ld=dir.clone().multiplyScalar(.75).addScaledVector(rt,-.55).add(new T.Vector3(0,0,s.cam.el<0?-.7:1.0)).normalize();
  key.position.copy(mid).addScaledVector(ld,rad*3);key.target.position.copy(mid);const sc=key.shadow.camera;sc.left=sc.bottom=-rad*1.15;sc.right=sc.top=rad*1.15;sc.near=rad*.5;sc.far=rad*6;sc.updateProjectionMatrix();key.shadow.needsUpdate=true;
  fill.position.copy(mid).addScaledVector(dir,rad*2).addScaledVector(rt,rad*2);fill.target.position.copy(mid);
  ground.visible=s.ground!==false&&s.cam.el>3;ground.position.z=(s.gz??lo.z)-.3;
  for(const l of[key,fill])l.target.updateMatrixWorld();
  R.setPixelRatio(1);R.setSize(W*S,H*S,false);R.setClearColor(0,0);
  R.render(scene,cam);
  cv.width=W;cv.height=H;const x=cv.getContext('2d');x.imageSmoothingQuality='high';x.fillStyle=s.bg||'#a9cfe6';x.fillRect(0,0,W,H);
  x.drawImage(glc,0,0,W,H);
  // outline of the new parts
  if(hot.size&&s.outline!==false){const sv=[];ground.visible=false;for(const n of show){const b=bodies[n];sv.push([b,b.e.visible]);if(ghost.has(n)){b.e.visible=false;b.edge.visible=false}else{b.e.material=hot.has(n)?mWhite:mBlack;b.edge.visible=false}}
    R.setClearColor(0,1);R.render(scene,cam);for(const [b,v] of sv){b.e.visible=v;b.e.material=b.mat}
    const k=document.createElement('canvas');k.width=W;k.height=H;const y=k.getContext('2d');y.imageSmoothingQuality='high';y.drawImage(glc,0,0,W,H);const im=y.getImageData(0,0,W,H),d=im.data;for(let i=0;i<d.length;i+=4){d[i+3]=d[i];d[i]=255;d[i+1]=94;d[i+2]=0}y.putImageData(im,0,0);
    const o=document.createElement('canvas');o.width=W;o.height=H;const z=o.getContext('2d'),r=s.ow||5;for(let i=0;i<24;i++)z.drawImage(k,Math.cos(i*Math.PI/12)*r,Math.sin(i*Math.PI/12)*r);z.globalCompositeOperation='destination-out';z.drawImage(k,0,0);z.drawImage(k,0,0);x.drawImage(o,0,0)}
  const P=v=>{const q=(v.isVector3?v.clone():V(v).applyMatrix4(s._A)).project(cam);return[(q.x+1)/2*W,(1-q.y)/2*H]};window.P=P;
  // dashed travel lines
  x.lineCap='round';x.lineJoin='round';
  for(const n of pick(s.lines)){const a=P(fr[n]),b=P(to[n]);x.setLineDash([3,11]);x.strokeStyle='#ff5e00';x.lineWidth=4.5;x.beginPath();x.moveTo(...a);x.lineTo(...b);x.stroke();x.setLineDash([]);x.fillStyle='#ff5e00';x.beginPath();x.arc(...b,6,0,7);x.fill()}
  const arrow=(a,b,w=15)=>{const L=Math.hypot(b[0]-a[0],b[1]-a[1]),u=[(b[0]-a[0])/L,(b[1]-a[1])/L],n=[-u[1],u[0]],h=Math.min(w*2.6,L*.6),q=(t,k)=>[a[0]+u[0]*t+n[0]*k,a[1]+u[1]*t+n[1]*k];const p=[q(0,w/2),q(L-h,w/2),q(L-h,w*1.35),q(L,0),q(L-h,-w*1.35),q(L-h,-w/2),q(0,-w/2)];x.beginPath();p.forEach((v,i)=>i?x.lineTo(...v):x.moveTo(...v));x.closePath();x.strokeStyle='#fff';x.lineWidth=8;x.stroke();x.fillStyle='#ff5e00';x.fill()};
  for(const a of s.arrows||[]){if(a.of){const n=[...pick([a.of])][0],f=fr[n],t=to[n],k=a.t||[.3,.95];let p=P(f.clone().lerp(t,k[0])),q=P(f.clone().lerp(t,k[1]));if(a.o){p=[p[0]+a.o[0],p[1]+a.o[1]];q=[q[0]+a.o[0],q[1]+a.o[1]]}arrow(p,q,a.w)}else arrow(P(a[0]),P(a[1]),a[2])}
  // round arrows: centre, axis plane given by 3 points
  for(const a of s.curves||[]){const pp=a.p.map(P);x.beginPath();x.moveTo(...pp[0]);for(let i=1;i<pp.length;i++)x.lineTo(...pp[i]);x.strokeStyle='#fff';x.lineWidth=22;x.stroke();x.strokeStyle='#ff5e00';x.lineWidth=14;x.stroke();const e=pp.at(-1),f=pp.at(-2),L=Math.hypot(e[0]-f[0],e[1]-f[1]),u=[(e[0]-f[0])/L,(e[1]-f[1])/L];arrow([e[0]-u[0]*2,e[1]-u[1]*2],[e[0]+u[0]*38,e[1]+u[1]*38],15)}
  // labels
  const fs=s.fs||48;x.font=`600 ${fs}px Inter`;x.textBaseline='middle';const L=[];
  for(const l of s.labels||[]){let a;if(l.of){const n=[...pick([l.of])][0];a=P(fr[n].clone().add(V(l.d||[0,0,0])))}else if(l.on){let bd=1e9,bv=null;const q=V(l.p);for(const n of pick([l.on])){const A=bodies[n].e.geometry.attributes.position.array;for(let i=0;i<A.length;i+=3){const d=(A[i]-q.x)**2+(A[i+1]-q.y)**2+(A[i+2]-q.z)**2;if(d<bd){bd=d;bv=new T.Vector3(A[i],A[i+1],A[i+2]).applyMatrix4(bodies[n].G.matrix)}}}a=P(bv)}else a=P(l.p);const ls=l.t.split('\n'),w=Math.max(...ls.map(v=>x.measureText(v).width))+fs*.9,h=ls.length*fs*1.18+fs*.5;let cx=l.at?l.at[0]*W:a[0]+l.o[0],cy=l.at?l.at[1]*H:a[1]+l.o[1];cx=Math.max(w/2+12,Math.min(W-w/2-12,cx));cy=Math.max(h/2+12,Math.min(H-h/2-12,cy));L.push({a,cx,cy,w,h,ls,t:l.t})}
  for(const l of L){x.strokeStyle='#fff';x.lineWidth=9;x.beginPath();x.moveTo(l.cx,l.cy);x.lineTo(...l.a);x.stroke();x.strokeStyle='#14181b';x.lineWidth=4;x.stroke();x.fillStyle='#fff';x.beginPath();x.arc(...l.a,11,0,7);x.fill();x.fillStyle='#14181b';x.beginPath();x.arc(...l.a,7,0,7);x.fill()}
  for(const l of L){x.fillStyle='#14181b';x.beginPath();x.roundRect(l.cx-l.w/2,l.cy-l.h/2,l.w,l.h,10);x.fill();x.fillStyle='#fff';x.textAlign='center';l.ls.forEach((v,i)=>x.fillText(v,l.cx,l.cy+(i-(l.ls.length-1)/2)*fs*1.18+2))}
  for(let i=0;i<L.length;i++)for(let j=i+1;j<L.length;j++){const a=L[i],b=L[j];if(Math.abs(a.cx-b.cx)<(a.w+b.w)/2&&Math.abs(a.cy-b.cy)<(a.h+b.h)/2)console.log('ERR labels overlap in '+s.id+': '+a.t+' / '+b.t)}
  return true};
init().then(()=>window.ready=1,e=>window.err=String(e));
