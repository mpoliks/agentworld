import {ids,sum,menus,allocate,bound,draw} from './market.mjs';
// Day zero reserves one route. Inputs are consumed afresh each day.
export function episode(rows,{seed,t=0,c=8,rule='optimal',shock='links',resource='',extra=0,
 served=[],stock=Array(6).fill(0),privateSlots=[],bill=0}){
 const menu=menus(rows,12,shock);
 const caps=stock.map(x=>x+c);
 const edges=menu.map(m=>m.filter(e=>caps[e.j]>0));
 const solo=edges.map((m,i)=>privateSlots[i]?m[0]:null);
 const shared=edges.map((m,i)=>solo[i]?[]:m);
 const a=allocate(rows,shared,caps,rule,seed,t,served,extra);
 const max=bound(shared,a.cap).maximum;
 if(a.count>max||(['optimal','minimum','invest'].includes(rule)&&a.count!==max))throw Error('matching');
 const picks=solo.map((x,i)=>x||a.picks[i]);
 const on=k=>resource===k||resource==='joint';
 const jobs=picks.map(e=>({check:on('compute')||resource==='outage',left:e?.T||0,
   credential:e&&!e.access,paid:0,ready:13,first:13,units:0}));
 const history=[];
 for(let day=0;day<=12;day++){
  let cpu=on('compute')?1:resource==='outage'&&day<=5?0:8;
  let training=on('training')?1:8,lanes=on('lanes')?1:8,registry=on('registry')?1:8;
  const live=[];
  for(const i of a.order){
   const j=jobs[i],e=picks[i];
   if(!e)continue;
   if(j.check){
    if(!day||!cpu)continue;
    cpu--;j.check=false;continue;
   }
   if(j.left&&day&&lanes){
    lanes--;
    if(j.credential&&registry){registry--;j.credential=false;j.paid+=5;j.left--}
    else if(!j.credential&&training){
     training--;j.paid+=(e.R-(e.access?0:5))/(e.T-Number(!e.access));j.left--;
    }
   }
   if(!j.left){j.ready=Math.min(day,j.ready);live.push(i)}
  }
  if(on('inputs'))live.sort((x,y)=>draw(seed,t*20+day+40000,x)-draw(seed,t*20+day+40000,y)).splice(4);
  if(day)for(const i of live){
   jobs[i].units++;jobs[i].first=Math.min(day,jobs[i].first);
  }
  history.push(live);
 }
 const n=rows.length,coord=(a.cost+bill)/n;
 const insured=sum(privateSlots);
 const losses=jobs.map((j,i)=>10*(12-j.units)+j.paid+coord+
  (insured&&bill? (bill-.16)*(Number(privateSlots[i])/insured-1/n):0));
 const avg=f=>sum(jobs.map(f))/n;
 const metrics={I:edges.filter(m=>m.length).length/n,M:(max+solo.filter(Boolean).length)/n,
   reserved:picks.filter(Boolean).length/n,ready:avg(j=>+(j.ready<=12)),time:avg(j=>j.ready),
   first:avg(j=>j.first),output:avg(j=>j.units)/12,miss:avg(j=>10*(12-j.units)),
   rebuilding:avg(j=>j.paid),coord,fees:a.fees/n,loss:sum(losses)/n,worst:Math.max(...losses)};
 if(metrics.ready>metrics.reserved||metrics.reserved>metrics.M||metrics.M>metrics.I)throw Error('ordering');
 return {metrics,edges,picks,jobs,history,losses,a};
}
