import {createHash} from 'node:crypto';
import {mkdirSync,writeFileSync,readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {engine} from '../longitudinal/stream.mjs';

const range=n=>Array.from({length:n},(_,i)=>i);
const sum=x=>x.reduce((a,b)=>a+b,0);
const bits=x=>x.toString(2).replaceAll('0','').length;
const close=(x,y)=>assert(Math.abs(x-y)<1e-10);
const buyers=range(8),states=range(64),m=engine(),policy=m.solve({belief:0});
const weight=states.map(x=>.65**bits(x)*.35**(6-bits(x)));
const mask=links=>sum(links.map(j=>1<<j));
const variation=(a,b)=>sum(a.map((x,i)=>Math.abs(x-b[i])))/2;
function law(links){
 assert(links.length===8&&links.every(x=>bits(x)===2));
 const pmf=Array(9).fill(0);
 const delivered=states.map(s=>links.map(x=>Number(!!(s&x))));
 const count=delivered.map(sum);
 count.forEach((v,j)=>pmf[v]+=weight[j]);
 const sd=Math.sqrt(sum(pmf.map((p,i)=>p*(1.5*i-2-8.53)**2)));
 const union=bits(links.reduce((a,b)=>a|b));
 close(pmf[0],.35**union);
 close(sum(pmf),1);
 buyers.forEach(i=>close(sum(weight.map((p,s)=>p*delivered[s][i])),.8775));
 const pairs=buyers.flatMap(i=>buyers.slice(i+1).map(j=>bits(links[i]&links[j])));
 return {pmf,count,delivered,tail:sum(pmf.slice(0,4)),sd,union,pairs};
}
const same=law(buyers.map(()=>3));
close(same.tail,.1225);
const spread=[3,12,48,3,12,48,3,12];
close(variation(law(spread).pmf,law(spread.map(x=>(x>>1)|((x&1)<<5))).pmf),0);
assert(law(spread).sd<same.sd);
const prior=readFileSync('outputs/astra/cycle4b/overlap.csv','utf8').trim().split('\n').slice(1);
const overlap=new Map(prior.map(row=>{const [seed,i,,,r]=row.split(',');return [seed+'/'+i,+r]}));
function project(seed,networks){
 const [a,b,c]=networks.map(law);
 close(variation(a.pmf,a.pmf),0);
 const losses=Array(8).fill(0),ties=Array(8).fill(0);
 let incidents=0,avg=0,stopA=0,stopB=0;
 for(let f=0;f<512;f++){
  const bytes=createHash('shake256',{outputLength:2400}).update((process.argv[3] || 'N4/futures/')+seed+'/'+f).digest();
  const gap=Array(8).fill(0);
  for(let t=0;t<100;t++){
   let x=0;
   for(let j=0;j<6;j++)if(bytes.readUInt32LE(4*(6*t+j))<.65*2**32)x|=1<<j;
   incidents+=Number(a.count[x]<4)-Number(b.count[x]<4);
   stopA+=Number(a.count[x]===0);stopB+=Number(b.count[x]===0);
   for(let i=0;i<8;i++)gap[i]+=a.delivered[x][i]-b.delivered[x][i];
  }
  avg+=1.5*sum(gap);
  for(const i of buyers){losses[i]+=Number(gap[i]<0);ties[i]+=Number(!gap[i])}
 }
 const people=buyers.map(i=>{
  const r=bits(networks[0][i]&networks[1][i]);
  if(seed<97000)assert.equal(r,overlap.get(seed+'/'+i));
  if(r===2)assert.equal(ties[i],512);
  return [seed,i,r,losses[i],ties[i],512-losses[i]-ties[i]];
 });
 const changed=sum(a.pairs.map((x,i)=>Number(x!==b.pairs[i])));
 const record=[seed,a.tail,b.tail,c.tail,a.pmf[0],b.pmf[0],c.pmf[0],a.sd,b.sd,c.sd,
   variation(a.pmf,b.pmf),variation(c.pmf,b.pmf),changed,a.union,b.union,
   incidents/51200,avg/51200,stopA/51200,stopB/51200];
 return {record,people,counts:[a,b,c].map((x,i)=>[seed,['remove','never','redraw'][i],...x.pmf])};
}
const target=process.argv[2];
mkdirSync(target);
const result=[],individual=[],counts=[];
for(const seed of [...range(16).map(i=>94101+i),...range(128).map(i=>97001+i)]){
 const tape=m.tape(seed);
 const nets=['remove','never'].map(arm=>{
  const exhaustive=t=>{
   const f=tape(t);
   if(t>160)f.up=range(6).filter(j=>(t-161)&(1<<j));
   return f;
  };
  const gen=m.networkRun({T:224},exhaustive,policy,arm);
  let snapshot;
  for(const frame of gen){
   const links=frame.rows.map(r=>mask(r.end));
   if(frame.t===100&&arm==='remove')assert.equal(sum(links),0);
   if(frame.t===160)snapshot=links;
   if(frame.t>160){
    assert.deepEqual(links,snapshot);
    const up=mask(frame.up);
    for(const i of buyers)assert.equal(frame.rows[i].w,(up&snapshot[i])?10:-2);
   }
  }
  return snapshot;
 });
 // Independent random pairs with the original initial distribution.
 nets.push(m.tape(seed+100000)(0).order.map(o=>mask(o.slice(0,2))));
 const v=project(seed,nets);
 result.push(v.record);individual.push(...v.people);counts.push(...v.counts);
}
function save(name,head,rows){
 writeFileSync(target+'/'+name+'.csv',head+'\n'+rows.map(row=>row.join(',')).join('\n')+'\n',{flag:'wx'});
}
save('origins','seed,tail,base,redraw,stop,baseStop,redrawStop,sd,baseSD,redrawSD,tv,redrawTV,pairs,union,baseUnion,mcTailGap,mcWGap,mcStop,mcBaseStop',result);
save('buyers','seed,buyer,overlap,loss,tie,gain',individual);
save('laws','seed,arm,'+range(9).join(','),counts);
console.log('PASS',result.length,'paired origins, original contacts checked by overlap, frozen transitions and exact marginals verified');
