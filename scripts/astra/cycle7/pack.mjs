import fs from 'node:fs';
import assert from 'node:assert/strict';
import {event,run} from './model.mjs';
const [raw,dest]=process.argv.slice(2);
const read=n=>fs.readFileSync(new URL(n,import.meta.url),'utf8');
const style=read('../cycle6/viewer.html').split('<style>')[1].split('</style>')[0];
// Deliberately show a contested history, identified by seed in the interface.
const {e,result}=JSON.parse(fs.readFileSync(raw+'/00001.json'));
assert.equal(e.seed,112002);
const tape=Array.from({length:100},(_,t)=>event(e,t));
const mixed=run(e,tape,{mixed:true},true);
assert.deepEqual(mixed.metrics,result.mixed);
const page=read('viewer.html').replace('/*STYLE*/',()=>style)
 .replace('/*CORE*/',()=>read('model.mjs').replaceAll('export ',''))
 .replace('/*DATA*/',()=>JSON.stringify({e,history:mixed.history}));
fs.writeFileSync(dest,page);
