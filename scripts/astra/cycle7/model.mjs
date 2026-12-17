export const ids=Array.from({length:8},(_,i)=>i);
const sum=x=>x.reduce((a,b)=>a+b,0),mean=x=>sum(x)/x.length;
const rnd=(s,t,k,i)=>{
 let x=(Math.imul(s,0x85ebca6b)^Math.imul(t+1,0x27d4eb2d)^Math.imul(i+1,0x9e3779b9)^Math.imul(k,0x165667b1))>>>0;
 x=Math.imul(x^(x>>>16),0x7feb352d);x=Math.imul(x^(x>>>15),0x846ca68b);
 return ((x^(x>>>16))>>>0)/4294967296;
};
export function economy(seed,route){
 const risk=route.map(j=>Math.max(0,1-2/route.filter(x=>x===j).length));
 const D=Math.round(sum(risk)),groups=[ids.filter(i=>!risk[i]),ids.filter(i=>risk[i])];
 const flows=[0,.012].map(a=>risk.map(q=>{
  const r=D?q/D:0;
  if(!a)return 108*r-4.5;
  const u=x=>-Math.exp(-a*x);
  return (1-q+r)*u(103.5)+(q-r)*u(-4.5)-(1-q)*u(108)-q*u(0);
 }));
 return {seed,route,risk,D,groups,flows};
}
const geom=(x,h)=>x===1?h:(1-x**h)/(1-x);
export function values(e,p,H,b=1,averse=false,kind='reset',freq=1,phase=0){
 const v=e.flows[+averse],m=mean(v);
 if(kind==='reset'&&freq===1){
  const w=geom((1-p)*b,H)/geom(b,H);
  return v.map(x=>m+(x-m)*w);
 }
 if(!Number.isFinite(H))throw Error('finite horizon required');
 let x=[...v];
 for(let h=H-2;h>=0;h--){
  let y=x;
  if((phase+h+1)%freq===0){
   if(kind==='cycle')y=ids.map(i=>x[(i+1)%8]);
   else if(kind==='swap'&&e.groups.every(g=>g.length)){
    const a=e.groups.map(g=>mean(g.map(i=>x[i])));
    y=ids.map(i=>{const k=+!!e.risk[i];return x[i]+p/e.groups[k].length*(a[1-k]-x[i])});
   }else if(kind==='reset'){const z=mean(x);y=x.map(w=>w+p*(z-w))}
  }
  x=v.map((w,i)=>w+b*y[i]);
 }
 return x.map(w=>w/geom(b,H));
}
export function event(e,t){
 const order=k=>[...ids].sort((a,b)=>rnd(e.seed,t,k,a)-rnd(e.seed,t,k,b));
 const slots=Array(6).fill(2),lost=ids.map(()=>false);
 for(const i of order(1))lost[i]=slots[e.route[i]]--<=0;
 return {lost,win:order(2).find(i=>lost[i]),permutation:order(3),notice:rnd(e.seed,t,4,0)};
}
export function move(e,old,shock,p,kind){
 if(kind==='cycle')return old.map(x=>(x+1)%8);
 if(shock.notice>=p)return old;
 if(kind==='swap'){
  const [a,b]=e.groups.map(g=>shock.permutation.find(j=>g.includes(j)));
  if(a===undefined||b===undefined)return old;
  return old.map(j=>j===a?b:j===b?a:j);
 }
 return old.map(j=>shock.permutation[j]);
}
export const yes=v=>v>=-1e-10;
export function run(e,tape,opt={},capture=false){
 const {L=5,p=.25,b=1,kind='reset',freq=1,learn=false,stop=false,mixed=false,forever=false}=opt;
 const n=tape.length,term=forever?n:L;
 const cache=new Map(),history=[],net=ids.map(()=>0);
 let pos=[...ids],last,prior,active=false,ever=false,firstFail=n,notices=0,opps=0;
 let approvals=0,activeDays=0,up=0,down=0,leave=0,join=0,flip=0,returns=0,falls=0;
 let initial=0,initialYes=0,late=0,early=0,post=0,pre=0,postYes=0;
 for(let t=0;t<n;t++){
  const shock=tape[t],actual=stop&&t>=n/2?0:p;
  if(t&&t%freq===0){
   pos=move(e,pos,shock,actual,kind);opps++;notices+=+(shock.notice<actual);
  }
  if(t%term===0){
   const belief=learn?(1+notices)/(4+opps):opt.belief??actual;
   const votes=pos.map((j,i)=>{
    const type=k=>rnd(e.seed,0,k,i);
    const vary=k=>mixed||opt.vary===k;
    const perceived=vary('belief')?Math.min(1,belief*(.25+1.5*type(5))):belief;
    const H=forever?Infinity:Math.min(L,vary('horizon')?(type(6)<.5?2:L):opt.H??L);
    const disc=vary('discount')?(type(7)<.5?.7:.98):b;
    const av=vary('risk')?type(8)<.5:!!opt.averse;
    const key=((mixed||opt.vary)?i:0)+':'+(t%freq)+':'+perceived;
    let v=cache.get(key);
    if(!v){v=values(e,perceived,H,disc,av,kind,freq,t%freq);if(!learn)cache.set(key,v)}
    return yes(v[j]);
   });
   const now=sum(votes)>=5;
   if(!t){initial=+now;initialYes=mean(votes)}
   if(last){
    for(const i of ids){
     const x=e.risk[prior[i]],y=e.risk[pos[i]];
     if(x&&!y){up++;leave+=+(last[i]&&!votes[i])}
     if(!x&&y){down++;join+=+(!last[i]&&votes[i])}
     flip+=+(votes[i]!==last[i]);
    }
    if(active&&!now)falls++;
    if(ever&&!active&&now)returns++;
   }
   if(!now&&firstFail===n)firstFail=t;
   active=now;ever||=active;last=votes;prior=pos;approvals+=mean(votes);
   if(capture)history.push({t,pos:[...pos],votes,active,belief});
  }
  if(t<n/2)pre+=+active;
  else{post+=+active;postYes+=mean(last)}
  if(t<n/10)early+=+active;
  if(t>=n*.9)late+=+active;
  if(active){
   activeDays++;
   for(const i of ids)net[i]+=(pos[i]===shock.win?108:0)-4.5;
  }
 }
 if(Math.abs(sum(net)-activeDays*(e.D?72:-36))>1e-6)throw Error('resource identity');
 const ballots=n/term;
 return {metrics:{initial,initialYes,support:approvals/ballots,active:activeDays/n,ever:+ever,
  last:+active,continuous:+(firstFail===n),firstFail,falls,returns,up,down,leave,join,
  turnover:flip/8/Math.max(1,ballots-1),early:early*10/n,late:late*10/n,pre:pre*2/n,
  post:post*2/n,postYes:postYes*2/n,net:mean(net)/n,worst:Math.min(...net)/n,
  hurt:net.filter(x=>x<0).length/8},history};
}
