import {paths} from '../cycle4/batch.mjs';
let mark=performance.now(),risk,net;
paths(82001,r=>{
 if(r.panel==='risk')risk=performance.now();
 else net=performance.now();
});
console.log(JSON.stringify({risk72:(risk-mark)/1000,network33:(net-risk)/1000}));
