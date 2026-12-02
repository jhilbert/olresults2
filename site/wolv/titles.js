"use strict";
(() => {
 const $=id=>document.getElementById(id), esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const fold=s=>String(s||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLocaleLowerCase('de-AT').replace(/ß/g,'ss');
 const controls=['title-year','title-format','title-category','title-club','title-search']; let data=[],view='awards';
 const sort=a=>[...new Set(a.filter(Boolean))].sort((a,b)=>a.localeCompare(b,'de',{numeric:true}));
 function options(id,values,placeholder){const el=$(id),old=el.value;el.innerHTML=`<option value="">${placeholder}</option>`+values.map(v=>`<option value="${esc(v)}">${esc(v)}</option>`).join('');if(values.includes(old))el.value=old;}
 function result(){
  const y=$('title-year').value,f=$('title-format').value,c=$('title-category').value,club=$('title-club').value,q=fold($('title-search').value.trim());
  const base=data.filter(a=>(!y||String(a.year)===y)&&(!f||a.format===f)&&(!c||a.category===c)&&(!club||a.club===club));
  const filtered=base.filter(a=>!q||a.members.some(m=>fold(m.name).includes(q)));
  if(view==='awards'){
   $('title-results').innerHTML=`<div class="title-table-wrap"><table class="title-table"><thead><tr><th>Jahr</th><th>Bewerb</th><th>Kategorie</th><th>Name</th><th>Verein</th></tr></thead><tbody>${filtered.map(a=>`<tr><td>${a.year}</td><td>${esc(a.format)}</td><td>${esc(a.category)}</td><td>${esc(a.members.map(m=>m.name).join(' / ')||'Nicht angegeben')}</td><td>${esc(a.club||'Nicht zugeordnet')}</td></tr>`).join('')}</tbody></table></div>`;
  } else {
   const groups=new Map();
   for(const a of base){const keys=view==='clubs'?[a.club||'Nicht zugeordnet']:a.members.map(m=>m.name);for(const name of new Set(keys)){if(!name)continue;const key=fold(name);if(!groups.has(key))groups.set(key,{name,awards:new Map()});groups.get(key).awards.set(a.id,a);}}
   let rank=0;const rows=[...groups.values()].sort((a,b)=>b.awards.size-a.awards.size||a.name.localeCompare(b.name,'de')).map((g,i,arr)=>{if(!i||g.awards.size!==arr[i-1].awards.size)rank=i+1;return {...g,rank};}).filter(g=>!q||(view==='people'?fold(g.name).includes(q):[...g.awards.values()].some(a=>a.members.some(m=>fold(m.name).includes(q)))));
   $('title-results').innerHTML=`<div class="title-table-wrap"><table class="title-table"><thead><tr><th>${view==='people'?'Läufer:in':'Verein'}</th><th class="title-number">Gold</th></tr></thead><tbody>${rows.map((g,i)=>`<tr><td><span class="title-rank">#${g.rank}</span> <button class="title-expand" aria-expanded="false" aria-controls="wolv-title-detail-${i}">${esc(g.name)} ▸</button></td><td class="title-number">${g.awards.size}</td></tr><tr id="wolv-title-detail-${i}" hidden><td colspan="2"><ul>${[...g.awards.values()].map(a=>`<li>${a.year} · ${esc(a.format)} · ${esc(a.category)} · ${esc(view==='people'?a.club:a.members.map(m=>m.name).join(' / '))}</li>`).join('')}</ul></td></tr>`).join('')}</tbody></table></div>`;
  }
  if(!filtered.length)$('title-results').insertAdjacentHTML('beforeend','<p>Keine Titel für diese Auswahl gefunden.</p>');
 }
 document.querySelectorAll('[data-wolv-page]').forEach(b=>b.addEventListener('click',()=>{document.querySelectorAll('[data-wolv-page]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));$('wolv-titles').hidden=b.dataset.wolvPage!=='titles';$('wolv-check').hidden=b.dataset.wolvPage!=='check';}));
 document.querySelectorAll('[data-title-view]').forEach(b=>b.addEventListener('click',()=>{view=b.dataset.titleView;document.querySelectorAll('[data-title-view]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));result();}));
 controls.forEach(id=>$(id).addEventListener(id==='title-search'?'input':'change',result));
 $('title-results').addEventListener('click',e=>{const b=e.target.closest('button[aria-controls]');if(!b)return;const d=$(b.getAttribute('aria-controls'));d.hidden=!d.hidden;b.setAttribute('aria-expanded',String(!d.hidden));});
 fetch('meistertitel.json',{cache:'no-cache'}).then(r=>{if(!r.ok)throw Error(r.status);return r.json();}).then(d=>{data=d.awards.map(a=>({...a,source_category:a.category,category:WolvTitleCategories.normalize(a.category)}));options('title-year',sort(data.map(a=>String(a.year))).reverse(),'Alle Jahre');options('title-format',sort(data.map(a=>a.format)),'Alle Bewerbe');options('title-category',sort(data.map(a=>a.category)),'Alle Kategorien');options('title-club',sort(data.map(a=>a.club)),'Alle Vereine');$('title-year').value=String(Math.max(...data.map(a=>a.year)));result();}).catch(()=>{$('title-results').textContent='Meistertitel konnten nicht geladen werden.';});
})();
