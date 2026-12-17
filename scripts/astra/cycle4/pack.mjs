import fs from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {arms,networkRun,tape,solve} from './core.mjs';
const [archive,dest]=process.argv.slice(2);
const read=name=>fs.readFileSync(new URL(name,import.meta.url),'utf8');
const data=fs.readFileSync(archive+'/82001.jsonl.gz');
const manifest=JSON.parse(read('../../../outputs/astra/cycle4/holdout/manifest.json'));
assert.equal(createHash('sha256').update(data).digest('hex'),manifest.hashes[82001]);
const selected={};
for(const line of gunzipSync(data).toString().trim().split('\n')){
 const r=JSON.parse(line);
 if(r.arch==='standard'){
  assert.deepEqual(r.frames,networkRun(tape(82001),solve({belief:0}),r.arm));
  selected[r.arm]=r.frames;
 }
}
assert.deepEqual(Object.keys(selected),arms);
const html=read('stage.html').replace('/*MARKET*/',()=>read('core.mjs').replaceAll('export ',''))
 .replace('/*ARCHIVE*/',()=>JSON.stringify(selected));
fs.writeFileSync(dest,html,{flag:'wx'});
console.log('Verified and embedded',arms.length,'recordings');
