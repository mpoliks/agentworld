import {solve,expected} from './core.mjs';
console.log('h,averse,rule,chosenKeep,chosenNew,w,private,objective,units');
for(let i=0;i<=100;i++) for(const averse of [false,true])for(const rule of ['free','reserve','abandon']){
 const h=i/100,p=solve({belief:h,rule,averse}),a=p.table[120][2][2],b=p.table[120][0][1],e=expected(p,h);
 console.log([h,+averse,rule,a.keep,b.build,e.w,e.cash,e.objective,e.units].join(','));
}
