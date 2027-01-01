import fs from 'fs';import {scenes,ALL} from './scenes.mjs';
const N=JSON.parse(fs.readFileSync('web/geo.json')).map(x=>x.n);const rx=p=>new RegExp('^'+p.replace(/[.\[\]]/g,'\\$&').replace(/\*/g,'.*')+'(\\[\\d+\\])?$');
const pick=l=>{const s=new Set();for(const p of l||[]){const neg=p[0]=='-',r=rx(neg?p.slice(1):p);for(const n of N)if(r.test(n))neg?s.delete(n):s.add(n)}return s};
const c={};for(const s of scenes)for(const n of pick(s.hot))(c[n]??=[]).push(s.id);
console.log('never new:',N.filter(n=>!c[n]));
console.log('n',N.length,'scenes',scenes.length);
const g={};for(const n of N)if(/screw|nuts?(_|\[|$)|washer/.test(n)){(g[(c[n]||['-']).join('+')]??=[]).push(n)}
for(const k in g)console.log(k,g[k].length,g[k].join(' ').slice(0,300));
