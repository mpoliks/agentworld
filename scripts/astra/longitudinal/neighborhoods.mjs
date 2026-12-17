// Fixed opportunity control. Nested independent eight-buyer markets.
// Pair with the pooled panel through the first neighborhood only.
import {engine} from './stream.mjs';
import assert from 'node:assert/strict';
const m=engine(),p=m.solve({belief:0});
const pooled=process.argv.includes('--pooled');
console.log('seed,n,early,last,post,w,output,after_sd,zero_turns');
for(let seed=94101;seed<=94108;seed++){
 const w=new Float64Array(320),ref=new Float64Array(320),units=new Float64Array(320);
 for(let group=0;group<64;group++){
  const n=8*(group+1);
  if(pooled&&![8,32,128,512].includes(n))continue;
  if(pooled){w.fill(0);ref.fill(0);units.fill(0)}
  const market=pooled?engine(n):m;
  const tape=market.tape(pooled||group===0?seed:96000+(seed-94101)*64+group);
  const runs=['remove','never'].map(a=>market.networkRun({T:320},tape,p,a));
  for(let t=0;t<320;t++){
   const [a,b]=runs.map(x=>x.next().value);
   for(const r of a.rows){w[t]+=r.w;units[t]+=Number(r.seller!==null)}
   for(const r of b.rows)ref[t]+=r.w;
  }
  if(![8,32,128,512].includes(n))continue;
  const avg=(a,i=0,j=320)=>a.slice(i,j).reduce((x,y)=>x+y,0)/(j-i)/n;
  const diff=(i,j)=>avg(w,i,j)-avg(ref,i,j);
  const sd=Math.sqrt(avg(w.map(x=>x*x/n),120)-avg(w,120)**2);
  assert(Number.isFinite(sd));
  console.log([seed,n,diff(100,120),diff(300,320),diff(100,320),avg(w),avg(units),sd,units.slice(120).filter(x=>!x).length].join(','));
 }
}
