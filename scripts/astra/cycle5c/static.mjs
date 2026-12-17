import fs from 'node:fs';
import assert from 'node:assert/strict';
import {menus,bound,allocate,rules,sum} from './market.mjs';
const [raw,dest,number]=process.argv.slice(2),n=Number(number);
const history=[];
const startBlock=Number(process.argv[5]||0);
const write=fs.openSync(dest+'/blocks.csv','wx');
let buffer='';
const add=x=>{buffer+=x};

add(['seed','case','deadline','capacity','individual','maximum','full','exactGap',...rules.flatMap(r=>[r,r+'Bill',r+'Fees',r+'T',r+'R'])].join(',')+'\n');
for(let h=0;h<n;h++){
 const job=JSON.parse(fs.readFileSync(raw+'/'+String(startBlock+h).padStart(5,'0')+'.json'));
 const {seed}=job.config;
 assert.equal(seed,(raw.endsWith("bench")?100701:101001)+startBlock+h);
 const block={};
 for(const a of job.result){
  const name=a.c.name;
  const groups=Array.from({length:5},(_,t)=>a.probes.slice(8*t,8*t+8));
  if(['rotate','fixed'].includes(name))block[name]=groups;
  for(const deadline of [3,6,12,24]){
   const graphs=groups.map(g=>menus(g,deadline));
   for(const c of [1,2,3,4,8]){
    const cap=Array(6).fill(c),acc=[],served=Array(8).fill(0);
    for(let t=0;t<5;t++){
     const graph=graphs[t],ind=graph.filter(es=>es.length).length;
     const b=bound(graph,cap);
     assert(b.maximum<=ind);
     if(c===8)assert.equal(b.maximum,ind);
     const row=[ind/8,b.maximum/8,+(b.maximum===8),(ind-b.maximum)/8];
     for(const rule of rules){
      const o=allocate(groups[t],graph,cap,rule,seed,t,served);
      if(rule==='optimal'||rule==='minimum')assert.equal(o.count,b.maximum);
      if(rule==='invest')assert.equal(o.count,bound(graph,o.cap).maximum);
      else assert(o.count<=b.maximum);
      if(rule==='minimum')o.picks.forEach((v,i)=>served[i]+=+!!v);
      row.push(o.count/8,o.cost/8,o.fees/8,sum(o.picks.map(x=>x?.T??deadline+1))/8,sum(o.picks.map(x=>x?.R??0))/8);
     }
     row.forEach((x,i)=>acc[i]=(acc[i]||0)+x/5);
    }
    add([seed,name,deadline,c,...acc].join(',')+'\n');
   }
  }
 }
 history.push(block);fs.writeSync(write,buffer);buffer="";
 
}
fs.closeSync(write);
const pooled=[['size','block','case','capacity','isolated','pooled']];
for(const k of [4,16])for(let start=0;start+k<=n;start+=k){
 for(const name of ['fixed','rotate'])for(const c of [1,2,3,4,8]){
  let sep=0,together=0;
  for(let t=0;t<5;t++){
   const groups=history.slice(start,start+k).map(x=>x[name][t]);
   for(const g of groups)sep+=bound(menus(g),Array(6).fill(c)).maximum;
   const people=groups.flat(),graph=menus(people),cap=Array(6).fill(k*c);
   const b=bound(graph,cap);
   assert.equal(allocate(people,graph,cap,'optimal',start,t).count,b.maximum);
   together+=b.maximum;
  }
  assert(together>=sep);
  pooled.push([8*k,(startBlock+start)/k,name,c,sep/(40*k),together/(40*k)]);
 }
}
fs.writeFileSync(dest+'/pool.csv',pooled.map(r=>r.join(',')).join('\n')+'\n',{flag:'wx'});

