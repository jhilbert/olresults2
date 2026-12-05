"use strict";
// Reuse the main application's eligibility rules; no inferred ANNE awards.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const {execFileSync}=require('node:child_process');
const {canonicalClub,createResolver}=require('./wolv_identity.js');
const root=path.resolve(__dirname,'..'), rules=require('../site/domain_rules.js');
const db=path.join(root,'site/data/results.db'), source=fs.readFileSync(path.join(root,'site/app.js'),'utf8');
const boot=source.indexOf('window.addEventListener("hashchange", route);');
if(boot<0) throw Error('Application boot marker missing');
const python=`import json,sqlite3,sys\nc=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True)\nc.row_factory=sqlite3.Row\nprint(json.dumps([dict(r) for r in c.execute(sys.argv[2],json.loads(sys.argv[3]))],ensure_ascii=False))`;
const ctx=vm.createContext({window:{OLRDomainRules:rules},document:{getElementById:()=>({})},location:{search:''},localStorage:{getItem:()=>null},URLSearchParams,
 runSql:(sql,params)=>JSON.parse(execFileSync('python3',['-c',python,db,sql,JSON.stringify(params)],{encoding:'utf8',maxBuffer:50*1024*1024}))});
vm.runInContext(source.slice(0,boot)+`\nquery=(sql,params=[])=>runSql(sql,params); globalThis.results=fetchRegionalPodiums({jurisdiction:'WIEN',dw:{sql:'',params:[]}});`,ctx);
const clubNames=['Naturfreunde Wien','OLT Transdanubien','OLC Wienerwald','OLC-Tyrolia-Wienerwald','OLC Wienerw.','OLC Wienerw','OLC WWald','OLV Wienerwald','OC Wienerwald','OLC Wien','OLC Tyrolia WW','OLC Tyrolia','MTV Hernals','OLG Ströck Wien','OLG Ströck','SC Theresianum','USC Theresianum','USC Theres.','OLT Transdan.','OLT Transdan','NF Wien','TVN','WATV','WAT','SVD','ÖWSC','OLC'];
function person(s){s=s.trim().replace(/^(?:-\s+)+/,'').replace(/\s+/g,' ');const historic=s.match(/^([A-ZÄÖÜ][A-ZÄÖÜß\-]+)\s+\([A-ZÄÖÜß\-]+\)\s+(.+)$/u);if(historic)return `${historic[2]} ${historic[1]}`;const m=s.match(/^([A-ZÄÖÜ][A-ZÄÖÜß\-]+(?:\s+[A-ZÄÖÜ][A-ZÄÖÜß\-]+)*)\s+(.+)$/u);return m?`${m[2]} ${m[1]}`:s;}
function historical(text){
 let club='', names=text.trim().replace(/\s*\*\)\s*$/, '');
 const colon=names.indexOf(':');
 if(colon>=0){club=names.slice(0,colon).trim();names=names.slice(colon+1).trim();}
 else {const match=clubNames.find(c=>names.toLocaleLowerCase('de-AT').endsWith(' '+c.toLocaleLowerCase('de-AT')));if(match){club=match;names=names.slice(0,-match.length).trim();}}
 return {club,members:names.split(/\s*\/\s*|\s+-\s+/).map(person).filter(Boolean).map(name=>({name}))};
}
function format(s){if(/mixed/i.test(s))return 'Mixed-Staffel';if(/staffel/i.test(s))return 'Staffel';if(/nacht/i.test(s))return 'Nacht';if(/mittel/i.test(s))return 'Mittel';if(/sprint/i.test(s))return 'Sprint';if(/lang|tag\s*-?\s*ol/i.test(s))return 'Lang';if(/(?:jugend|nachwuchs).*senior/i.test(s))return 'Nachwuchs & Senioren';return 'Weitere Bewerbe';}
const awards=[], medals=[];
for(const y of JSON.parse(fs.readFileSync(path.join(root,'site/wolv/data.json'))).years.filter(y=>y.year<2013)){
 for(const [index,e] of y.entries.entries())for(const [medalIndex,medal] of e.medals.entries()){
  if(![1,2,3].includes(medal.rank))continue;
  // Two equal first places were flattened into one WOLV medal text during
  // PDF extraction; they are two individual winners from different clubs.
  const tied2006=y.year===2006&&e.discipline==='SPRINT - OL'&&e.source_heading==='H 17- :'&&medal.text==='WITTBERGER Georg OLC Wienerwald BOSINA Ernst NF Wien';
  const parsedRows=tied2006?[historical('WITTBERGER Georg OLC Wienerwald'),historical('BOSINA Ernst NF Wien')]:[historical(medal.text)];
  const rawHead=(e.source_heading||'').replace(/\(\d+\)/g,'').replace(/\s+/g,' ').replace(/:\s*$/,'').trim();
  // PDF/HTML continuation rows sometimes start with a team member or club;
  // their stable table category must not be mistaken for that continuation.
  const head=/^(?:(?:D|H|W|DH)\s*[-\d]|mixed\b|nachwuchs\b|senioren\b|allgemein)/i.test(rawHead)?rawHead:e.source_category;
  // The separate, complete general-class lists are authoritative for these
  // two classes. Avoid counting the same long-distance title twice.
  if(format(e.discipline)==='Lang' && /^(?:H\s*21\s*-?|D\s*19\s*-?)$/i.test(head||e.source_category))continue;
  for(const [tieIndex,parsed] of parsedRows.entries())if(parsed.members.length){
   const additionalGold=medal.rank===1&&e.medals.slice(0,medalIndex).some(m=>m.rank===1);
   const baseId=`wolv:${y.year}:${index}${tied2006?`:tie:${tieIndex}`:additionalGold?`:tie:${medalIndex}`:''}`;
   const award={id:medal.rank===1?baseId:`${baseId}:rank:${medal.rank}:${medalIndex}`,rank:medal.rank,year:y.year,format:format(e.discipline),category:head||e.source_category,club:parsed.club,members:parsed.members,source:'WOLV',source_text:medal.text,source_url:y.source_url};
   medals.push(award);if(medal.rank===1)awards.push(award);
  }
 }
}
const official=JSON.parse(execFileSync('python3',[path.join(root,'build/extract_wolv_champions.py')],{encoding:'utf8',maxBuffer:1024*1024}));
for(const row of official.filter(r=>r.year<2013&&r.gold&&!/keine wertung/i.test(r.gold))){
 for(const [rank,field] of [[1,'gold'],[2,'silver'],[3,'bronze']])for(const [i,raw] of String(row[field]||'').split('\n').entries()){
  const match=raw.match(/^(.*?)\s*\(([^()]*)\)\s*$/);if(!match)continue;
  const award={id:`wolv:general:${row.year}:${row.category}:${i}${rank===1?'':`:rank:${rank}`}`,rank,year:row.year,format:'Lang',category:row.category,club:match[2],members:[{name:person(match[1])}],source:'WOLV',source_text:raw,source_url:row.source_url};medals.push(award);if(rank===1)awards.push(award);
 }
}
const modern=new Map();
// WOLV annual lists identify these otherwise generically named events as
// long-distance championships (general or youth/seniors), by date.
const confirmedLongEvents=new Set([864,877,1203,1368,1371,1621,1704,2040,2172,3055,3266,3325,3812,3940,4589,4848,5496]);
for(const r of ctx.results){const year=Number(String(r.date||'').slice(0,4));if(year<2013||![1,2,3].includes(Number(r.national_rank)))continue;
 const id=`anne:${r.regional_entry_id}:${r.club_name||''}`;
 const stageFormat=format(r.stage_title||''), eventFormat=format(r.event_title||'');
 const eventFormatFinal=confirmedLongEvents.has(Number(r.event_id))?'Lang':eventFormat;
 if(!modern.has(id))modern.set(id,{id,rank:Number(r.national_rank),year,format:stageFormat==='Weitere Bewerbe'||confirmedLongEvents.has(Number(r.event_id))?eventFormatFinal:stageFormat,category:r.category,club:r.club_name||'',members:[],source:'ANNE',source_url:`../index.html#/event/${r.event_id}`});
 const award=modern.get(id);if(r.person_name&&!award.members.some(m=>m.id===r.person_id&&m.name===r.person_name))award.members.push({id:r.person_id,name:r.person_name});
}
medals.push(...modern.values());awards.push(...[...modern.values()].filter(a=>a.rank===1));for(const rows of [awards,medals])rows.sort((a,b)=>b.year-a.year||a.format.localeCompare(b.format,'de')||String(a.category).localeCompare(String(b.category),'de')||a.rank-b.rank);
const identifiers=ctx.runSql("SELECT CAST(person_id AS TEXT) AS person_id, identifier FROM person_identifier WHERE scheme='oefol_id' AND identifier_state IN ('authoritative','independently_confirmed')",[]);
const personIds=new Map();for(const row of identifiers){const identifier=String(row.identifier);if(!personIds.has(row.person_id))personIds.set(row.person_id,[]);if(!personIds.get(row.person_id).includes(identifier))personIds.get(row.person_id).push(identifier);}
const users=JSON.parse(fs.readFileSync(path.join(root,'data/raw/anne/user_index.json'),'utf8')).users;
const evidence=JSON.parse(fs.readFileSync(path.join(root,'site/oefol/meistertafel.json'),'utf8')).awards.map(a=>({year:a.year,club:a.club,names:(a.members||[]).map(m=>m.name)}));
const resolver=createResolver(users,personIds,evidence);
for(const a of medals){a.source_club=a.club;a.club=canonicalClub(a.club);a.members=a.members.map(m=>resolver.resolve(m,a.club,a.id,a.year));}
if(!awards.some(a=>a.year===1972)||!awards.some(a=>a.year>=2013))throw Error('Missing historical or ANNE awards');
if(new Set(medals.map(a=>a.id)).size!==medals.length)throw Error('Duplicate WOLV medal identities');
const out={schema_version:1,generated_at:new Date().toISOString(),scope:'1972–1993 nur allgemeine Langdistanz; 1994–2012 WOLV-Jahreslisten; ab 2013 ANNE/OLResults',awards,medals};
fs.writeFileSync(path.join(root,'site/wolv/meistertitel.json'),JSON.stringify(out));
console.log(`WOLV-Meistertafel: ${awards.length} Titel, davon ${modern.size} ANNE; historische Langlisten ${official.length} Zeilen`);
