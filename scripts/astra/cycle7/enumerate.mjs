// Independent full permutation count. Reuse the type addresses, compute
// forecasts by forward probability recursion instead of geometric sums.
import fs from 'node:fs';
import assert from 'node:assert/strict';
const [raw,file]=process.argv.slice(2);
const table=fs.readFileSync(file,'utf8').trim().split('\n').slice(1);
assert.equal(table.length,192);
const perms=[];
function visit(prefix,mask){
 if(mask===255)perms.push(prefix);
 else for(let j=0;j<8;j++)if(!(mask&(1<<j)))visit([...prefix,j],mask|(1<<j));
}
visit([],0);assert.equal(perms.length,40320);
for(const [i,row] of table.entries()){
 const {seed,route}=JSON.parse(fs.readFileSync(raw+'/'+String(i).padStart(5,'0')+'.json')).e;
 const loss=route.map(j=>Math.max(0,1-2/route.filter(v=>v===j).length));
 const d=Math.round(loss.reduce((x,y)=>x+y));
 const votes=route.map((_,person)=>{
  function type(k){
   let x=Math.imul(seed,0x85ebca6b)^0x27d4eb2d^Math.imul(person+1,0x9e3779b9)^Math.imul(k,0x165667b1);
   x=Math.imul(x^(x>>>16),0x7feb352d);x=Math.imul(x^(x>>>15),0x846ca68b);
   return ((x^(x>>>16))>>>0)/2**32;
  }
  const p=.25*(.25+1.5*type(5)),h=type(6)<.5?2:5,b=type(7)<.5?.7:.98;
  const u=type(8)<.5?x=>-Math.exp(-.012*x):x=>x;
  return loss.map(q=>{
   let advantage=0;
   for(let t=0;t<h;t++){
    const saved=d?q/d:0;
    const insured=(1-q)*u(103.5)+saved*u(103.5)+(q-saved)*u(-4.5);
    const bare=(1-q)*u(108)+q*u(0);
    advantage+=b**t*(insured-bare);
    q=(1-p)*q+p*d/8;
   }
   return +(advantage>=-1e-10);
  });
 });
 let count=0;
 for(const perm of perms){
  let y=0;
  for(let k=0;k<8;k++)y+=votes[k][perm[k]];
  count+=+(y>=5);
 }
 assert.equal(count,+row.split(',')[1]);
}
console.log('All 7,741,440 assignments checked');
