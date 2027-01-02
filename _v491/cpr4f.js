/* SH✡MER CPR step 4: chest compressions. Art: original Adobe Firefly Image 5 generation (15 Dec 2026), guided only by our own hand-drawn pose sketch (straight locked arms, shoulders over the hands); face retouched to a serious look, background recoloured to SH✡MER navy; compression frames, icons, labels and motion made by hand. (c) 2026 3Shamrocks Studio / Dave Markovich */
var F9_W={push:{he:'לחצו לעומק',ar:'اضغط بعمق',en:'Push down'},cm:{he:'5-6 ס״מ',ar:'5-6 سم',en:'5-6 cm'},min:{he:'בדקה',ar:'بالدقيقة',en:'a minute'},mid:{he:['מרכז','החזה'],ar:['وسط','الصدر'],en:['Center','of chest']},rise:{he:['שחרור מלא','של החזה'],ar:['دع الصدر','يرتد كاملا'],en:['Let chest','rise fully']}};
var F9_IMG=(typeof window!=='undefined'&&window.SHOMER_CPR_IMG)||'img/cpr/step4f.webp';
var F9_SPR=(typeof window!=='undefined'&&window.SHOMER_CPR_SPR)||'img/cpr/step4f-sprite.webp';
var F9_N=0;
function scFF4f(L,mv){
  var w=function(k){return F9_W[k][L]||F9_W[k].en;}, rtl=(L==='he'||L==='ar');
  var dir=rtl?' direction="rtl" unicode-bidi="embed"':' direction="ltr"';
  var FONT='Heebo,Assistant,Arial,sans-serif', DUR='.545s', id='f9c'+(F9_N++);
  var beat=function(vals,kt){return mv?'<animateTransform attributeName="transform" type="translate" values="'+vals+'" keyTimes="'+kt+'" dur="'+DUR+'" repeatCount="indefinite"/>':'';};
  var o='<g fill="none" stroke="none" stroke-width="1">';
  o+='<rect x="0" y="0" width="200" height="130" fill="#0A1628"/>';
  o+='<image href="'+F9_IMG+'" x="0" y="0" width="200" height="130" preserveAspectRatio="none"/>';
  /* compression frames: his upper body goes down with locked arms, the chest gives under his hands */
  var SX=95.4167, SY=12.9167, SW=64.1667, SH=108.3333, CH=109.1667, GU=.4167, NF=6;
  var seq=[0,1,2,4,5,5,4,4,3,2,1,0], ys=[], kt=[];
  for(var i=0;i<seq.length;i++){ys.push((-seq[i]*CH-GU).toFixed(3));kt.push((i/seq.length).toFixed(4));}
  o+='<defs><linearGradient id="'+id+'g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#C09020"/><stop offset=".6" stop-color="#E0A828"/><stop offset="1" stop-color="#F5C840"/></linearGradient>';
  o+='<linearGradient id="'+id+'h"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".03" stop-color="#fff"/><stop offset=".97" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>';
  o+='<linearGradient id="'+id+'v" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".03" stop-color="#fff"/><stop offset=".97" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>';
  o+='<mask id="'+id+'mh" maskUnits="userSpaceOnUse" x="'+SX+'" y="'+SY+'" width="'+SW+'" height="'+SH+'"><rect x="'+SX+'" y="'+SY+'" width="'+SW+'" height="'+SH+'" fill="url(#'+id+'h)"/></mask>';
  o+='<mask id="'+id+'mv" maskUnits="userSpaceOnUse" x="'+SX+'" y="'+SY+'" width="'+SW+'" height="'+SH+'"><rect x="'+SX+'" y="'+SY+'" width="'+SW+'" height="'+SH+'" fill="url(#'+id+'v)"/></mask></defs>';
  /* patient's feet fade into the background instead of a hard crop at the edge */
  o+='<linearGradient id="'+id+'fb" x2="0" y2="1"><stop offset="0" stop-color="#0D1B31"/><stop offset="1" stop-color="#0B182A"/></linearGradient><linearGradient id="'+id+'fm"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><mask id="'+id+'fk" maskUnits="userSpaceOnUse" x="0" y="96" width="34" height="26"><rect x="0" y="96" width="34" height="26" fill="url(#'+id+'fm)"/></mask>';
  o+='<rect x="0" y="96" width="34" height="26" fill="url(#'+id+'fb)" mask="url(#'+id+'fk)"/>';
  o+='<g mask="url(#'+id+'mh)"><g mask="url(#'+id+'mv)">';
  o+='<svg x="'+SX+'" y="'+SY+'" width="'+SW+'" height="'+SH+'" viewBox="0 0 '+SW+' '+SH+'" overflow="hidden">';
  o+='<image href="'+F9_SPR+'" x="0" y="'+(-GU)+'" width="'+SW+'" height="'+(CH*NF)+'" preserveAspectRatio="none">';
  if(mv) o+='<animate attributeName="y" calcMode="discrete" values="'+ys.join(';')+'" keyTimes="'+kt.join(';')+'" dur="'+DUR+'" repeatCount="indefinite"/>';
  o+='</image></svg></g></g>';
  var G='url(#'+id+'g)', DP=6.85, DOWN='0 0;0 '+DP+';0 '+DP+';0 0', DKT='0;.34;.5;1';
  /* one callout: gold ring, navy disc, gold line icon, two lines of text under it */
  var ring=function(cx,cy,icon,anim){
    var s='<g transform="translate('+cx+' '+cy+') scale(.84) translate('+(-cx)+' '+(-cy)+')">';
    s+='<circle cx="'+cx+'" cy="'+cy+'" r="11.7" fill="#0A1628" fill-opacity=".92"/>';
    s+='<circle cx="'+cx+'" cy="'+cy+'" r="10.9" stroke="'+G+'" stroke-width="1.7"'+(anim||'')+'/>';
    return s+'<g stroke="#F5C840" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'+icon+'</g></g>';
  };
  var lab=function(cx,y,a,b,fa,fb,ca,cb){
    var s='<text x="'+cx+'" y="'+y+'" text-anchor="middle" fill="'+ca+'" font-family="'+FONT+'" font-size="'+fa+'" font-weight="'+(ca==='#F5C840'?800:700)+'"'+dir+' stroke="#0A1628" stroke-width="1.4" stroke-opacity=".7" paint-order="stroke">'+a+'</text>';
    return s+'<text x="'+cx+'" y="'+(y+fb+1.2)+'" text-anchor="middle" fill="'+cb+'" font-family="'+FONT+'" font-size="'+fb+'" font-weight="'+(cb==='#F5C840'?800:700)+'"'+dir+' stroke="#0A1628" stroke-width="1.4" stroke-opacity=".7" paint-order="stroke">'+b+'</text>';
  };
  var ar=(L==='ar'), FA=ar?8.8:9.4, FB=10.6, LY=17.6;
  var LX=34, RX=174;  /* same place in every language: the target sits next to his hands */
  /* push down 5-6 cm */
  var px=LX, py=13;
  /* no arrow icon: the animation itself shows the push (Dave, 15 Dec) */
  o+=lab(px,py+LY+1.4,w('push'),w('cm'),FA,FB,'#E6ECF6','#F5C840');
  /* let the chest rise fully */
  var rx=LX, ry=57, rs=w('rise');
  /* no arrow icon: the animation itself shows the chest rising */
  o+=lab(rx,ry+LY,rs[0],rs[1],FA,FA,'#E6ECF6','#E6ECF6');
  /* rate 100-120 a minute: ring beats with the compressions */
  var tx=RX, ty=13;
  o+=ring(tx,ty,'<circle cx="'+tx+'" cy="'+(ty+1.3)+'" r="5.7"/><path d="M'+(tx-1.6)+' '+(ty-6.6)+'H'+(tx+1.6)+'M'+tx+' '+(ty-6.6)+'V'+(ty-4.4)+'M'+(tx+4.6)+' '+(ty-4.2)+'L'+(tx+5.8)+' '+(ty-5.4)+'"/><path d="M'+tx+' '+(ty+1.3)+'L'+(tx+2.6)+' '+(ty-1.6)+'" stroke-width="1.3">'+(mv?'<animateTransform attributeName="transform" type="rotate" values="0 '+tx+' '+(ty+1.3)+';360 '+tx+' '+(ty+1.3)+'" dur="3.27s" repeatCount="indefinite"/>':'')+'</path>',
    mv?'><animate attributeName="stroke-width" values="3;1.7;1.7;3" keyTimes="0;.3;.92;1" dur="'+DUR+'" repeatCount="indefinite"/></circle':'');
  o=o.replace('"/></circle<g','"></circle><g');
  o+=lab(tx,ty+LY+1.4,'100-120',w('min'),FB,FA,'#F5C840','#E6ECF6');
  /* centre of the chest: target, dotted leader to his hands; the end rides down with the hands */
  var cx=RX, cy=57, mid=F9_W.mid[L]||F9_W.mid.en;
  o+=ring(cx,cy,'<circle cx="'+cx+'" cy="'+cy+'" r="5.6"/><circle cx="'+cx+'" cy="'+cy+'" r="1.6" fill="#F5C840" stroke="none"/><path d="M'+cx+' '+(cy-8.8)+'V'+(cy-6.6)+'M'+cx+' '+(cy+6.6)+'V'+(cy+8.8)+'M'+(cx-8.8)+' '+cy+'H'+(cx-6.6)+'M'+(cx+6.6)+' '+cy+'H'+(cx+8.8)+'" stroke-width="1.3"/>');
  o+=lab(cx,cy+LY,mid[0],mid[1],FA,FA,'#E6ECF6','#E6ECF6');
  var RX2=137.2, RY2=97.6, ex=RX2+2.9, ey=RY2-1.6;
  var sx=(cx-10.6).toFixed(2), sy=(cy-3.6).toFixed(2);  /* leave the ring on its inner side so the line never crosses the label */
  var d0='M'+sx+' '+sy+'L'+ex.toFixed(2)+' '+ey.toFixed(2), d1='M'+sx+' '+sy+'L'+ex.toFixed(2)+' '+(ey+DP).toFixed(2);
  var dm=mv?'<animate attributeName="d" values="'+d0+';'+d1+';'+d1+';'+d0+'" keyTimes="'+DKT+'" dur="'+DUR+'" repeatCount="indefinite"/>':'';
  o+='<path d="'+d0+'" stroke="#F5C840" stroke-width="1.3" stroke-linecap="round" stroke-dasharray=".01 2.6">'+dm+'</path>';
  o+='<g>'+beat(DOWN,DKT)+'<circle cx="'+RX2+'" cy="'+RY2+'" r="2.3" fill="#F5C840" stroke="#0A1628" stroke-width="1.1"/></g>';
  o+='<text x="196" y="127.4" text-anchor="end" fill="#E6ECF6" fill-opacity=".72" stroke="#0A1628" stroke-width=".8" stroke-opacity=".6" paint-order="stroke" font-family="'+FONT+'" font-size="5" direction="ltr">© SH✡MER 3Shamrocks</text>';
  return o+'</g>';
}
if(typeof module!=='undefined') module.exports=scFF4f;
