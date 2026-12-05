"use strict";
const test=require('node:test');
const assert=require('node:assert/strict');
const {canonicalClub,createResolver}=require('../build/wolv_identity.js');
const users=[{oefol_id:42,first_name:'Anna',last_name:'Beispiel',active_memberships:[{club:{name:'Naturfreunde Wien'}}]}];
test('historische Vereine eindeutig zuordnen und WATV getrennt halten',()=>{
 assert.equal(canonicalClub('TVN'),'Naturfreunde Wien');
 assert.equal(canonicalClub('OLC Tyrolia'),'OLC Wienerwald');
 assert.equal(canonicalClub('WAT'),'WAT-OL');
 assert.equal(canonicalClub('WATV'),'WATV');
});
test('historische Namen nur mit eindeutig passendem Verein einer ID zuordnen',()=>{
 const r=createResolver(users,new Map());
 const match=r.resolve({name:'Anna BEISPIEL'},'TVN');
 assert.equal(match.oefol_id,'42');assert.equal(match.display_name,'Anna BEISPIEL');
 assert.equal(match.source_name,'Anna BEISPIEL');
 assert.equal(r.resolve({name:'Anna BEISPIEL'},'WAT-OL').oefol_id,undefined);
});
test('ANNE-ID hat Vorrang, Konflikte werden nicht geraten',()=>{
 const r=createResolver(users,new Map([['7',['42']],['8',['42','99']]]));
 assert.equal(r.resolve({id:'7',name:'Anna Beispiel'},'TVN').person_key,'oefol:42');
 const ambiguous=r.resolve({id:'8',name:'Anna Beispiel'},'TVN');
 assert.equal(ambiguous.oefol_id,undefined);assert.equal(ambiguous.person_key,'anne:8');
});
test('bestätigte Namensvarianten zusammenfassen',()=>{
 const r=createResolver([],new Map());
 assert.equal(r.resolve({name:'Helga KOLB'},'TVN').person_key,r.resolve({name:'Helga KROMP-KOLB'},'TVN').person_key);
});
test('mehrere Personen mit gleichem Namen und Verein nicht zusammenwerfen',()=>{
 const r=createResolver([...users,{...users[0],oefol_id:43}],new Map());
 const a=r.resolve({name:'Anna Beispiel'},'TVN','award1');
 const b=r.resolve({name:'Anna Beispiel'},'TVN','award2');
 assert.equal(a.oefol_id,undefined);assert.notEqual(a.person_key,b.person_key);
});
test('Ferri junior und Ferdinand senior bleiben auch bei historischen Kurzformen getrennt',()=>{
 const people=[{oefol_id:1688,first_name:'Ferri',last_name:'Gassner'},{oefol_id:1687,first_name:'Ferdinand',last_name:'Gassner'}];
 const r=createResolver(people,new Map());
 assert.equal(r.resolve({name:'Ferri jun. GASSNER'},'TVN').person_key,'oefol:1688');
 assert.equal(r.resolve({name:'Ferry j. GASSNER'},'TVN').person_key,'oefol:1688');
 assert.equal(r.resolve({name:'Ferry sen. GASSNER'},'TVN').person_key,'oefol:1687');
 assert.equal(r.resolve({name:'Ferri jun. GASSNER'},'WAT-OL').oefol_id,undefined);
});
test('bestätigte historische Schreibweisen und zeitnahe Vereinsbelege',()=>{
 const people=[{oefol_id:1686,first_name:'Anika',last_name:'Gassner'},{...users[0],active_memberships:[]}];
 const r=createResolver(people,new Map(),[{year:2009,club:'NF Wien',names:['Anna Beispiel']}]);
 assert.equal(r.resolve({name:'Annika GASSNER'},'TVN','a',2009).oefol_id,'1686');
 assert.equal(r.resolve({name:'Anna Beispiel'},'TVN','a',2009).oefol_id,'42');
 assert.equal(r.resolve({name:'Anna Beispiel'},'TVN','a',1990).oefol_id,undefined);
});
