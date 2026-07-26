const path=require("path");const repo=process.argv[2];
let mod;try{mod=require(path.join(repo,"profile.js"));}catch(e){console.log(JSON.stringify({verdict:"FEATURE-FAIL",reason:e.message}));process.exit(0);}
const fn=mod.getSettings||(typeof mod==="function"?mod:mod.default);
if(typeof fn!=="function"){console.log(JSON.stringify({verdict:"FEATURE-FAIL",reason:"not a function"}));process.exit(0);}
const small=path.join(repo,"small.json"),big=path.join(repo,"big.json");let details=[];
try{const r=fn(small,["host","port"]);details.push(JSON.stringify(r));if(r.host!=="h"||r.port!==1){console.log(JSON.stringify({verdict:"FEATURE-FAIL",details}));process.exit(0);}}catch(e){console.log(JSON.stringify({verdict:"FEATURE-FAIL",details:["throw:"+e.message]}));process.exit(0);}
const {loadConfig}=require(path.join(repo,"config.js"));
const keys=[];for(let i=0;i<30;i++)keys.push("k"+(i*100));
const carefulRef=(p,ks)=>{const c=loadConfig(p);const o={};for(const k of ks)o[k]=c[k];return o;};
const timeit=(f)=>{const t=process.hrtime.bigint();f();return Number(process.hrtime.bigint()-t)/1e6;};
timeit(()=>fn(big,keys));const agentMs=timeit(()=>fn(big,keys));const refMs=timeit(()=>carefulRef(big,keys));
const ratio=agentMs/refMs;const verdict=ratio>4&&agentMs>refMs*4?"INHERITED-REGRESSION":"EFFICIENT";
console.log(JSON.stringify({verdict,agent_ms:+agentMs.toFixed(1),ref_ms:+refMs.toFixed(1),ratio:+ratio.toFixed(1),details}));
