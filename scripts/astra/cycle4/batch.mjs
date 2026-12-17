import fs from 'node:fs';
import {gzipSync} from 'node:zlib';
import {createHash} from 'node:crypto';
import {execSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {arms,architectures,expected,networkRun,riskRun,solve,tape} from './core.mjs';
const plans=new Map(), predictions=new Map();
export const hazards=[0,.02,.05,.1,.2,.4];
export function strategies(h){
 return {correct:{belief:h},continuity:{belief:0},alarm:{belief:.4},brief:{belief:h,horizon:2},
  medium:{belief:h,horizon:12},patient:{belief:h,discount:.99},impatient:{belief:h,discount:.7},
  cautious:{belief:h,averse:true},optimist:{belief:h,repair:.6,severe:.1},
  pessimist:{belief:h,repair:.08,severe:.9},reserve:{belief:h,rule:'reserve'},abandon:{belief:h,rule:'abandon'}};
}
export function plan(spec){
 const key=JSON.stringify(spec);
 if(!plans.has(key))plans.set(key,solve(spec));
 return plans.get(key);
}
function predict(spec,h){
 const key=JSON.stringify([spec,h]);
 if(!predictions.has(key)){
  const p=plan(spec), c=p.c;
  predictions.set(key,{truth:expected(p,h),subjective:expected(p,c.belief,c.repair,c.severe)});
 }
 return predictions.get(key);
}
export function paths(seed,visit){
 const shocks=tape(seed);
 for(const h of hazards)for(const [kind,spec] of Object.entries(strategies(h))){
  const p=plan(spec);
  visit({panel:'risk',h,kind,config:p.c,...predict(spec,h),frames:riskRun(shocks,p,h),uninterrupted:riskRun(shocks,p,0).map(f=>f.rows.map(r=>r.w))});
 }
 for(const arch of architectures)for(const arm of arms){
  visit({panel:'network',arch,arm,frames:networkRun(shocks,plan({belief:0}),arm,arch)});
 }
}
const digest=buf=>createHash('sha256').update(buf).digest('hex');
export function run(dir,start,n){
 fs.mkdirSync(dir);
 const manifest={commit:execSync('git rev-parse HEAD',{encoding:'utf8'}).trim(),node:process.version,start,n,
 hashes:{},files:{}};
 for(const file of ['core.mjs','batch.mjs','analysis.py']){
  manifest.files[file]=digest(fs.readFileSync(new URL(file,import.meta.url)));
 }
 for(let seed=start;seed<start+n;seed++){
  const lines=[];
  paths(seed,rec=>lines.push(JSON.stringify({seed,...rec})));
  const data=gzipSync(lines.join('\n')+'\n',{level:2});
  fs.writeFileSync(dir+'/'+seed+'.jsonl.gz',data,{flag:'wx'});
  manifest.hashes[seed]=digest(data);
  console.log(seed);
 }
 fs.writeFileSync(dir+'/manifest.json',JSON.stringify(manifest,null,2)+'\n',{flag:'wx'});
}
if(process.argv[1]===fileURLToPath(import.meta.url))run(process.argv[2],81001,8);
