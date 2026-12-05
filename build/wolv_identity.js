"use strict";
// Presentation-only identities. Never modify WOLV source cells or ANNE results.
const titles=require('../site/oefol/titles.js');
const key=s=>String(s||'').trim().replace(/\s+/g,' ').normalize('NFC').toLocaleLowerCase('de-AT');
const clubAliases={
 'nf wien':'Naturfreunde Wien','tvn':'Naturfreunde Wien','tvn wien':'Naturfreunde Wien',
 'wat':'WAT-OL','wat ol':'WAT-OL','wat-ol':'WAT-OL',
 'olc':'OLC Wienerwald','olc wien':'OLC Wienerwald','oc wienerwald':'OLC Wienerwald','wienerwald':'OLC Wienerwald','olc-tyrolia-wienerwald':'OLC Wienerwald','olc tyrolia ww':'OLC Wienerwald','olc tyrolia':'OLC Wienerwald','olc wienerw.':'OLC Wienerwald','olc wienerw':'OLC Wienerwald','olc wwald':'OLC Wienerwald','olv wienerwald':'OLC Wienerwald',
 'olg ströck':'OLG Ströck Wien','olt transdan.':'OLT Transdanubien','olt transdan':'OLT Transdanubien',
 'svd':'SV Donaustadt','usc theres.':'USC Theresianum','sc theresianum':'USC Theresianum','atv gerst':'ATV Gersthof',
};
function canonicalClub(name){return clubAliases[key(name)]||String(name||'').trim();}
function knownIdentity(name){const id=titles.personKey({name,source_row:''});return id.startsWith('confirmed:')?id:null;}
function identityLabel(name){
 const award={id:'one',title_type:'ÖM',club:'',members:[{name,source_row:''}]};
 return titles.aggregate([award],'people',()=>'', '')[0]?.name||name;
}
// Name variants are scoped to a club and a specific ÖFOL identity.  In
// particular Ferri junior and Ferdinand senior must never share a key.
const confirmedWolvAliases={
 'ferri jun. gassner': '1688', 'ferri jun gassner': '1688',
 'ferry jun. gassner': '1688', 'ferry j. gassner': '1688',
 'ferry sen. gassner': '1687', 'annika gassner': '1686',
 'nick dytlewski': '2154', 'willi tiefenböck': '2153',
 'annaliese bonek': '1660', 'claudia bonel': '1661',
 'julia dal bianco': '1679',
};
const confirmedOtherClubs={
 'wat-ol|franz glaner':'2314','wat-ol|franzi glaner':'2314',
 'wat-ol|wolfi siegert':'2596',
 'wat-ol|brigitte gschöpf':'1817','wat-ol|brie gschöpf':'1817',
 'wat-ol|sabine wareyka':'8519',
 'olc wienerwald|wolfgang waldhäusl':'1206',
 'olc wienerwald|werner burmann':'1127','öwsc|werner burmann':'1127',
 'olc wienerwald|elisabeth knapp':'1093','öwsc|elisabeth nagy':'1093',
};
function createResolver(users, personIds, evidence=[]){
 const nameFold=s=>key(s).normalize('NFD').replace(/[\u0300-\u036f]/g,'');
 const byName=new Map(), byFoldedName=new Map(), byAlias=new Map(), byId=new Map(users.map(u=>[String(u.oefol_id),u]));
 for(const u of users){if(!u.first_name||!u.last_name)continue;const full=`${u.first_name} ${u.last_name}`;
  for(const [map,k] of [[byName,key(full)],[byFoldedName,nameFold(full)],[byAlias,knownIdentity(full)]]){if(!k)continue;if(!map.has(k))map.set(k,[]);map.get(k).push(u);}}
 function display(u){return `${u.first_name} ${u.last_name.toLocaleUpperCase('de-AT')}`;}
 function resolve(member,club,awardId='',year=null){
  const raw=String(member.name||'').trim(), alias=knownIdentity(raw), direct=personIds.get(String(member.id||''));
  let matches=[];
  let basis='';
  const confirmed=(canonicalClub(club)==='Naturfreunde Wien'&&confirmedWolvAliases[key(raw)])||confirmedOtherClubs[`${key(canonicalClub(club))}|${key(raw)}`]||alias?.match(/^confirmed:(\d+)$/)?.[1];
  const confirmedBurmann=key(raw)==='werner burmann'&&canonicalClub(club)==='OLC Wienerwald'&&String(member.id)==='1127'&&direct?.length===2&&direct.includes('1127')&&direct.includes('8710');
  if(confirmedBurmann&&byId.has('1127')){matches=[byId.get('1127')];basis='Bestätigte Identität; ÖFOL-IDs 1127 und 8710';}
  else if(direct && direct.length===1 && byId.has(direct[0])) {matches=[byId.get(direct[0])];basis='ANNE-Identifikator';}
  else if((!member.id||(!direct&&String(member.id).startsWith('-')))&&confirmed&&byId.has(confirmed)){matches=[byId.get(confirmed)];basis='Bestätigte Namensvariante und ÖFOL-ID';}
  else if(!member.id){
   const candidates=(alias?byAlias.get(alias):(byName.get(key(raw))||byFoldedName.get(nameFold(raw))))||[];
   matches=candidates.filter(u=>(u.active_memberships||[]).some(m=>canonicalClub(m.club?.name)===canonicalClub(club)));
   if(matches.length)basis='Eindeutiger Registername und Verein';
   if(!matches.length&&year&&candidates.length===1&&evidence.some(e=>Math.abs(e.year-year)<=1&&canonicalClub(e.club)===canonicalClub(club)&&e.names.some(n=>nameFold(n)===nameFold(raw)))){
    matches=candidates;basis='ÖFOL-Meistertafel: gleicher Name und Verein im selben oder benachbarten Jahr';
   }
  }
  const ids=[...new Set(matches.map(u=>String(u.oefol_id)))];
  const user=ids.length===1?byId.get(ids[0]):null;
  const label=alias?identityLabel(user?`${user.first_name} ${user.last_name}`:raw):(user?display(user):raw);
  // Identical names in the same club are not proof of identity if the
  // registry contains multiple matching people. Keep those awards separate.
  const ambiguous=ids.length>1;
  const personKey=alias||(user?`oefol:${user.oefol_id}`:member.id?`anne:${member.id}`:`unresolved:${key(raw)}|${key(canonicalClub(club))}${ambiguous?`|${awardId}`:''}`);
  return {...member,source_name:raw,display_name:label,person_key:personKey,
   ...(confirmedBurmann?{oefol_ids:['1127','8710']}:{}),
   ...(user?{oefol_id:String(user.oefol_id),identity_basis:basis}:
     {identity_basis:alias?'Bestätigte Namensvariante':'Identität nicht eindeutig zugeordnet'})};
 }
 return {resolve};
}
module.exports={canonicalClub,createResolver,knownIdentity};
