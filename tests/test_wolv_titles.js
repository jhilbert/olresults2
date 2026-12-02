"use strict";
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const {execFileSync}=require('node:child_process');
test('historical WOLV long-distance titles agree with the official medal overview',()=>{
 const rows=JSON.parse(execFileSync('python3',['build/extract_wolv_champions.py'],{encoding:'utf8'}));
 assert.equal(rows.filter(r=>r.year===1972).length,2);
 assert.equal(rows.filter(r=>r.year===1981&&r.category==='H 21-')[0].gold.split('\n').length,2);
 assert.equal(rows.some(r=>r.year===1971),false);
 assert.match(rows.filter(r=>r.year===2026&&r.category==='D 19-')[0].note,/keine Wertung/i);
});
test('WOLV champions exporter keeps ANNE and historical source cutover explicit',()=>{
 const source=fs.readFileSync('build/export_wolv_titles.js','utf8');
 assert.match(source,/year<2013/);
 assert.match(source,/fetchRegionalPodiums/);
 assert.match(source,/regional_entry_id/);
});
test('category labels merge spelling variants without collapsing different age bands',()=>{
 const {normalize}=require('../site/wolv/title_categories.js');
 for(const x of ['D-14','D - 14','D14','D bis 14'])assert.equal(normalize(x),'D-14');
 for(const x of ['H45','H 45-','H ab 45'])assert.equal(normalize(x),'H45-');
 assert.equal(normalize('D 13 bis 14'),'D13-14');
 assert.notEqual(normalize('D13-14'),normalize('D-14'));
 assert.notEqual(normalize('H15-18'),normalize('H-18'));
});
