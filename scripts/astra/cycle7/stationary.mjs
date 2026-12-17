// Exact per-economy distribution over uniform assignments at mixed renewals.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {ids,event,run} from './model.mjs';
const [root,dest]=process.argv.slice(2);
const lines=['seed,successfulPermutations,stationary,initial,expected100,observed100,survive100GivenStart,survive10000GivenStart,exitGivenActive,entryGivenInactive,probPermanent,meanSpell'];
for(let i=0;i<192;i++){
 const j=JSON.parse(fs.readFileSync(root+'/'+String(i).padStart(5,'0')+'.json')),e=j.e;
 // Shift the position payoff vectors through all eight offsets. Keep each
 // person's original type. Only the time-zero ballot is read.
 const votes=ids.map(()=>[]);
 const tape=ids.slice(0,5).map((_,t)=>event(e,t));
 for(const k of ids){
  const flows=e.flows.map(row=>ids.map(h=>row[(h+k)%8]));
  const ballot=run({...e,flows},tape,{mixed:true},true).history[0];
  for(const a of ids)votes[a][(a+k)%8]=+ballot.votes[a];
 }
 const dp=Array.from({length:256},()=>Array(9).fill(0));
 dp[0][0]=1;
 for(let mask=0;mask<255;mask++){
  const a=ids.filter(k=>mask&(1<<k)).length;
  for(const k of ids)if(!(mask&(1<<k)))for(let v=0;v<=a;v++)
   dp[mask|(1<<k)][v+votes[a][k]]+=dp[mask][v];
 }
 const sum=x=>x.reduce((a,b)=>a+b,0);
 assert.equal(sum(dp[255]),40320);
 const good=sum(dp[255].slice(5)),f=good/40320,stay=.75**5;
 const initial=+(sum(ids.map(a=>votes[a][a]))>=5);
 assert.equal(initial,j.result.mixed.initial);
 const exit=(1-stay)*(1-f),entry=(1-stay)*f;
 const expected=f+(initial-f)*(1-stay**20)/(20*(1-stay));
 if(f===0||f===1)assert.equal(j.result.mixed.active,f);
 lines.push([e.seed,good,f,initial,expected,j.result.mixed.active,initial?(1-exit)**19:'',initial?(1-exit)**1999:'',exit,entry,+(f===1),exit&&f?1/exit:''].join(','));
}
fs.writeFileSync(dest,lines.join('\n')+'\n');
