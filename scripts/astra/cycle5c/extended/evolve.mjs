import {engine} from '../../cycle5/stream.mjs';
import {ids} from '../market.mjs';
const m=engine();
// Same two default 5B policies only. Crisis drills leave ordinary trades intact.
export function* future(seed,arm){
 const draw=m.tape(seed),alt=m.tape(seed+300000);
 for(let age=1001;age<=11000;age++){
  const t=250+age,f=draw(t);
  const rotate=arm.c.strategy==='rotate'&&age%100===1;
  const target=rotate?alt(t):null;
  for(const [i,s] of arm.states.entries()){
   s.money=Math.min(12,s.money+.12);
   if(rotate){
    const l=target.order[i].slice(0,2),cost=5*l.filter(j=>!s.links.includes(j)).length;
    if(cost<=s.money){s.money-=cost;s.links=l}
   }
   const k=s.k;
   const seller=f.order[i].filter(j=>s.links.includes(j)&&f.up.includes(j)).sort((a,b)=>k[b]-k[a])[0];
   for(const j of ids(6)){
    if(j!==seller)k[j]*=.995;
    else{
     const g=.04*(1-k[j]);
     if(s.money>=g/2){s.money-=g/2;k[j]+=g}
    }
   }
  }
  if(age%100===50)yield arm.states.map(({links,k,money},i)=>{
   const primary=links.reduce((a,b)=>k[b]>k[a]?b:a);
   const choices=k.map((K,j)=>{
    const access=links.includes(j);
    let z=access?K:K*.995,T=access?0:1,R=access?0:5;
    while(z<.6-1e-12){const g=.04*(1-z);R+=.25+g/2;z+=g;T++}
    return {j,K,access,T,R,tech:true,principal:j===primary,afford:R<=money+1e-10};
   });
   return {i,age,money,primary,choices};
  });
 }
}
