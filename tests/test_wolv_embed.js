"use strict";
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const root=path.resolve(__dirname,'..');
test('WOLV embed uses the shared title data and all three views without site navigation',()=>{
 const page=fs.readFileSync(path.join(root,'site/embed/wolv/index.html'),'utf8');
 const script=fs.readFileSync(path.join(root,'site/wolv/titles.js'),'utf8');
 assert.match(page,/data-title-source-base="\.\.\/\.\.\/wolv\/"/);
 assert.match(script,/sourceBase\}meistertitel\.json/);
 for(const view of ['awards','people','clubs'])assert.match(page,new RegExp(`data-title-view="${view}"`));
 for(const id of ['title-year','title-format','title-category','title-club','title-search','title-results'])assert.match(page,new RegExp(`id="${id}"`));
 assert.doesNotMatch(page,/data-wolv-page|href="\.\.\/index\.html/);
 assert.match(page,/<details class="embed-filter" open>/);
});
