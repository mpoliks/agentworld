import fs from 'node:fs';
const cfg=JSON.parse(process.argv[2]);
const root=process.env.C5C_ROOT;
const dest=root+'/'+cfg.folder+'-'+cfg.start;
const tmp=fs.mkdtempSync(root+'/stage-');
process.argv.splice(2,1,root+'/'+cfg.folder,tmp,String(cfg.length),String(cfg.start));
await import('./static.mjs');
if(fs.existsSync(dest)){
 for(const file of ['blocks.csv','pool.csv'])if(!fs.readFileSync(dest+'/'+file).equals(fs.readFileSync(tmp+'/'+file)))throw Error('Different existing results');
}else fs.renameSync(tmp,dest);
console.log(JSON.stringify({MiB:process.resourceUsage().maxRSS/1024}));
