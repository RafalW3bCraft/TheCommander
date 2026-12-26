// Exercise the single-file script offline. This checks handlers, not browser rendering.
import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {runInNewContext} from 'node:vm';
const page=readFileSync(new URL('./index.html',import.meta.url),'utf8');
const script=page.split('<script>')[1].split('</script>')[0];
const fixture=readFileSync(new URL('./october.json',import.meta.url),'utf8').trim();
const logic=readFileSync(new URL('./audit.mjs',import.meta.url),'utf8').replaceAll("export ","").trim();
test('bundled baseline and analyzer are current',()=>{assert.ok(script.includes(fixture));assert.ok(script.includes(logic))});
function run(){
 const nodes={};
 const make=()=>({dataset:{},classList:{toggle(){}},setAttribute(){},append(p){this.last=p},
   replaceChildren(...rows){this.rows=rows}});
 runInNewContext(script,{document:{getElementById:id=>nodes[id]??=make(),createElement:make,
   querySelectorAll:()=>nodes.chart.rows}},{timeout:2000});
 return nodes;
}
test('task selection and missing-evidence drill',()=>{
 const ui=run();
 assert.equal(ui.chart.rows.length,9);
 assert.match(ui.detail.innerHTML,/Disconnected/);
 ui.chart.rows.find(r=>r.dataset.key==='tool').onclick();
 assert.match(ui.detail.innerHTML,/6 recorded calls/);
 ui.example.onclick();assert.match(ui.source.textContent,/Simulation/);
 assert.match(ui.stats.innerHTML,/29 \/ 30/);assert.match(ui.detail.innerHTML,/tool-2 · Missing case/);
 ui.reset.onclick();assert.match(ui.stats.innerHTML,/30 \/ 30/);
});
test('file comparison and malformed JSON recovery',async()=>{
 const ui=run();
 const load=text=>ui.file.onchange({target:{files:[{text:async()=>text,size:text.length}]}});
 await load(fixture);assert.match(ui.source.textContent,/Local comparison/);
 await load('{');assert.match(ui.issue.textContent,/rejected/);
 const r=JSON.parse(fixture);r.scenarios[0].status='<unsafe>';r.scenarios[0].error='secret input';
 await load(JSON.stringify(r));assert.doesNotMatch(ui.detail.innerHTML,/unsafe|secret input/);
 assert.match(ui.detail.innerHTML,/Unexpected run status/);
});
