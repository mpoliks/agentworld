// Occupancy vectors of the 15 unordered pairs, with exact multinomial weights.
import fs from 'node:fs';
import assert from 'node:assert/strict';
const range=n=>Array.from({length:n},(_,i)=>i);
const bits=x=>x.toString(2).replaceAll('0','').length;
const D=20**6,N=15**8,sets=range(64),pairs=sets.filter(x=>bits(x)===2);
const weight=sets.map(s=>13**bits(s)*7**(6-bits(s)));
const served=pairs.map(p=>sets.filter(s=>s&p));
const hist=new Map(),risk=new Map(),count=new Uint8Array(64);
let mass=0,vectors=0;
function visit(i,left,mult){
 if(!left){
  const pmf=Array(9).fill(0);
  for(const s of sets)pmf[count[s]]+=weight[s];
  const key=pmf.join(','), r=pmf[0]+pmf[1]+pmf[2]+pmf[3];
  hist.set(key,(hist.get(key)||0)+mult);
  risk.set(r,(risk.get(r)||0)+mult);
  mass+=mult;vectors++;return;
 }
 if(i===15)return;
 let choose=1;
 for(let k=0;k<=left;k++){
  if(k)for(const s of served[i])count[s]++;
  visit(i+1,left-k,mult*choose);
  choose=choose*(left-k)/(k+1);
 }
 for(const s of served[i])count[s]-=left;
}
visit(0,8,1);
assert.equal(mass,N);assert.equal(vectors,319770);
const rows=fs.readFileSync('outputs/astra/futures/laws.csv','utf8').trim().split('\n').slice(1)
 .map(x=>x.split(',')).filter(([seed,arm])=>+seed>=97001&&arm==='never');
assert.equal(rows.length,128);
let signed=0n,absolute=0n,exceed=0,all=1;
for(const [seed,arm,...values] of rows){
 const law=values.map(x=>Math.round(+x*D)), base=law.slice(0,4).reduce((a,b)=>a+b);
 assert.equal(law.reduce((a,b)=>a+b),D);
 const matches=hist.get(law.join(','));
 assert(matches>0);all*=1-matches/N;
 for(const [r,w] of risk){
  signed+=BigInt(r-base)*BigInt(w);
  absolute+=BigInt(Math.abs(r-base))*BigInt(w);
  if(Math.abs(r-base)*100>D)exceed+=w;
 }
}
console.log(JSON.stringify({vectors,mass,laws:hist.size,risks:risk.size,
 signed_pp:100*Number(signed)/D/N/128,absolute_pp:100*Number(absolute)/D/N/128,
 expected_exceed:exceed/N,probability_all_change:all},null,2));
