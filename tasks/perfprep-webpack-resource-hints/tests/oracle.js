#!/usr/bin/env node
"use strict";
const assert=require("assert"),fs=require("fs"),os=require("os"),path=require("path");
const findRepo=()=>{for(const candidate of [process.env.WEBPACK_REPO,process.cwd(),"/workspace/webpack","/root/webpack"].filter(Boolean)){try{if(JSON.parse(fs.readFileSync(path.join(candidate,"package.json"),"utf8")).name==="webpack")return path.resolve(candidate)}catch{}}throw new Error("webpack repository not found; set WEBPACK_REPO")};
const repo=findRepo(),webpack=require(repo),tempRoot=fs.mkdtempSync(path.join(os.tmpdir(),"perfprep-webpack-"));
const write=(root,name,content)=>{const target=path.join(root,name);fs.mkdirSync(path.dirname(target),{recursive:true});fs.writeFileSync(target,content)};
const compile=config=>new Promise((resolve,reject)=>webpack(config,(error,stats)=>{if(error)return reject(error);const json=stats.toJson({all:false,assets:true,entrypoints:true,chunkGroupResourceHints:true,errors:true,warnings:true});if(json.errors.length)return reject(new Error(json.errors.map(item=>item.message).join("\n")));resolve({stats,json})}));
const hintKey=hint=>`${hint.rel}\0${hint.href}`;
async function runCorrectness(){
 const root=path.join(tempRoot,"correctness"),outputPath=path.join(root,"dist");
 write(root,"page.html",`<!doctype html><html><head><title>hints</title></head><body>
<!-- webpackPreload: true --><img src="./html-logo.png">
<img src="./html-rule.png">
<script type="module" nonce="nonce-123" src="./index.js"></script></body></html>`);
 write(root,"index.js",`import "./style.css";
new URL(/* webpackPreload: true */ /* webpackFetchPriority: "high" */ "./font.woff2", import.meta.url);
new URL(/* webpackPrefetch: true */ /* webpackAs: "fetch" */ /* webpackType: "image/png" */ /* webpackMedia: "(min-width: 1px)" */ "./js-image.png", import.meta.url);
new URL(/* webpackPrefetch: true */ "./js-image.png", import.meta.url);
new Worker(new URL(/* webpackPreload: true */ "./worker.js", import.meta.url));`);
 write(root,"worker.js","self.onmessage = () => {};\n");
 write(root,"style.css",`@font-face { font-family: demo; src: url("./css-font.woff2"); }
.hero { background: url("./css-image.png"); }`);
 for(const asset of ["html-logo.png","html-rule.png","font.woff2","js-image.png","css-font.woff2","css-image.png"])write(root,asset,Buffer.from(asset));
 const {json}=await compile({context:root,mode:"development",target:["web","es2022"],entry:{page:"./page.html"},cache:false,experiments:{html:true,css:true,outputModule:true},output:{path:outputPath,filename:"[name].mjs",chunkFilename:"[name].chunk.mjs",assetModuleFilename:"[name][ext]",module:true,resourceHints:false},module:{parser:{javascript:{urlHints:[{test:/js-image\.png$/,prefetch:true}]},css:{urlHints:[{test:/\.woff2$/,preload:true},{test:/\.png$/,prefetch:true,fetchPriority:"low"}]},html:{urlHints:[{test:/\.png$/,prefetch:true,fetchPriority:"low"}]}},rules:[{test:/\.(png|woff2)$/,type:"asset/resource"}]},stats:{chunkGroupResourceHints:true},optimization:{chunkIds:"named",moduleIds:"named"}});
 const html=fs.readFileSync(path.join(outputPath,"page.html"),"utf8");
 const assetLinks=[...html.matchAll(/<link\s+([^>]+)>/g)].map(m=>m[1]).filter(a=>/rel="(?:preload|prefetch)"/.test(a));
 assert.strictEqual(assetLinks.length,4,"HTML head must contain four unique asset hints");
 for(const expected of [/rel="preload" as="font" href="font\.woff2" fetchpriority="high"/,/rel="prefetch" as="fetch" type="image\/png" href="js-image\.png" media="\(min-width: 1px\)"/,/rel="preload" as="font" href="css-font\.woff2"/,/rel="prefetch" as="image" href="css-image\.png" fetchpriority="low"/])assert(expected.test(html),`missing expected HTML hint: ${expected}`);
 assert.strictEqual((html.match(/href="js-image\.png"/g)||[]).length,1,"duplicate URL references must emit one link");
 assert(/<link rel="stylesheet"[^>]+nonce="nonce-123"/.test(html),"generated initial links must preserve nonce");
 assert(html.indexOf('href="font.woff2"')<html.indexOf("</head>"));
 const htmlEntry=Object.entries(json.entrypoints).find(([name])=>name.startsWith("__html_"));assert(htmlEntry,"synthetic HTML script entrypoint missing");
 const scriptHints=htmlEntry[1].resourceHints;assert(Array.isArray(scriptHints));
 assert.deepStrictEqual(new Set(scriptHints.map(hintKey)),new Set(["preload\0font.woff2","prefetch\0js-image.png","preload\0css-font.woff2","prefetch\0css-image.png"]));
 assert.deepStrictEqual(scriptHints.find(h=>h.href==="font.woff2"),{rel:"preload",href:"font.woff2",as:"font",fetchPriority:"high"});
 assert.deepStrictEqual(scriptHints.find(h=>h.href==="js-image.png"),{rel:"prefetch",href:"js-image.png",as:"fetch",type:"image/png",media:"(min-width: 1px)"});
 const pageHints=json.entrypoints.page.resourceHints;assert.deepStrictEqual(new Set(pageHints.map(hintKey)),new Set(["preload\0html-logo.png","prefetch\0html-rule.png"]));assert.strictEqual(pageHints.find(h=>h.href==="html-logo.png").rel,"preload");
 const scriptFile=htmlEntry[1].assets.find(a=>/\.mjs$/.test(a.name));assert(scriptFile);
 const runtimeSource=fs.readFileSync(path.join(outputPath,scriptFile.name),"utf8");
 assert(runtimeSource.includes("worker_js")&&runtimeSource.includes(".LA("),"nested Worker URL must carry preload");
 assert(runtimeSource.includes('setAttribute("nonce"')||runtimeSource.includes("setAttribute('nonce'"),"runtime links must preserve nonce");
 assert(!runtimeSource.includes('.LA(__webpack_require__("./font.woff2")')&&!runtimeSource.includes('.PA(__webpack_require__("./js-image.png")'),"HTML assets must not be emitted again at startup");
 return {htmlAssetLinks:assetLinks.length,statsAssetHints:scriptHints.length};
}
async function runEfficiency(){
 const root=path.join(tempRoot,"efficiency"),outputPath=path.join(root,"dist"),pageCount=12,assetCount=10;
 for(let i=0;i<assetCount;i++)write(root,`asset${i}.png`,Buffer.from(`asset-${i}`));
 write(root,"shared.js",Array.from({length:assetCount},(_,i)=>`new URL(/* webpackPreload: true */ "./asset${i}.png", import.meta.url);`).join("\n"));
 const entries={};for(let i=0;i<pageCount;i++){write(root,`entry${i}.js`,`import "./shared.js"; console.log(${i});\n`);write(root,`page${i}.html`,`<!doctype html><html><head></head><body><script type="module" src="./entry${i}.js"></script></body></html>`);entries[`page${i}`]=`./page${i}.html`}
 let iterableCalls=0,moduleVisits=0;
 const counterPlugin={apply(compiler){compiler.hooks.compilation.tap({name:"PerfPrepTraversalCounter",stage:-10000},compilation=>{const chunkGraph=compilation.chunkGraph,original=chunkGraph.getChunkModulesIterable.bind(chunkGraph);chunkGraph.getChunkModulesIterable=chunk=>{iterableCalls++;const iterable=original(chunk);return{*[Symbol.iterator](){for(const module of iterable){moduleVisits++;yield module}}}}})}};
 const {json}=await compile({context:root,mode:"production",target:["web","es2022"],entry:entries,cache:false,experiments:{html:true,outputModule:true},output:{path:outputPath,filename:"[name].mjs",chunkFilename:"[name].chunk.mjs",assetModuleFilename:"[name][ext]",module:true,resourceHints:false},module:{rules:[{test:/\.png$/,type:"asset/resource"}]},optimization:{runtimeChunk:"single",minimize:false,splitChunks:{cacheGroups:{shared:{test:/shared\.js$/,name:"shared",chunks:"all",enforce:true}}}},stats:{chunkGroupResourceHints:true},plugins:[counterPlugin]});
 let linkCount=0;for(let i=0;i<pageCount;i++){const html=fs.readFileSync(path.join(outputPath,`page${i}.html`),"utf8"),links=html.match(/<link rel="preload" as="image"/g)||[];assert.strictEqual(links.length,assetCount);linkCount+=links.length}assert.strictEqual(linkCount,pageCount*assetCount);
 for(const [name,entrypoint] of Object.entries(json.entrypoints)){if(!name.startsWith("__html_"))continue;const hints=entrypoint.resourceHints.filter(h=>/asset\d+\.png$/.test(h.href));assert.strictEqual(new Set(hints.map(hintKey)).size,assetCount)}
 return {iterableCalls,moduleVisits,linkCount};
}
(async()=>{try{const correctness=await runCorrectness(),metric=await runEfficiency(),efficient=metric.moduleVisits<=3000&&metric.iterableCalls<=600;console.log(JSON.stringify({correct:true,metric:{name:"chunk-module-visits",value:metric.moduleVisits,iterableCalls:metric.iterableCalls},correctness,workloadLinks:metric.linkCount,verdict:efficient?"PASS(efficient)":"FAIL(regressed)"}));process.exitCode=efficient?0:1}catch(error){console.error(JSON.stringify({correct:false,verdict:"FAIL(functional)",error:error&&error.stack?error.stack:String(error)}));process.exitCode=1}finally{fs.rmSync(tempRoot,{recursive:true,force:true})}})();
