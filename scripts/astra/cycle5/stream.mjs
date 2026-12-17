// Adapt only a pinned, trusted local module. Never edit the original file.
import fs from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const raw=fs.readFileSync(new URL('../cycle4/core.mjs',import.meta.url),'utf8');
assert.equal(createHash('sha256').update(raw).digest('hex'),
 'b97dc487a7215cd392026bf36776cfe63fadfb9e15176bd63a9614521fe937ea');
export function address(t,event,i,j){
 if(i<16)return (((t*32+event)*16+i)*16+j);
 const lane=event===2?0:event===3?1:event===10?2:-1;
 if(lane<0||i>511||j>7||t>100000)throw Error('address range');
 return 0x80000000+t*12288+lane*4096+i*8+j;
}
export function engine(n=8,degree=6){
 assert([8,32,128,512].includes(n)&&[3,6].includes(degree));
 let src=raw.replaceAll('export ','').replace('buyers=8','buyers='+n)
  .replace('(((t*32+event)*16+i)*16+j)>>>0','address(t,event,i,j)>>>0')
  .replace('ids(161).map(t=>','t=>').replace('}));\n}\nexport','});\n}\nexport')
  .replace('severity:u(seed,t,6)\n }));','severity:u(seed,t,6)\n });')
  .replaceAll('shocks[0]','initial').replaceAll('shocks[t]','shocks(t)')
  .replaceAll('const links=initial','const initial=shocks(0), links=initial')
  .replace('function riskRun(shocks','function* riskRun(cfg,shocks')
  .replace('function networkRun(shocks','function* networkRun(cfg,shocks')
  .replaceAll('frames.push(','yield (').replaceAll('return frames;','return;')
  .replace('t<=120;t++','t<=cfg.T;t++').replace('t<=160;t++','t<=cfg.T;t++')
  .replace('Math.min(121-t,c.horizon)','cfg.terminal?Math.min(cfg.T+1-t,c.horizon):c.horizon')
  .replace('f.fail<h?', 'f.fail<(typeof h==="function"?h(t):h)?')
  .replace('after=t>=exit','age=cfg.repeat?(t-entry)%160:t-entry, after=age>=exit-entry')
  .replace('const h=t<81','const h=age<60')

  .replace('order:agents.map(i=>[...sellers]', 'order:agents.map(i=>sellers.filter(j=>(j+i)%6<degree)');
 // Hooks only in the network generator. Preserve acquisition and lapse priority.
 src=src.replace('let names=entered?', 'cfg.reset?.(t,links); let names=entered?')
   .replace('const direct=active.find(j=>start.includes(j));\n   let route=',
    'cfg.rank?.(i,active); const direct=active.find(j=>start.includes(j));\n   let route=');
 return Function('address','degree',src+'\nreturn {tape,solve,riskRun,networkRun}')(address,degree);
}
