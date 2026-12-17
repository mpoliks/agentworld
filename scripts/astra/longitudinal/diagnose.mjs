// Exploratory follow-up. Attribute post-settlement differences and inspect risk windows.
import {engine} from './stream.mjs';
import assert from 'node:assert/strict';
const m=engine(),zero=m.solve({belief:0}),aware=m.solve({belief:.2});
const mean=a=>a.reduce((x,y)=>x+y,0)/a.length;
const results=[];
for(let seed=94101;seed<=94116;seed++){
 const draw=m.tape(seed);
 let time=-1,frame;
 const tape=t=>{if(time!==t){time=t;frame=draw(t)}return frame};
 const cfg={T:10000};
 const net=['remove','never'].map(a=>m.networkRun(cfg,tape,zero,a));
 const risks=[.2,t=>.4*(t-1)/9999,t=>t<9001?0:t===9001?1:.05]
  .map(h=>[aware,zero].map(p=>m.riskRun(cfg,tape,p,h)));
 const terminal=m.riskRun({T:160,terminal:true},tape,aware,.2);
 const people=Array.from({length:8},()=>({total:0,late:0,overlap:0}));
 const windows={};
 function collect(key,a,b){
  const z=windows[key]??={n:0,w:0,links:0,units:0};
  z.n++;
  for(const [field,f] of Object.entries({w:r=>r.w,links:r=>r.end.length,units:r=>Number(r.seller!==null)}))
   z[field]+=mean(a.rows.map(f))-mean(b.rows.map(f));
 }
 for(let t=1;t<=cfg.T;t++){
  const [a,b]=net.map(x=>x.next().value);
  people.forEach((v,i)=>{
   const x=a.rows[i],y=b.rows[i];
   v.total+=x.w-y.w;
   if(t>120){
    assert.equal(x.end.length,2);
    v.late+=x.w-y.w;
    v.overlap=x.end.filter(j=>y.end.includes(j)).length;
    if(v.overlap===2)assert.equal(v.late,0);
   }
  });
  const [[roll],[r,s],[u,v]]=risks.map(pair=>pair.map(x=>x.next().value));
  if(t<=160){
   const f=terminal.next().value;
   if(t>150)collect('terminal10',f,roll);
   if(t===160)collect('terminal1',f,roll);
  }
  collect('rise'+Math.ceil(t/2500),r,s);
  if(t>=8901&&t<=9000)collect('before',u,v);
  if(t===9001)collect('onset',u,v);
  if(t>9000&&t<=9020)collect('shock20',u,v);
  if(t>9000)collect('after',u,v);
 }
 for(const v of Object.values(windows))for(const k of ['w','links','units'])v[k]/=v.n;
 results.push({seed,people,windows});
}
console.log(JSON.stringify(results));
