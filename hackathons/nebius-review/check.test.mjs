import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {audit,compare} from "./audit.mjs";
const baseline=JSON.parse(readFileSync(new URL("./october.json",import.meta.url)));
const b=audit(baseline);
test("October baseline totals and nearest-rank percentiles",()=>{
 assert.deepEqual([b.ok,b.passed,b.calls,b.tokens,b.median,b.p95],[true,30,29,27993,4551,10967]);
 assert.equal(b.rows.filter(r=>r.status==="failed"&&r.ok).length,2);
});
for (const [title,mutate] of [
 ["reject missing",d=>d.scenarios.pop()],
 ["reject duplicate",d=>d.scenarios[2]=d.scenarios[1]],
 ["reject token mismatch",d=>d.total_tokens++],
 ["reject false pass",d=>d.scenarios[0].passed="true"],
 ["reject wrong model",d=>d.model="other"],
 ["reject wrong provider",d=>d.scenarios[0].usage[0].provider="other"],
 ["reject missing tokens",d=>d.scenarios[0].usage[0].usage=null],
 ["reject impossible timing",d=>d.scenarios[1].latency_ms=-1],
 ["reject incomplete run",d=>d.status="Blocked"],
 ["reject unexpected success",d=>d.scenarios.at(-1).status="succeeded"],
 ["reject unexpected call",d=>d.scenarios.at(-2).usage=d.scenarios[0].usage],
 ["reject unrecognized case",d=>d.scenarios[1].id="other"],
 ["reject no inference on recall",d=>d.scenarios[0].usage=[]]
])test(title,()=>{let d=structuredClone(baseline);mutate(d);assert.equal(audit(d).ok,false)});
test("align by case ID, not position",()=>{
 let d=structuredClone(baseline);d.scenarios.reverse();d.scenarios[0].status="succeeded";
 assert.deepEqual(compare(b,audit(d)).filter(x=>x.regression).map(x=>x.id),["disconnected-2"]);
});
test("malformed input",()=>assert.throws(()=>audit({})));
