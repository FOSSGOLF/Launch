import {createRequire} from 'module';import http from 'http';import fs from 'fs';import path from 'path';const r=createRequire('/opt/node22/lib/node_modules/');const {chromium}=r('playwright');
const D='/home/user/ins/',W=D+'web/';const m=await import(D+'scenes.mjs?'+Date.now());const scenes=[...m.scenes,...m.thumbs];
const [,,sel,k0,n0]=process.argv;let L=scenes.filter(s=>!sel||sel=='all'||sel.split(',').some(p=>s.id.startsWith(p)));L=L.filter((s,i)=>i%(+n0||1)==(+k0||0));
const s=http.createServer((q,p)=>{const f=W+path.basename(q.url.split('?')[0]||'index.html');fs.readFile(q.url=='/'?W+'index.html':f,(e,b)=>{p.writeHead(e?404:200,{'content-type':/js$/.test(f)?'text/javascript':/json$/.test(f)?'application/json':q.url=='/'?'text/html':'application/octet-stream'});p.end(b)})}).listen(0,'127.0.0.1');
await new Promise(r=>s.on('listening',r));
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const p=await b.newPage({viewport:{width:1400,height:1050}});p.on('console',m=>/ERR|error/i.test(m.text())&&console.log(m.text().slice(0,300)));p.on('pageerror',e=>console.log('PAGEERR',e.message));
await p.goto(`http://127.0.0.1:${s.address().port}/`);await p.waitForFunction('window.ready||window.err');const er=await p.evaluate('window.err');if(er){console.log(er);process.exit(1)}
for(const x of L){const t=Date.now();await p.evaluate(x=>shot(x),x);const u=await p.evaluate(()=>document.getElementById('c').toDataURL('image/png'));fs.writeFileSync(D+'out/'+x.id+'.png',Buffer.from(u.split(',')[1],'base64'));console.log(x.id,Date.now()-t)}
await b.close();s.close();process.exit(0);
