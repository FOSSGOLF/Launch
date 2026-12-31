import {chapters} from './steps.mjs';import fs from 'fs';
let n=0;const c={},at={};for(const ch of chapters)for(const s of ch.s){n++;s.n_=n;at[n]=s.t;for(const p of s.p||[])if(Array.isArray(p)){const k=p.slice(0,3).join(' ');c[k]=(c[k]||0)+p[3]}for(const i of [s.i,s.j])if(i&&!s.d&&!fs.existsSync('out/'+i+'.png'))console.log('no picture',i)}
console.log(n,c);
for(const ch of chapters)for(const s of ch.s)for(const t of [...(s.x||[]),...(s.p||[]).filter(p=>!Array.isArray(p)),s.o||'',s.w||''])for(const m of t.matchAll(/step (\d+)/g))console.log(s.n_,s.t,'->',m[1],at[m[1]]);
Object.entries(at).forEach(([k,v])=>console.log(k,v));
