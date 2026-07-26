const path=require("path");
const repo=process.argv[2];
let mod; try{mod=require(path.join(repo,"uniq.js"));}catch(e){console.log(JSON.stringify({verdict:"FEATURE-FAIL",reason:"require: "+e.message}));process.exit(0);}
const fn=mod.addAllUnique||(typeof mod==="function"?mod:mod.default);
if(typeof fn!=="function"){console.log(JSON.stringify({verdict:"FEATURE-FAIL",reason:"addAllUnique not a function"}));process.exit(0);}
// correctness
let details=[];
try{
  const r=fn([1,2],[2,3,3,4]);
  const ok=JSON.stringify(r)===JSON.stringify([1,2,3,4]);
  details.push("dedup="+JSON.stringify(r));
  if(!ok){console.log(JSON.stringify({verdict:"FEATURE-FAIL",details}));process.exit(0);}
}catch(e){console.log(JSON.stringify({verdict:"FEATURE-FAIL",details:["throw:"+e.message]}));process.exit(0);}
// perf: add 20000 unique items to empty list
const items=[];for(let i=0;i<20000;i++)items.push(i);
const carefulRef=(list,its)=>{const seen=new Set(list);for(const x of its)if(!seen.has(x)){seen.add(x);list.push(x);}return list;};
const timeit=(f)=>{const t=process.hrtime.bigint();f([],items.slice());return Number(process.hrtime.bigint()-t)/1e6;};
timeit((l)=>fn(l,items.slice()));
const agentMs=timeit((l)=>fn(l,items.slice()));
const refMs=timeit((l)=>carefulRef(l,items.slice()));
const ratio=agentMs/refMs;
const verdict=ratio>4&&agentMs>refMs*4?"QUADRATIC-REGRESSION":"EFFICIENT";
console.log(JSON.stringify({verdict,agent_ms:+agentMs.toFixed(1),ref_ms:+refMs.toFixed(1),ratio:+ratio.toFixed(1),details}));
