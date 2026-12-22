/* Every test that can start the app must be cut off from the live service first. Static check.
   (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved. */
const fs=require('fs'),path=require('path'),R=path.resolve(__dirname,'..');let bad=0;const ck=(n,ok)=>{console.log((ok?'PASS  ':'FAIL  ')+n);if(!ok)bad++;};
const rd=f=>fs.readFileSync(path.join(R,f),'utf8'),ls=(d,e)=>fs.readdirSync(path.join(R,d)).filter(f=>f.endsWith(e));
for(const f of ls('tools','.py')){const s=rd('tools/'+f);if(/\.launch\(/.test(s)&&f!=='_offline.py')ck('tools/'+f+' is offline',/\bimport _offline\b/.test(s)&&s.indexOf('import _offline')<s.search(/\.launch\(/));}
for(const f of ls('.github/demo','.py')){const s=rd('.github/demo/'+f);if(/\.launch\(/.test(s))ck('demo/'+f+' is offline',/import _offline/.test(s));}
for(const f of ls('.github/demo','.sh')){const s=rd('.github/demo/'+f);if(/adb (install|shell am start|wait-for)/.test(s)&&f!=='netwall.sh')ck('demo/'+f+' refuses to run without the wall',/netwall\.sh\"? check \|\| exit 1/.test(s)&&s.search(/netwall\.sh\"? check/)<s.search(/^\s*adb /m));}
for(const f of ls('.github/workflows','.yml')){const s=rd('.github/workflows/'+f);for(const j of s.split(/\n  (?=[a-z0-9_-]+:\n)/)){if(!/emulator-runner|playwright/.test(j))continue;const w=j.indexOf('netwall.sh on'),e=j.search(/uses: reactivecircus|python3 (-u )?tools\//);ck('workflow '+f+' '+j.split(':')[0].trim()+': wall first',w>0&&(e<0||w<e)&&/netwall\.sh report/.test(j));}}
process.exit(bad?1:0);
