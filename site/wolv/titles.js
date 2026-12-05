"use strict";
(() => {
 const $=id=>document.getElementById(id), esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const fold=s=>String(s||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLocaleLowerCase('de-AT').replace(/ß/g,'ss');
 const controls=['title-year','title-format','title-category','title-club','title-search']; let data=[],medals=[],hasPodiums=false,view='awards';
 const sort=a=>[...new Set(a.filter(Boolean))].sort((a,b)=>a.localeCompare(b,'de',{numeric:true}));
 function options(id,values,placeholder){const el=$(id),old=el.value;el.innerHTML=`<option value="">${placeholder}</option>`+values.map(v=>`<option value="${esc(v)}">${esc(v)}</option>`).join('');if(values.includes(old))el.value=old;}
 function result(){
  const y=$('title-year').value,f=$('title-format').value,c=$('title-category').value,club=$('title-club').value,q=fold($('title-search').value.trim());
  const base=(view==='awards'?data:medals).filter(a=>(!y||String(a.year)===y)&&(!f||a.format===f)&&(!c||a.category===c)&&(!club||a.club===club));
  const memberMatches=m=>[m.name,m.source_name,m.display_name].some(name=>fold(name).includes(q));
  const filtered=base.filter(a=>!q||a.members.some(memberMatches));
  if(view==='awards'){
   $('title-results').innerHTML=`<div class="title-table-wrap"><table class="title-table"><thead><tr><th>Jahr</th><th>Bewerb</th><th>Kategorie</th><th>Name</th><th>Verein</th></tr></thead><tbody>${filtered.map(a=>`<tr><td>${a.year}</td><td>${esc(a.format)}</td><td>${esc(a.category)}</td><td>${a.members.map(m=>`<span title="${esc([m.source_name&&`Quelle: ${m.source_name}`,m.oefol_id&&`ÖFOL-ID ${m.oefol_id}`,m.identity_basis].filter(Boolean).join(' · '))}">${esc(m.display_name||m.name)}</span>`).join(' / ')||'Nicht angegeben'}</td><td title="${esc(a.source_club&&a.source_club!==a.club?`Quelle: ${a.source_club}`:'')}">${esc(a.club||'Nicht zugeordnet')}</td></tr>`).join('')}</tbody></table></div>`;
  } else {
   const groups=new Map();
   for(const a of base){const entries=view==='clubs'?[{name:a.club||'Nicht zugeordnet',key:fold(a.club||'Nicht zugeordnet')}]:a.members.map(m=>({name:m.display_name||m.name,key:m.person_key||`${fold(m.name)}|${fold(a.club)}`,member:m}));for(const entry of entries){if(!entry.name)continue;if(!groups.has(entry.key))groups.set(entry.key,{name:entry.name,awards:new Map(),names:new Set()});const group=groups.get(entry.key);group.awards.set(a.id,a);if(entry.member)for(const n of [entry.member.name,entry.member.source_name,entry.member.display_name])if(n)group.names.add(n);}}
   const counts=g=>[1,2,3].map(r=>[...g.awards.values()].filter(a=>Number(a.rank||1)===r).length);
   const compare=(a,b)=>{for(let i=0;i<3;i++)if(a.counts[i]!==b.counts[i])return b.counts[i]-a.counts[i];return 0;};
   let rank=0;const rows=[...groups.values()].map(g=>({...g,counts:counts(g)})).sort((a,b)=>compare(a,b)||a.name.localeCompare(b.name,'de')).map((g,i,arr)=>{if(!i||compare(g,arr[i-1]))rank=i+1;return {...g,rank};}).filter(g=>!q||(view==='people'?[...g.names].some(n=>fold(n).includes(q)):[...g.awards.values()].some(a=>a.members.some(memberMatches))));
   $('title-results').innerHTML=`${hasPodiums?'':'<p class="wolv-scope">Silber und Bronze sind in diesem Datenstand noch nicht verfügbar.</p>'}<div class="title-table-wrap"><table class="title-table title-medal-table"><thead><tr><th>${view==='people'?'Läufer:in':'Verein'}</th><th class="medal-gold">Gold</th><th class="medal-silver">Silber</th><th class="medal-bronze">Bronze</th><th class="medal-total">Summe</th></tr></thead><tbody>${rows.map((g,i)=>`<tr><td><span class="title-rank">#${g.rank}</span> <button class="title-expand" aria-expanded="false" aria-controls="wolv-title-detail-${i}">${esc(g.name)} ▸</button></td>${g.counts.map((n,j)=>`<td class="medal-${['gold','silver','bronze'][j]}">${n||'–'}</td>`).join('')}<td class="medal-total">${g.counts.reduce((a,b)=>a+b,0)}</td></tr><tr id="wolv-title-detail-${i}" hidden><td colspan="5"><ul>${[...g.awards.values()].map(a=>`<li>${['','Gold','Silber','Bronze'][Number(a.rank||1)]} · ${a.year} · ${esc(a.format)} · ${esc(a.category)} · ${esc(view==='people'?a.club:a.members.map(m=>m.display_name||m.name).join(' / '))}</li>`).join('')}</ul></td></tr>`).join('')}</tbody></table></div>`;
  }
  if(!filtered.length)$('title-results').insertAdjacentHTML('beforeend','<p>Keine Titel für diese Auswahl gefunden.</p>');
 }
 document.querySelectorAll('[data-wolv-page]').forEach(b=>b.addEventListener('click',()=>{document.querySelectorAll('[data-wolv-page]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));$('wolv-titles').hidden=b.dataset.wolvPage!=='titles';$('wolv-check').hidden=b.dataset.wolvPage!=='check';}));
 document.querySelectorAll('[data-title-view]').forEach(b=>b.addEventListener('click',()=>{view=b.dataset.titleView;document.querySelectorAll('[data-title-view]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));result();}));
 controls.forEach(id=>$(id).addEventListener(id==='title-search'?'input':'change',result));
 $('title-results').addEventListener('click',e=>{const b=e.target.closest('button[aria-controls]');if(!b)return;const d=$(b.getAttribute('aria-controls'));d.hidden=!d.hidden;b.setAttribute('aria-expanded',String(!d.hidden));});
 const sourceBase=document.body.dataset.titleSourceBase||'';
 fetch(`${sourceBase}meistertitel.json`,{cache:'no-cache'}).then(r=>{if(!r.ok)throw Error(r.status);return r.json();}).then(d=>{const normalize=a=>({...a,source_category:a.category,category:WolvTitleCategories.normalize(a.category)});data=d.awards.map(normalize);hasPodiums=Array.isArray(d.medals);medals=(d.medals||d.awards).map(normalize);options('title-year',sort(medals.map(a=>String(a.year))).reverse(),'Alle Jahre');options('title-format',sort(medals.map(a=>a.format)),'Alle Bewerbe');options('title-category',sort(medals.map(a=>a.category)),'Alle Kategorien');options('title-club',sort(medals.map(a=>a.club)),'Alle Vereine');$('title-year').value=String(Math.max(...data.map(a=>a.year)));result();}).catch(()=>{$('title-results').textContent='Meistertitel konnten nicht geladen werden.';});
})();
