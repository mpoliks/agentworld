import {simulate} from '../cycle5/job.mjs';
console.log(JSON.stringify(simulate(JSON.parse(process.argv[2]))));
