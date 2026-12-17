import {engine} from './stream.mjs';
import assert from 'node:assert/strict';
import fs from 'node:fs';
const cfg=JSON.parse(process.argv[2]);
const {T,seed,n=8,degree=6,entry=21,exit=101,arm='remove',risk='',belief=0,terminal=false}=cfg;
assert(Number.isInteger(T)&&T<=100000&&T>=160&&entry<exit);
const m=engine(n,degree), raw=m.tape(seed);
let last=-1,frame;
const tape=t=>{if(last!==t){last=t;frame=raw(t)}return frame};
const pol=m.solve({belief});
let pair;
if(risk){
 assert(n===8&&degree===6);
 const hazard=risk==='rise'?t=>.4*(t-1)/(T-1):risk==='surprise'?t=>t<exit?0:t===exit?1:.05:.2;
 pair=[pol,m.solve({belief:0})].map(p=>m.riskRun(cfg,tape,p,hazard));
}else pair=[arm,'never'].map(a=>m.networkRun(cfg,tape,pol,a,'standard',entry,exit));
const zeros=()=>Array(n).fill(0);
let totals=zeros(),closing=zeros(),tail=zeros(),late=zeros();
let early=0,post=0,base=0,linkGap=0,earlyLinks=0,lastBase=0,lastGap=0,avg=0;
let mismatch=0,settled=0,switches=0,repeatCost=0,repeatN=0,finish=0,mid=0;
let worst=Infinity,run=0,longest=0,blackouts=0,rec=0,good=false,failed=0,down=0;
let prevDown=false,episode=0,maxDown=0,blocks=0,preLinks=0,prev;
let moments=[0,0,0,0,0],count=0,batch=0,batches=0,b2=0,b1=0;
let totalOutput=0,totalW=0,postN=0,windows=[],loss=0;
const start=risk?1:exit, length=T-start+1;
for(let t=1;t<=T;t++){
 const [a,b]=pair.map(x=>x.next().value);
 if(cfg.record)fs.appendFileSync(cfg.record,JSON.stringify([a,b])+'\n');
 let wa=0,wb=0,units=0,la=0,lb=0;
 for(let i=0;i<n;i++){
  const x=a.rows[i],y=b.rows[i],gap=x.w-y.w;
  wa+=x.w;wb+=y.w;units+=+(x.seller!==null);la+=x.end.length;lb+=y.end.length;
  if(t===T&&x.end.some(j=>!y.end.includes(j)))mismatch++;
  if(t>start+20&&(x.start.length!==x.end.length||x.start.some(j=>!x.end.includes(j))))switches++;
  totals[i]+=gap;
  if(t>=start){late[i]+=gap}
  if(t>T-10)closing[i]+=gap;
  else if(t>T-20)tail[i]+=gap;
 }
 wa/=n;wb/=n;la/=n;lb/=n;
 const diff=wa-wb;
 totalOutput+=units/n;totalW+=wa;
 if(t>=start&&!settled&&la===2)settled=t-start+1;
 if(t>T-10)finish+=wa/10;
 if(t>T-30&&t<=T-20)mid+=wa/10;
 if(cfg.repeat&&t>=exit&&(t-exit)%160<20){repeatCost+=diff;repeatN++}
 if(t===exit-1)preLinks=la;
 if(t>=start){
  post+=diff;base+=wb;linkGap+=la-lb;postN++;
  if(t<start+20){early+=diff;earlyLinks+=la-lb}
  if(t>T-20){lastBase+=wb;lastGap+=diff}
  if(!units){blackouts++;longest=Math.max(longest,++run)}else run=0;
  if(a.e){if(!prevDown)failed++;down++;maxDown=Math.max(maxDown,++episode)}else episode=0;
  prevDown=!!a.e;
  avg+=wb;loss+=diff;
  if(postN%20===0){
   const ok=loss>=-.05*avg;
   if(!rec&&ok&&good)rec=postN;
   good=ok;worst=Math.min(worst,loss/20);
   if(blocks<5||postN>length-60||[200,500,1000,5000,10000,50000].includes(postN))
    windows.push([postN,loss/20,avg/20,la]);
   blocks++;avg=loss=0;
  }
  // Estimate serial dependence within the second half of a fixed regime.
  if(postN>Math.floor(length/2)){
   count++;batch+=wa;
   if(prev!==undefined){
    moments[0]+=prev;moments[1]+=wa;moments[2]+=prev*prev;moments[3]+=wa*wa;moments[4]+=prev*wa;
   }
   prev=wa;
   if(count%50===0){batches++;b1+=batch/50;b2+=(batch/50)**2;batch=0}
  }
 }
 if(t%5000===0)console.error('turn',t);
}
const [a,b,c,d,e]=moments,k=count-1,v=c-a*a/k;
const rho=(e-a*b/k)/Math.sqrt(v*(d-b*b/k));
const ess=batches>=10?batches*v/(k-1)/((b2-b1*b1/batches)/(batches-1)):null;
const result={MiB:process.resourceUsage().maxRSS/1024,...cfg,n,degree,arm,entry,exit,belief,terminal,risk,
 mismatch,settled,switches,repeatCost:repeatCost/(repeatN||1),finish,mid,
 w:totalW/T,output:totalOutput/T,preLinks,early:early/20,earlyLinks:earlyLinks/20,
 post:post/postN,base:base/postN,links:linkGap/postN,last:lastGap/20,lastBase:lastBase/20,
 worst,blackouts,longest,rec,failed,maxDown,down,rho,ess,count,
 losers:totals.filter(x=>x<0).length,persistent:totals.filter((x,i)=>x<0&&tail[i]<0&&closing[i]<0).length,
 postLosers:late.filter(x=>x<0).length,totals,windows};
console.log(JSON.stringify(result));
