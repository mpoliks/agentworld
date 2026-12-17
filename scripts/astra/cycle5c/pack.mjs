import fs from 'node:fs';
const [raw,dest]=process.argv.slice(2);
const source=name=>fs.readFileSync(new URL(name,import.meta.url),'utf8');
const panel=[];
for(let i=0;i<12;i++){
 const j=JSON.parse(fs.readFileSync(raw+'/'+String(i).padStart(5,'0')+'.json'));
 if(j.config.seed!==99201+i)throw Error('wrong origin');
 panel.push(j.result.map(a=>a.probes.map(r=>({...r,choices:r.choices.map(({j,K,access,principal,T,R,tech,afford})=>({j,K,access,principal,T,R,tech,afford}))}))));
}
const code=['market.mjs','recovery.mjs'].map(x=>source(x).replace(/^import .*$/gm,'').replaceAll('export ','')).join('\n');
fs.writeFileSync(dest,source('viewer.html').replace('/*MODEL*/',()=>code).replace('/*PANEL*/',()=>JSON.stringify(panel)));
