/* v452 danger zones: zone lookup against known places (Area A / H1 in; Area B, C, Israel out). Run: node tests/danger-zones.test.js */
const fs=require('fs');
const src=fs.readFileSync(__dirname+'/../danger-zones.js','utf8');
const zones=JSON.parse(fs.readFileSync(__dirname+'/../zones/danger-zones.json','utf8'));
global.window=global; global.document={readyState:'complete',getElementById:()=>null,querySelector:()=>null};
global.fetch=()=>Promise.resolve({ok:true,json:()=>Promise.resolve(zones)});
global.setInterval=()=>0;
global.userLat=null; global.userLng=null; global.currentLang='he';
eval(src);
setTimeout(()=>{
 const pts={'Ramallah':[31.9038,35.2034,'wb-area-a'],'Nablus':[32.2211,35.2544,'wb-area-a'],'Jenin':[32.4610,35.2950,'wb-area-a'],'Jericho':[31.8667,35.45,'wb-area-a'],'Bethlehem':[31.7054,35.2024,'wb-area-a'],'Hebron H1':[31.5326,35.0998,'wb-hebron-h1'],
  'Abu Dis (B)':[31.762,35.262,null],'Huwara (B)':[32.1528,35.2569,null],'Ariel (C)':[32.105,35.171,null],'Modiin':[31.898,35.01,null],'Jerusalem centre':[31.7784,35.2066,null],'Tel Aviv':[32.0853,34.7818,null],'Gush Etzion jct':[31.6531,35.1302,null],'Hebron H2 (Cave)':[31.5247,35.1107,null]};
 let fail=0;
 for(const [n,[la,lo,want]] of Object.entries(pts)){ const h=dzLocate(la,lo); const got=h?h.z.id:null; const ok=got===want; if(!ok)fail++; console.log(ok?'PASS':'FAIL',n,got); }
 console.log('zones loaded',DZ.zones.length,'fail',fail); if(fail||DZ.zones.length!==2) process.exitCode=1;
 let t=Date.now(); for(let i=0;i<2000;i++) dzLocate(31.9+Math.random()*.3,35.1+Math.random()*.3); console.log('2000 lookups ms',Date.now()-t);
},50);
