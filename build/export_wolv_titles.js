"use strict";
// Reuse the main application's eligibility rules; no inferred ANNE awards.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const {execFileSync}=require('node:child_process');
const root=path.resolve(__dirname,'..'), rules=require('../site/domain_rules.js');
const db=path.join(root,'site/data/results.db'), source=fs.readFileSync(path.join(root,'site/app.js'),'utf8');
const boot=source.indexOf('window.addEventListener("hashchange", route);');
if(boot<0) throw Error('Application boot marker missing');
const python=`import json,sqlite3,sys\nc=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True)\nc.row_factory=sqlite3.Row\nprint(json.dumps([dict(r) for r in c.execute(sys.argv[2],json.loads(sys.argv[3]))],ensure_ascii=False))`;
const ctx=vm.createContext({window:{OLRDomainRules:rules},document:{getElementById:()=>({})},location:{search:''},localStorage:{getItem:()=>null},URLSearchParams,
 runSql:(sql,params)=>JSON.parse(execFileSync('python3',['-c',python,db,sql,JSON.stringify(params)],{encoding:'utf8',maxBuffer:50*1024*1024}))});
vm.runInContext(source.slice(0,boot)+`\nquery=(sql,params=[])=>runSql(sql,params); globalThis.results=fetchRegionalPodiums({jurisdiction:'WIEN',dw:{sql:'',params:[]}});`,ctx);
const clubNames=['Naturfreunde Wien','OLT Transdanubien','OLC Wienerwald','OLC Tyrolia WW','OLC Tyrolia','MTV Hernals','OLG Ströck Wien','OLG Ströck','SC Theresianum','USC Theresianum','USC Theres.','OLT Transdan.','NF Wien','TVN','WATV','WAT','SVD','ÖWSC','OLC'];
function canonicalClub(s){return ({'NF Wien':'Naturfreunde Wien','TVN':'Naturfreunde Wien','WAT':'WAT-OL','WATV':'WAT-OL','OLC Tyrolia WW':'OLC Wienerwald','OLC Tyrolia':'OLC Wienerwald','SVD':'SV Donaustadt','OLT Transdan.':'OLT Transdanubien','USC Theres.':'USC Theresianum'})[s]||s||'';}
function person(s){s=s.trim().replace(/\s+/g,' ');const m=s.match(/^([A-ZÄÖÜ][A-ZÄÖÜß\-]+(?:\s+[A-ZÄÖÜ][A-ZÄÖÜß\-]+)*)\s+(.+)$/u);return m?`${m[2]} ${m[1]}`:s;}
function historical(text){
 let club='', names=text.trim().replace(/\s*\*\)\s*$/, '');
 const colon=names.indexOf(':');
 if(colon>=0){club=names.slice(0,colon).trim();names=names.slice(colon+1).trim();}
 else {const match=clubNames.find(c=>names.toLocaleLowerCase('de-AT').endsWith(' '+c.toLocaleLowerCase('de-AT')));if(match){club=match;names=names.slice(0,-match.length).trim();}}
 return {club:canonicalClub(club),members:names.split(/\s*\/\s*|\s+-\s+/).map(person).filter(Boolean).map(name=>({name}))};
}
function format(s){if(/mixed/i.test(s))return 'Mixed-Staffel';if(/staffel/i.test(s))return 'Staffel';if(/nacht/i.test(s))return 'Nacht';if(/mittel/i.test(s))return 'Mittel';if(/sprint/i.test(s))return 'Sprint';if(/lang|tag\s*-?\s*ol/i.test(s))return 'Lang';if(/(?:jugend|nachwuchs).*senior/i.test(s))return 'Nachwuchs & Senioren';return 'Weitere Bewerbe';}
const awards=[];
for(const y of JSON.parse(fs.readFileSync(path.join(root,'site/wolv/data.json'))).years.filter(y=>y.year<2013)){
 for(const [index,e] of y.entries.entries())for(const medal of e.medals.filter(m=>m.rank===1)){
  const parsed=historical(medal.text); if(!parsed.members.length)continue;
  const head=(e.source_heading||'').replace(/\(\d+\)/g,'').replace(/\s+/g,' ').replace(/:\s*$/,'').trim();
  // The separate, complete general-class lists are authoritative for these
  // two classes. Avoid counting the same long-distance title twice.
  if(format(e.discipline)==='Lang' && /^(?:H\s*21\s*-?|D\s*19\s*-?)$/i.test(head||e.source_category))continue;
  awards.push({id:`wolv:${y.year}:${index}`,year:y.year,format:format(e.discipline),category:head||e.source_category,club:parsed.club,members:parsed.members,source:'WOLV',source_text:medal.text,source_url:y.source_url});
 }
}
const official=JSON.parse(execFileSync('python3',[path.join(root,'build/extract_wolv_champions.py')],{encoding:'utf8',maxBuffer:1024*1024}));
for(const row of official.filter(r=>r.year<2013&&r.gold&&!/keine wertung/i.test(r.gold))){
 for(const [i,raw] of row.gold.split('\n').entries()){
  const match=raw.match(/^(.*?)\s*\(([^()]*)\)\s*$/);if(!match)continue;
  awards.push({id:`wolv:general:${row.year}:${row.category}:${i}`,year:row.year,format:'Lang',category:row.category,club:canonicalClub(match[2]),members:[{name:person(match[1])}],source:'WOLV',source_text:raw,source_url:row.source_url});
 }
}
const modern=new Map();
// WOLV annual lists identify these otherwise generically named events as
// long-distance championships (general or youth/seniors), by date.
const confirmedLongEvents=new Set([864,877,1203,1368,1371,1621,1704,2040,2172,3055,3266,3325,3812,3940,4589,4848,5496]);
for(const r of ctx.results){const year=Number(String(r.date||'').slice(0,4));if(year<2013||r.national_rank!==1)continue;
 const id=`anne:${r.regional_entry_id}:${r.club_name||''}`;
 const stageFormat=format(r.stage_title||''), eventFormat=format(r.event_title||'');
 const eventFormatFinal=confirmedLongEvents.has(Number(r.event_id))?'Lang':eventFormat;
 if(!modern.has(id))modern.set(id,{id,year,format:stageFormat==='Weitere Bewerbe'||confirmedLongEvents.has(Number(r.event_id))?eventFormatFinal:stageFormat,category:r.category,club:r.club_name||'',members:[],source:'ANNE',source_url:`../index.html#/event/${r.event_id}`});
 const award=modern.get(id);if(r.person_name&&!award.members.some(m=>m.id===r.person_id&&m.name===r.person_name))award.members.push({id:r.person_id,name:r.person_name});
}
awards.push(...modern.values());awards.sort((a,b)=>b.year-a.year||a.format.localeCompare(b.format,'de')||String(a.category).localeCompare(String(b.category),'de'));
if(!awards.some(a=>a.year===1972)||!awards.some(a=>a.year>=2013))throw Error('Missing historical or ANNE awards');
const out={schema_version:1,generated_at:new Date().toISOString(),scope:'1972–1993 nur allgemeine Langdistanz; 1994–2012 WOLV-Jahreslisten; ab 2013 ANNE/OLResults',awards};
fs.writeFileSync(path.join(root,'site/wolv/meistertitel.json'),JSON.stringify(out));
console.log(`WOLV-Meistertafel: ${awards.length} Titel, davon ${modern.size} ANNE; historische Langlisten ${official.length} Zeilen`);
