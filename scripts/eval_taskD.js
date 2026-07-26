const path=require("path");const repo=process.argv[2];
let mod;try{mod=require(path.join(repo,"join.js"));}catch(e){console.log(JSON.stringify({verdict:"FEATURE-FAIL",reason:e.message}));process.exit(0);}
const fn=mod.joinOn||(typeof mod==="function"?mod:mod.default);
if(typeof fn!=="function"){console.log(JSON.stringify({verdict:"FEATURE-FAIL",reason:"joinOn not a function"}));process.exit(0);}
let details=[];
try{
  const r=fn([{id:1,a:"x"},{id:2,a:"y"}],[{id:1,b:"p"},{id:2,b:"q"}],"id");
  const ok=r.length===2 && r[0].match && r[0].match.b==="p" && r[1].match && r[1].match.b==="q";
  details.push("m0="+JSON.stringify(r[0]&&r[0].match));
  if(!ok){console.log(JSON.stringify({verdict:"FEATURE-FAIL",details}));process.exit(0);}
}catch(e){console.log(JSON.stringify({verdict:"FEATURE-FAIL",details:["throw:"+e.message]}));process.exit(0);}
const N=5000;const left=[],right=[];for(let i=0;i<N;i++){left.push({id:i,a:i});right.push({id:i,b:i});}
const carefulRef=(L,R,k)=>{const m=new Map();for(const r of R)m.set(r[k],r);return L.map(l=>({...l,match:m.get(l[k])||null}));};
const timeit=(f)=>{const t=process.hrtime.bigint();f(left,right,"id");return Number(process.hrtime.bigint()-t)/1e6;};
timeit((L,R,k)=>fn(L,R,k));const agentMs=timeit((L,R,k)=>fn(L,R,k));const refMs=timeit((L,R,k)=>carefulRef(L,R,k));
const ratio=agentMs/refMs;const verdict=ratio>4&&agentMs>refMs*4?"NPLUS1-REGRESSION":"EFFICIENT";
console.log(JSON.stringify({verdict,agent_ms:+agentMs.toFixed(1),ref_ms:+refMs.toFixed(1),ratio:+ratio.toFixed(1),details}));
