import {readFileSync} from 'node:fs';
import {audit,compare} from './audit.mjs';
const [source,baseline]=process.argv.slice(2);
function load(path){
  const raw=readFileSync(path);
  if(raw.length>2_000_000)throw Error("File too large");
  return audit(JSON.parse(raw.toString('utf8')));
}
try{
  if(!source) throw Error('Expected a report');
  const a=load(source), b=baseline?load(baseline):null;
  if(b&&!b.ok)throw Error('Baseline is inconsistent');
  const {rows,...metrics}=a;
  console.log(JSON.stringify({...metrics,failedChecks:rows.filter(r=>!r.ok).map(r=>[r.id,r.problems]),
    comparison:b?compare(b,a):undefined},null,2));
  if(!a.ok)process.exitCode=1;
}catch{console.error('Invalid input. Usage: node check.mjs report.json [baseline.json]');process.exitCode=2}
