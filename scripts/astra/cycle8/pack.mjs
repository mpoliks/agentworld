import fs from 'node:fs';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import os from 'node:os';
import path from 'node:path';
const [raw,dest]=process.argv.slice(2);
const source=n=>fs.readFileSync(new URL(n,import.meta.url),'utf8');
const prior=path.join(fs.mkdtempSync(path.join(os.tmpdir(),'c8-')),'prior.html');
execFileSync(process.execPath,[fileURLToPath(new URL('../cycle7/pack.mjs',import.meta.url)),raw,prior]);
const old=fs.readFileSync(prior,'utf8');
const page=source('viewer.html').replace('/*STYLE*/',()=>old.split('<style>')[1].split('</style>')[0])
 .replace('/*CORE*/',()=>source('static.mjs').replaceAll('export ',''))
 .replace('/*PRIOR*/',()=>JSON.stringify(old).replaceAll('<','\\u003c'))
 .replace('/*RESULTS*/',()=>fs.readFileSync(new URL('../../../outputs/astra/cycle8/primary.csv',import.meta.url),'utf8').trim().split('\n').slice(1).map(x=>x.split(',').slice(3,6).join(' ')).map(x=>JSON.stringify(x)).join(','));
fs.writeFileSync(dest,page);
