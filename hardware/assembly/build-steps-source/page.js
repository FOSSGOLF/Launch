{const K='foss-launch-build',$=i=>document.getElementById(i),steps=[...document.querySelectorAll('.step')];
let done=new Set();try{done=new Set(JSON.parse(localStorage.getItem(K)||'[]'))}catch(e){}
const save=()=>{try{localStorage.setItem(K,JSON.stringify([...done]))}catch(e){}};
const draw=()=>{let n=0;for(const s of steps){const d=done.has(s.dataset.k);s.classList.toggle('ok',d);s.querySelector('input').checked=d;n+=d}
 $('count').textContent=n+' of '+steps.length+' done';$('fill').style.width=100*n/steps.length+'%';$('next').textContent=n==0?'First step':n==steps.length?'All done':'Next step';
 for(const a of document.querySelectorAll('.toc a')){const l=[...$(a.dataset.c).querySelectorAll('.step')];a.classList.toggle('ok',l.every(s=>done.has(s.dataset.k)))}};
for(const s of steps)s.querySelector('input').addEventListener('change',e=>{e.target.checked?done.add(s.dataset.k):done.delete(s.dataset.k);save();draw()});
$('next').addEventListener('click',()=>{(steps.find(s=>!done.has(s.dataset.k))||$('finished')).scrollIntoView()});
let arm=0;$('reset').addEventListener('click',e=>{if(!arm){arm=1;e.target.textContent='Tap again to clear';setTimeout(()=>{arm=0;e.target.textContent='Clear all ticks'},4000);return}arm=0;done.clear();save();draw();e.target.textContent='Clear all ticks'});
const z=$('zoom'),box=z.querySelector('div');document.addEventListener('click',e=>{const i=e.target.closest('.step figure img');if(!i||!z.showModal)return;const c=new Image();c.src=i.src;c.alt=i.alt;box.replaceChildren(c);z.showModal();box.scrollLeft=(box.scrollWidth-box.clientWidth)/2});
z.querySelector('button').addEventListener('click',()=>z.close());box.addEventListener('click',()=>z.close());
$('bar').hidden=false;draw()}
