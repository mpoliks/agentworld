import fs from 'node:fs';
import assert from 'node:assert/strict';
import {panel} from './model.mjs';
const [raw,dest]=process.argv.slice(2);
const read=n=>fs.readFileSync(new URL(n,import.meta.url),'utf8');
const job=JSON.parse(fs.readFileSync(raw+'/00000.json'));
assert.equal(job.origin.seed,107001);
const replay=job.result.majority.records;
assert.deepEqual(panel(job.origin,{rule:'majority'},20,true).records,replay);
const evidence=fs.readFileSync(new URL('../../../outputs/astra/cycle6/primary.csv',import.meta.url),'utf8')
 .trim().split('\n').slice(1).map(x=>x.split(',').slice(1).map(Number));
const data={origin:job.origin,evidence,replay:replay.map(({r,gain,q,served,cash})=>({r,gain,pay:q.pay,served,cash}))};
// Keep frozen CPU code unmodified. Override only live participants' ballots,
// and the dues rule chosen by the audience for a renewal.
const code=read('model.mjs').replaceAll('export ','')
 .replace('const kind=rule===',"const kind=s.scheme|| (rule===")
 .replace("?'benefit':rule;","?'benefit':rule);")
 .replace('let approve=total(votes)',"if(s.live)for(const [i,v] of Object.entries(s.live))votes[i]=v;\n let approve=total(votes)")
 .replace('let members=arr', 'if(s.live&&s.visitors)approve=total(Object.values(s.live))>Object.keys(s.live).length/2;\n let members=arr')
 .replace('return {monitor,admin,avail','return {due,monitor,admin,avail');
assert(code.includes('if(s.live)'));
fs.writeFileSync(dest,read('viewer.html').replace('/*CORE*/',()=>code).replace('/*DATA*/',()=>JSON.stringify(data)));
