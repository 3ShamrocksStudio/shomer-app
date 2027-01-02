/* SH✡MER first-aid cards: CPR, choking, bleeding, burns, heart attack, stroke, allergy, seizure, drowning, shock, fainting, fractures.
   One style for every step, the approved CPR step 4 style.
   Art: original Adobe Firefly Image 5 generations (15 and 17 Dec 2026), backgrounds recoloured to SH✡MER navy; callouts, icons, AED pads, labels and motion made by hand.
   (c) 2026 3Shamrocks Studio / Dave Markovich. All rights reserved. */
var FA_IMG=(typeof window!=='undefined'&&window.SHOMER_FA_IMG)||'img/cpr/fa-';
var FA_EXT=(typeof window!=='undefined'&&window.SHOMER_FA_EXT)||'.webp';
var FA_N=0;
var FA_FONT='Heebo,Assistant,Arial,sans-serif', FA_FONT_AR='Cairo,Heebo,Arial,sans-serif', FA_GOLD='#F5C840', FA_INK='#E6ECF6', FA_NAVY='#0A1628';

/* line icons, drawn around (0,0), about 13 units wide */
var FA_IC={
  heartalert:'<path d="M0 5.6C-4.8 2.2-6.4-.4-6.4-2.6c0-2.2 1.6-3.6 3.4-3.6 1.4 0 2.4.8 3 2 .6-1.2 1.6-2 3-2 1.8 0 3.4 1.4 3.4 3.6 0 2.2-1.6 4.8-6.4 8.2z"/><path d="M-6.4-6 6.4 6" stroke-width="1.4"/>',
  face:'<circle r="5.9"/><circle cx="-2.2" cy="-1.6" r=".7" fill="#F5C840" stroke="none"/><circle cx="2.2" cy="-1.6" r=".7" fill="#F5C840" stroke="none"/><path d="M-2.8 1.8C-1.2 2.6.8 3.2 2.8 3.8" stroke-width="1.3"/>',
  arms:'<circle cy="-3.4" r="1.7"/><path d="M0-1.3V3.2M-5.8-5.2-1.6-.6M5.8-5.2 1.6-.6M-2.2 6.2 0 3.2 2.2 6.2"/>',
  speech:'<path d="M-6.2-4.8H6.2V2.4H-1L-4 5.4V2.4H-6.2z"/><path d="M-3.6-1.8H3.6M-3.6.2H1" stroke-width="1"/>',
  buoy:'<circle r="5.8"/><circle r="2.5"/><path d="M0-5.8V-2.5M0 2.5V5.8M-5.8 0H-2.5M2.5 0H5.8" stroke-width="2.1"/>',
  heart:'<path d="M0 5.6C-4.8 2.2-6.4-.4-6.4-2.6c0-2.2 1.6-3.6 3.4-3.6 1.4 0 2.4.8 3 2 .6-1.2 1.6-2 3-2 1.8 0 3.4 1.4 3.4 3.6 0 2.2-1.6 4.8-6.4 8.2z"/>',
  aed:'<rect x="-6.4" y="-3.6" width="12.8" height="9" rx="1.6"/><path d="M-2.6-3.6V-5.6H2.6V-3.6" stroke-width="1.2"/><path d="M.9-2.2-1.9 1.4H0L-.9 4.2 1.9.4H0z" fill="#F5C840" stroke="none"/>',
  breath:'<path d="M0-6.4V-.6M0-2.2-2-.2M0-2.2 2-.2" stroke-width="1.2"/><path d="M-1.8-3C-4.6-3-6.4 1-6.4 3.8c0 1.6 1 2.4 2.4 2.2C-2.4 5.8-1.8 4.6-1.8 3z"/><path d="M1.8-3C4.6-3 6.4 1 6.4 3.8c0 1.6-1 2.4-2.4 2.2C2.4 5.8 1.8 4.6 1.8 3z"/>',
  ask:'<path d="M-2.8-2.6c0-1.8 1.3-3.2 2.9-3.2s2.9 1.2 2.9 2.8c0 2.6-2.9 2.6-2.9 5"/><circle cx=".1" cy="5" r=".9" fill="#F5C840" stroke="none"/>',
  target:'<circle r="5.6"/><circle r="1.6" fill="#F5C840" stroke="none"/><path d="M0-8.8V-6.6M0 6.6V8.8M-8.8 0H-6.6M6.6 0H8.8" stroke-width="1.3"/>',
  clock:'<circle r="5.9"/><path d="M0-3.6V0L2.4 1.6" stroke-width="1.3"/>',
  drop:'<path d="M0-6.2C2.6-2.8 4.4-.6 4.4 1.8a4.4 4.4 0 0 1-8.8 0C-4.4-.6-2.6-2.8 0-6.2z"/>',
  sweat:'<path d="M-2.6-5.4C-1-3.2 0-1.9 0-.5a2.6 2.6 0 0 1-5.2 0c0-1.4 1-2.7 2.6-4.9zM3.2-.6C4.6 1.3 5.4 2.4 5.4 3.6a2.2 2.2 0 0 1-4.4 0c0-1.2.8-2.3 2.2-4.2z"/>',
  no:'<circle r="5.9"/><path d="M-4.2 4.2 4.2-4.2"/>',
  splint:'<rect x="-6.6" y="-1.5" width="13.2" height="3" rx="1.5"/><path d="M-6.6-3.6H6.6M-6.6 3.6H6.6" stroke-width="1.2"/><path d="M-2.8-5V5M2.8-5V5" stroke-width="1"/>',
  band:'<rect x="-6.6" y="-2.8" width="13.2" height="5.6" rx="2.8" transform="rotate(-35)"/><rect x="-2.2" y="-2.8" width="4.4" height="5.6" transform="rotate(-35)" stroke-width="1.1"/>',
  plus:'<path d="M0-5.2V5.2M-5.2 0H5.2" stroke-width="1.9"/>',
  eye:'<path d="M-6.6 0C-4.6-3.4-2.4-4.6 0-4.6S4.6-3.4 6.6 0C4.6 3.4 2.4 4.6 0 4.6S-4.6 3.4-6.6 0z"/><circle r="1.9"/>',
  pill:'<ellipse cy="-1.4" rx="6" ry="3"/><path d="M-6-1.4V1.2C-6 2.9-3.3 4.2 0 4.2S6 2.9 6 1.2V-1.4"/><path d="M-2.8-2.8 2.8 0" stroke-width="1.1"/>',
  tag:'<path d="M-6.2-3.6H2.6L6.4 0 2.6 3.6H-6.2z"/><circle cx="2.4" r="1" fill="#F5C840" stroke="none"/><path d="M-4.2-.9H-.4M-4.2 1.3H-1.6" stroke-width="1.1"/>',
  strap:'<path d="M-6.8-2.6H6.8M-6.8 2.6H6.8" stroke-width="1.1"/><rect x="-1.7" y="-4.4" width="3.4" height="8.8" rx=".7"/><path d="M-4.6-5.9H4.6" stroke-width="1.9"/>',
  cough:'<circle cx="-2.6" cy="-.4" r="4.2"/><path d="M-.6 1.1H.8" stroke-width="1.3"/><path d="M3.4-1.6 5.6-2.6M3.8.8H6.4M3.4 3.2 5.6 4.2" stroke-width="1.2"/>',
  calm:'<path d="M-5.4 1.4C-5.4-1.4-3.8-3.6-1.4-3.6H3.8C5.2-3.6 5.8-2.4 5.2-1.4L4.2.2H1.6"/><path d="M-5.4 1.4C-4.2 3.6-1.8 4.6 1.2 4.6H5.6" stroke-width="1.3"/><path d="M-6.6-6.2c1.2.8 2.4.8 3.6 0" stroke-width="1"/>',
  lie:'<circle cx="-4.6" cy="-1.2" r="1.8"/><path d="M-2.4-1H6.2"/><path d="M-6.8 2.6H6.8" stroke-width="1.2"/>',
  legsup:'<circle cx="-5" cy="1.6" r="1.7"/><path d="M-3 1.8H.4L3-1.8H6.6"/><rect x="3.2" y="-1.4" width="3.4" height="4.6" rx=".5" stroke-width="1"/><path d="M-6.8 4.6H6.8" stroke-width="1.2"/>',
  recline:'<path d="M-6.8-6.4-4 5" stroke-width="1.4"/><circle cx="-2.6" cy="-4.6" r="1.8"/><path d="M-2.2-2.6-.2 2.6 3.2-1.4 5.8 4.4" stroke-width="1.7"/><path d="M-6.8 5.2H6.8" stroke-width="1.2"/>',
  side:'<circle cx="-4.8" cy="-1.4" r="1.8"/><path d="M-2.6-1.2H2L4 1.8H6.4"/><path d="M-6.8 4.2H6.8" stroke-width="1.2"/>',
  speaker:'<path d="M-6 -2H-3.4L.4-5.2V5.2L-3.4 2H-6z"/><path d="M2.6-2.4a3.4 3.4 0 0 1 0 4.8M4.6-4.4a6.2 6.2 0 0 1 0 8.8" stroke-width="1.3"/>',
  ring:'<circle cy="1.6" r="4.2"/><path d="M-1.8-2.4-.9-4.6H.9L1.8-2.4" stroke-width="1.2"/>',
  film:'<ellipse cx="3.8" cy="-2" rx="1.7" ry="3"/><path d="M3.8-5H-4.6C-5.6-5-6.3-3.6-6.3-2s.7 3 1.7 3H3.8"/><path d="M-4.6 1-5.6 5.8H2.6L3.8 1" stroke-width="1.1"/>',
  flame:'<path d="M0 6c-3 0-4.8-2-4.8-4.4 0-2.6 2-4 2.6-6.4 1.4 1.2 1.8 2.6 1.6 3.8 1.2-.8 2-2.4 1.8-4.6C3.6-3.4 4.8-1 4.8 1.6 4.8 4 3 6 0 6z"/>',
  bolt:'<path d="M1.4-6.2-3.2.8H.6L-1.4 6.2 3.4-.8H-.4z"/>',
  fingers:'<path d="M-2.4 5.4V-3.8M2.4 5.4V-2.4" stroke-width="2.6"/><path d="M-5.4 6.4H5.4" stroke-width="1.2"/>',
  bed:'<path d="M-6.4 4.6V-1.4M-6.4 1.6H6.4V4.6M-3.6-1a1.7 1.7 0 1 0 0-.1M-1.4-1.4H4.6a1.8 1.8 0 0 1 1.8 1.8V1.6"/>',
  tired:'<rect x="-6.4" y="-3.2" width="11.2" height="6.4" rx="1.3"/><path d="M6.4-1.2V1.2" stroke-width="1.7"/><path d="M-4.4-1.2V1.2" stroke-width="1.9"/>',
  hands:'<path d="M-5.6 3.4H5.6M-4.4 3.4c0-3 1.6-5.6 4.4-6.6 2.8 1 4.4 3.6 4.4 6.6M0-3.2V3.4"/>',
  swap:'<path d="M-5.2-1.6A5.4 5.4 0 0 1 4.6-2.6M5.2 1.6A5.4 5.4 0 0 1-4.6 2.6"/><circle cx="4.9" cy="-2.6" r=".9" fill="#F5C840" stroke="none"/><circle cx="-4.9" cy="2.6" r=".9" fill="#F5C840" stroke="none"/>',
  pen:'<g transform="rotate(-40)"><rect x="-4.6" y="-2" width="8.6" height="4" rx="1.2"/><path d="M-4.6-1.3H-6.8V1.3H-4.6" stroke-width="1.2"/><path d="M4-1.2 6.4-.5V.5L4 1.2" stroke-width="1.2"/><path d="M-1.4-2V2M.4-2V2" stroke-width=".9"/></g>',
  ice:'<path d="M0-6.2V6.2M-5.4-3.1 5.4 3.1M-5.4 3.1 5.4-3.1"/><path d="M-1.6-5 0-3.4 1.6-5M-1.6 5 0 3.4 1.6 5" stroke-width="1.1"/>',
  press:'<path d="M-3.8 4.2V-.8M3.8 4.2V-.6C3.8-1.4 4.2-2 5-2.6" stroke-width="1.3"/><path d="M-3.8 4.2H3.8" stroke-width="1.3"/><path d="M-2.4-.8V-5.4M-.2-.8V-6.4M2-.8V-5.8M3.8-.6 6-3.2" stroke-width="1.5"/><path d="M-6.8 6.6H6.8" stroke-width="1.4"/><path d="M-6.4 2.8-5.4 4.6M6.4 2.8 5.4 4.6" stroke-width="1"/>',
  pull:'<path d="M-6.6 4.6c1.6-1.2 3.2-1.2 4.4 0s2.8 1.2 4.4 0 2.8-1.2 4.4 0" stroke-width="1.2"/><circle cy="1.4" r="2"/><path d="M0-2V-7M-2.2-5 0-7.2 2.2-5" stroke-width="1.3"/>',
  pillow:'<path d="M-6.8 2.6C-6.8 1.4 6.8 1.4 6.8 2.6V4.6C6.8 5.8-6.8 5.8-6.8 4.6z"/><circle cx="-3" cy="-1.4" r="2.5"/><path d="M-.4-.6H6.6" stroke-width="1.7"/>',
  blanket:'<circle cx="-4.4" cy="1.6" r="1.9"/><path d="M-2.2 4.4C-2.2 1.2 0-.4 2.4-.4S6.8 1.2 6.8 4.4z"/><path d="M-6.8 4.6H6.8" stroke-width="1.2"/><path d="M0-3.6c.8-.8.8-1.6 0-2.4M3-3.6c.8-.8.8-1.6 0-2.4" stroke-width="1.1"/>',
  up:'<path d="M0 4.6V-5.6M-3.4-2.2 0-5.6 3.4-2.2"/><path d="M-6 6.2H6" stroke-width="1.3"/>',
  collar:'<path d="M-6.4 6.4V-1.4L-2.8-5.2H2.8L6.4-1.4V6.4"/><path d="M-2.8-5.2-.1-.6M2.8-5.2.1-.6" stroke-width="1.2"/><path d="M-2.8-5.2-4.4-1.6-1.6-2M2.8-5.2 4.4-1.6 1.6-2" stroke-width="1.1"/><circle cy="2.2" r=".8" fill="#F5C840" stroke="none"/><circle cy="4.8" r=".8" fill="#F5C840" stroke="none"/>',
  pads:'<path d="M-4.6-6.2C-6.2-3-6.2 3-4.6 6.2M4.6-6.2C6.2-3 6.2 3 4.6 6.2" stroke-width="1"/><rect x="-4.2" y="-5" width="3.8" height="4.6" rx=".8" fill="#F5C840" stroke="none"/><rect x=".6" y=".8" width="3.8" height="4.6" rx=".8" fill="#F5C840" stroke="none"/>',
  push:'<path d="M0 6.6C-3.6 4.2-4.8 2.4-4.8.8c0-1.6 1.2-2.6 2.5-2.6 1 0 1.8.6 2.3 1.4.5-.8 1.3-1.4 2.3-1.4 1.3 0 2.5 1 2.5 2.6 0 1.6-1.2 3.4-4.8 5.8z" stroke-width="1.3"/><path d="M0-7.2V-2.6M-2.2-4.6 0-2.4 2.2-4.6" stroke-width="1.5"/>',
  standup:'<circle cy="-5.2" r="1.7"/><path d="M0-3.4V1.4M0 1.4-1.8 6M0 1.4 1.8 6M-2.6-1.2H2.6" stroke-width="1.4"/><path d="M5.2 4.6V-3.4M3.6-1.8 5.2-3.6 6.8-1.8" stroke-width="1.2"/><path d="M-5.2 4.6V-3.4M-6.8-1.8-5.2-3.6-3.6-1.8" stroke-width="1.2"/>',
  clear:'<path d="M-3 -5.4 1.4 2.4H-7.4z" stroke-width="1.3"/><path d="M-3-2.6V-.6" stroke-width="1.3"/><circle cx="-3" cy="1" r=".6" fill="#F5C840" stroke="none"/><path d="M2.4 3.4C4.6 2.4 5.8.6 6-1.8M3.8-1.2 6-2 6.8.2" stroke-width="1.3"/>',
  steth:'<path d="M-4.6-6V-2.2C-4.6.6-2.8 2.4-.8 2.4S3-.6 3-2.2V-6" stroke-width="1.3"/><path d="M-.8 2.4V3.8C-.8 5.6.6 6.6 2.4 6.6S5.4 5.4 5.4 3.6V1.6"/><circle cx="5.4" cy=".2" r="1.5"/>',
  spine:'<rect x="-2.6" y="-6.6" width="5.2" height="2.8" rx="1"/><rect x="-2.8" y="-2.4" width="5.6" height="2.8" rx="1"/><rect x="-3" y="1.8" width="6" height="2.8" rx="1"/><path d="M-5.6-5.2H-3M3-5.2H5.6M-5.8-1H-3.2M3.2-1H5.8M-6 3.2H-3.4M3.4 3.2H6" stroke-width="1.1"/>',
  shield:'<path d="M0-6.6 5.4-4.4V-.4C5.4 3 3 5.4 0 6.6-3 5.4-5.4 3-5.4-.4V-4.4z"/><path d="M-2.4 0-.4 2 2.8-1.8" stroke-width="1.5"/>',
  shout:'<path d="M-6.2-5.2H6.2V2.2H-1L-4 5.2V2.2H-6.2z"/><path d="M0-3.4V-.6" stroke-width="1.6"/><circle cy=".9" r=".8" fill="#F5C840" stroke="none"/>',
  dizzy:'<circle cy="1.4" r="4.6"/><path d="M-1.6 1.2c0-1 .8-1.6 1.6-1.6S1.6.4 1.6 1.2 1 2.8 0 2.8" stroke-width="1.1"/><path d="M-5.6-5.6l1.2 1.2M-4.4-5.6l-1.2 1.2M4.4-6.6l1.2 1.2M5.6-6.6 4.4-5.4" stroke-width="1"/>',
  droop:'<circle r="6"/><circle cx="-2.2" cy="-1.6" r=".8" fill="#F5C840" stroke="none"/><path d="M1.4-1.2H3" stroke-width="1.3"/><path d="M-3 2.2C-1.4 2.6.4 3 3 4.4" stroke-width="1.3"/>',
  armdrop:'<circle cy="-4.6" r="1.7"/><path d="M0-2.8V3.4M0-1.6-5.6-3.4M0-1.6 5.4.8" stroke-width="1.4"/><path d="M5.6 2.8V5.8M4.4 4.8 5.6 6 6.8 4.8" stroke-width="1.1"/>',
  warn:'<path d="M0-6.2 6.6 5.2H-6.6z"/><path d="M0-2.2V1.4" stroke-width="1.5"/><circle cy="3.3" r=".85" fill="#F5C840" stroke="none"/>',
  pin:'<path d="M0 6.6C-3.6 2.6-5.2 0-5.2-2.2a5.2 5.2 0 0 1 10.4 0C5.2 0 3.6 2.6 0 6.6z"/><circle cy="-2.2" r="1.8"/>',
  quiet:'<path d="M-6 -2H-3.4L.4-5.2V5.2L-3.4 2H-6z"/><path d="M2.4-2.6 6.4 1.4M6.4-2.6 2.4 1.4" stroke-width="1.3"/>',
  ems:'<path d="M-6.8 3.6V-2.2C-6.8-3-6.2-3.6-5.4-3.6H1.6L4.6-.6H6.4C6.8-.6 7-.2 7 .2V3.6z"/><circle cx="-3.6" cy="4" r="1.5"/><circle cx="3.6" cy="4" r="1.5"/><path d="M-3.2-2.2V1M-4.8-.6H-1.6" stroke-width="1.2"/><path d="M-1-5.6H1" stroke-width="1.4"/>'
};
var FA_TXT={cpr:{he:'החייאה',ar:'إنعاش',en:'CPR'}};

/* one card picture: navy ground, the art, then callouts in the step 4 style */
function faScene(S,L,mv){
  var rtl=(L==='he'||L==='ar'), ar=(L==='ar'), mir=rtl&&!S.keep, MX=mir?' transform="translate(200 0) scale(-1 1)"':'';
  var dir=rtl?' direction="rtl" unicode-bidi="embed"':' direction="ltr"';
  var id='fa'+(FA_N++), G='url(#'+id+'g)';
  var tx=function(v){ if(v==null) return ''; if(typeof v==='string') return v; return v[L]||v.en; };
  var o='<g fill="none" stroke="none" stroke-width="1">';
  o+='<defs><linearGradient id="'+id+'g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#C09020"/><stop offset=".6" stop-color="#E0A828"/><stop offset="1" stop-color="#F5C840"/></linearGradient>';
  o+='<linearGradient id="'+id+'x" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F5C840"/><stop offset=".55" stop-color="#E8B830"/><stop offset="1" stop-color="#C09020"/></linearGradient><radialGradient id="'+id+'f" cx=".5" cy=".5" r=".5"><stop offset=".86" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>';
  o+='<linearGradient id="'+id+'e"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".06" stop-color="#fff"/><stop offset=".94" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>';
  o+='<linearGradient id="'+id+'t" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".08" stop-color="#fff"/><stop offset="1" stop-color="#fff"/></linearGradient>';
  /* 3SDS ground: navy vignette, warm gold floor light, gold hairline frame */
  o+='<radialGradient id="'+id+'v" cx=".6" cy=".52" r=".78"><stop offset=".55" stop-color="#0A1628" stop-opacity="0"/><stop offset="1" stop-color="#0A1628" stop-opacity=".55"/></radialGradient>';
  o+='<linearGradient id="'+id+'w" x2="0" y2="1"><stop offset=".72" stop-color="#E0A828" stop-opacity="0"/><stop offset="1" stop-color="#E0A828" stop-opacity=".12"/></linearGradient>';
  o+='<radialGradient id="'+id+'s" cx=".62" cy=".42" r=".5"><stop offset="0" stop-color="#3A5A8C" stop-opacity=".22"/><stop offset="1" stop-color="#3A5A8C" stop-opacity="0"/></radialGradient></defs>';
  o+='<rect x="0" y="0" width="200" height="130" fill="#152441"/>';
  var img=function(name,t,extra){
    t=t||[0,1]; var s=t[1], w=200*s, h=130*s, x=t[0], y=130-h-(t[2]||0), r='';
    if(s<1){ /* smaller picture: soft edges melt into the navy ground; the bottom stays on the floor */
      r+='<mask id="'+id+name+'m" maskUnits="userSpaceOnUse" x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'"><rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" fill="url(#'+id+'e)"/></mask>';
      r+='<mask id="'+id+name+'n" maskUnits="userSpaceOnUse" x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'"><rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" fill="url(#'+id+'t)"/></mask>';
      r+='<g'+(extra||'')+'><g mask="url(#'+id+name+'m)"><g mask="url(#'+id+name+'n)"><image href="'+FA_IMG+name+FA_EXT+'" x="'+x+'" y="'+y.toFixed(2)+'" width="'+w.toFixed(2)+'" height="'+h.toFixed(2)+'" preserveAspectRatio="none"/></g></g></g>';
    } else r+='<g'+(extra||'')+'><image href="'+FA_IMG+name+FA_EXT+'" x="0" y="0" width="200" height="130" preserveAspectRatio="none"/></g>';
    return r;
  };
  var ov='<rect width="200" height="130" fill="url(#'+id+'s)" style="mix-blend-mode:screen"/><rect width="200" height="130" fill="url(#'+id+'w)" style="mix-blend-mode:screen"/><rect width="200" height="130" fill="url(#'+id+'v)"/>';
  var ring=function(cx,cy,ic,pulse){
    var s='<g transform="translate('+cx+' '+cy+') scale(.84)">';
    s+='<circle r="11.7" fill="#0A1628" fill-opacity=".92"/>';
    s+='<circle r="10.9" stroke="'+G+'" stroke-width="1.7">'+(pulse&&mv?'<animate attributeName="stroke-width" values="1.7;2.9;1.7" dur="1.6s" repeatCount="indefinite"/>':'')+'</circle>';
    if(ic.charAt(0)==='#'){ var t=ic.slice(1), fs=t.length>3?6.6:(t.length>2?8:9.6);
      s+='<text x="0" y="'+(fs*.36).toFixed(2)+'" text-anchor="middle" fill="'+FA_GOLD+'" font-family="'+FA_FONT+'" font-size="'+fs+'" font-weight="800" direction="ltr">'+t+'</text>';
    } else if(ic==='clock'&&mv){
      s+='<g stroke="'+FA_GOLD+'" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle r="5.9"/><path d="M0 0V-3.8" stroke-width="1.3"><animateTransform attributeName="transform" type="rotate" values="0;360" dur="4s" repeatCount="indefinite"/></path><path d="M0 0L2.4 1.6" stroke-width="1.3"/></g>';
    } else s+='<g stroke="'+FA_GOLD+'" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'+FA_IC[ic]+'</g>';
    return s+'</g>';
  };
  var line=function(x,y,t,fs,c){
    return '<text x="'+x+'" y="'+y.toFixed(2)+'" text-anchor="middle" fill="'+(c===FA_GOLD?'url(#'+id+'x)':c)+'" font-family="'+FF+'" font-size="'+fs+'" font-weight="'+(c===FA_GOLD?900:800)+'"'+dir+' stroke="#0A1628" stroke-width="1.4" stroke-opacity=".7" paint-order="stroke">'+t+'</text>';
  };
  var FA=9.2, FB=10.4, LY=17.6, FF=ar?FA_FONT_AR:FA_FONT; /* two fixed type sizes on every card */
  var tw=function(t,fs){ var w=0; for(var i=0;i<t.length;i++){ var ch=t.charAt(i);
      w+=/[\u0600-\u06FF]/.test(ch)?.62:/[\u0590-\u05FF]/.test(ch)?.6:/[A-Z]/.test(ch)?.66:/[0-9]/.test(ch)?.58:ch===' '?.27:/[.,:'’?]/.test(ch)?.3:.54; }
    return w*fs; };
  var callout=function(c){
    var k=c.k||1, s=''; if(mir){ c=Object.assign({},c,{x:200-c.x}); }
    /* keep every line inside the card: slide the callout in from the edge instead of shrinking the type */
    var hw=Math.max(tw(tx(c.a)||'',FA),tw(tx(c.b)||'',c.bw?FA:FB))/2+1.5;
    if(c.x-hw<6) c=Object.assign({},c,{x:Math.min(100,6+hw)}); else if(c.x+hw>194) c=Object.assign({},c,{x:Math.max(100,194-hw)});
    if(c.ic) s+=ring(c.x,c.y,c.ic,c.p);
    var a=tx(c.a), b=tx(c.b), fa=FA, fb=(c.bw?FA:FB), y=c.y+LY+(c.ic?1.4:-6);
    var ca=c.ag?FA_GOLD:FA_INK, cb=FA_GOLD;
    if(a){ s+=line(c.x,y,a,fa,ca); y+=(b?fb+1.2:0); }
    if(b) s+=line(c.x,y,b,fb,cb);
    return s;
  };
  if(S.anim&&mv){ /* two pictures that take turns (choking: back blows, then thrusts) */
    var A=S.anim, D=A.dur+'s';
    o+='<g'+MX+'>'+img(A.a,A.ta)+'<animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;.42;.5;.92;1" dur="'+D+'" repeatCount="indefinite"/></g>';
    o+='<g opacity="0"'+MX+'>'+img(A.b,A.tb)+'<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;.42;.5;.92;1" dur="'+D+'" repeatCount="indefinite"/></g>'+ov;
    o+='<g>'+(A.ca||[]).map(callout).join('')+'<animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;.42;.5;.92;1" dur="'+D+'" repeatCount="indefinite"/></g>';
    o+='<g opacity="0">'+(A.cb||[]).map(callout).join('')+'<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;.42;.5;.92;1" dur="'+D+'" repeatCount="indefinite"/></g>';
  } else if(!S.img&&S.big){ var bx=rtl?62:138; /* no picture yet: one large gold icon, never mirrored so numbers read right */
    o+=ov+'<circle cx="'+bx+'" cy="60" r="46" fill="#E0A828" fill-opacity=".06"/><circle cx="'+bx+'" cy="60" r="38" stroke="'+G+'" stroke-width=".6" stroke-opacity=".45"/>'
      +'<g transform="translate('+bx+' 60) scale(2.7)">'+ring(0,0,S.big,false)+'</g>';
  } else { o+='<g'+MX+'>'+img(S.img,S.t)+'</g>'+ov; if(S.anim) o+=(S.anim.ca0||[]).map(callout).join(''); }
  if(S.pre) o+='<g'+MX+'>'+S.pre(mv,G,id)+'</g>';
  o+=(S.c||[]).map(callout).join('');
  if(S.post) o+='<g'+MX+'>'+S.post(mv,G,id)+'</g>';
  o+='<rect x=".9" y=".9" width="198.2" height="128.2" rx="5" stroke="'+G+'" stroke-width="1.6" stroke-opacity=".9"/>';
  o+='<rect x="124.2" y="118.8" width="72.6" height="9.8" rx="4.9" fill="#0A1628" fill-opacity=".82" stroke="'+G+'" stroke-width=".5" stroke-opacity=".7"/><text x="160.5" y="125.8" text-anchor="middle" fill="#E6ECF6" font-family="'+FA_FONT+'" font-size="6.2" font-weight="800" direction="ltr">© SH✡MER 3Shamrocks</text>';
  return o+'</g>';
}

/* AED pads on his bare chest, wires to the machine (drawn by hand, step 8) */
function faPads(mv){
  /* one pad below his right collarbone, one on his left side below the armpit */
  var pad=function(cx,cy,r){ return '<g transform="rotate('+r+' '+cx+' '+cy+')"><rect x="'+(cx-4.1)+'" y="'+(cy-2.7)+'" width="8.2" height="5.4" rx="1.3" fill="#F4F6FA" stroke="#0A1628" stroke-width=".6"/><path d="M'+(cx-.8)+' '+(cy-1.6)+'l1.4 1.6-1.2.4 1.2 1.4" stroke="#C09020" stroke-width=".6" fill="none" stroke-linejoin="round"/></g>'; };
  var s='<g stroke-linecap="round" fill="none">';
  s+='<path d="M154 98C160 90 172 84 183 80" stroke="#1B2433" stroke-width="1.1"/><path d="M135 102C146 92 168 85 186 80.6" stroke="#1B2433" stroke-width="1.1"/>';
  s+=pad(152.5,100.2,-6)+pad(134,104.6,10);
  return s+'</g>';
}
/* dotted leader in the step 4 style */
function faLead(x1,y1,x2,y2){
  return '<path d="M'+x1+' '+y1+'L'+x2+' '+y2+'" stroke="#F5C840" stroke-width="1.3" stroke-linecap="round" stroke-dasharray=".01 2.6"/><circle cx="'+x2+'" cy="'+y2+'" r="2.1" fill="#F5C840" stroke="#0A1628" stroke-width="1"/>';
}

var W101={he:'חייגו',ar:'اتصل',en:'Call'};
var FA_CALL=[8,.94];
var FA_SCENES={
 cpr:[
  /* 31 Dec: picture c1 read as hands on the chest at the check step; no-picture mode until the redraw (hands on the shoulders) */
  {big:'shout',c:[{x:34,y:13,ic:'shout',a:{he:'בדקו',ar:'افحص',en:'Check'},b:{he:'תגובה',ar:'الاستجابة',en:'response'}},
               {x:34,y:57,ic:'breath',a:{he:'נושם',ar:'يتنفس',en:'Breathing'},b:{he:'כרגיל?',ar:'طبيعيًا؟',en:'normally?'},k:.9}]},
  {img:'c2',c:[{x:40,y:13,ic:'#101',p:1,a:W101,b:{he:'על רמקול',ar:'على مكبّر الصوت',en:'on speaker'}},
               {x:40,y:57,ic:'aed',a:{he:'שלחו להביא',ar:'أرسل لإحضار',en:'Send for'},b:{he:'מכשיר החייאה',ar:'جهاز الصدمات',en:'an AED'},bw:1}]},
  {img:'c3',c:[{x:164,y:13,ic:'target',k:.92,a:{he:'החצי התחתון',ar:'النصف السفلي',en:'Lower half'},b:{he:'של עצם החזה',ar:'من عظم القص',en:'of breastbone'},fb:9.4},
               {x:164,y:55,ic:'push',a:{he:'5-6 ס"מ, חזק',ar:'5-6 سم، بقوة',en:'Push 5-6 cm'},b:{he:'100-120 בדקה',ar:'100-120 بالدقيقة',en:'100-120 a minute'},bw:1}]},
  null,null,
  {img:'c6',c:[{x:30,y:13,ic:'#30:2',a:{he:'יש הכשרה?',ar:'مدرَّب؟',en:'Trained?'},b:{he:'הוסיפו הנשמות',ar:'أضف أنفاسًا',en:'add breaths'}},
               {x:30,y:57,ic:'push',a:{he:'אין הכשרה?',ar:'غير مدرَّب؟',en:'Not trained?'},b:{he:'רק לחיצות',ar:'ضغط فقط',en:'push only'},bw:1}]},
  null,
  {img:'c8',keep:1,t:[42,.8,8],
   c:[{x:36,y:13,ic:'aed',p:1,a:{he:'הקשיבו למכשיר',ar:'اتبع الجهاز',en:'Follow the AED'},b:{he:'אל תגעו כשמורה',ar:'لا تلمس عند الطلب',en:'hands off when told'},fb:8.2},
      {x:36,y:57,ic:'pads',a:{he:'2 מדבקות',ar:'لاصقتان',en:'2 pads'},b:{he:'על חזה חשוף',ar:'على صدر عارٍ',en:'bare chest'},fb:8.2,bw:1}]},
  {img:'c9',t:[28,.86,8],c:[{x:30,y:13,ic:'ems',k:.9,a:{he:'המשיכו עד',ar:'استمر حتى',en:'Keep going'},b:{he:'שמגיע צוות',ar:'يصل الإسعاف',en:'until EMS'}},
               {x:28,y:57,ic:'eye',a:{he:'או עד',ar:'أو حتى',en:'or until'},b:{he:'שמתעורר',ar:'يستيقظ',en:'they wake'},bw:1}]}
 ],
 choke:[
  {img:'k1',t:[-36,.88,6],c:[{x:164,y:13,ic:'shout',a:{he:'שאלו',ar:'اسأل',en:'Ask'},b:{he:'אתה נחנק?',ar:'هل تختنق؟',en:'Choking?'}},
                          {x:164,y:57,ic:'cough',a:{he:'משתעל?',ar:'يسعل؟',en:'Coughing?'},b:{he:'תנו להשתעל',ar:'دعه يسعل',en:'let them cough'},fb:9.4}]},
  {img:'k2',t:[12,.94],c:[{x:34,y:13,ic:'#101',a:{he:'מישהו מחייג',ar:'ليتصل أحدهم',en:'Someone calls'}},
                          {x:34,y:44,ic:'#5',p:1,a:{he:'מכות גב',ar:'ضربات ظهر',en:'Back blows'},b:{he:'עד 5',ar:'حتى 5',en:'up to 5'}}]},
  {img:'k3',t:[24,.88,8],c:[{x:31,y:13,ic:'#5',p:1,k:.94,a:{he:'לחיצות בטן',ar:'ضغطات البطن',en:'Belly thrusts'},fa:8.4,b:{he:'עד 5',ar:'حتى 5',en:'up to 5'}},
                         {x:31,y:57,ic:'target',a:{he:'מעל הטבור',ar:'فوق السرة',en:'Above navel'},b:{he:'פנימה ומעלה',ar:'للداخل والأعلى',en:'in and up'},fa:8,fb:8}]},
  {img:'k2',t:[12,.94],
   anim:{dur:4.8,a:'k2',ta:[12,.94],b:'k3',tb:[24,.9],
     ca:[{x:30,y:13,ic:'#5',p:1,a:{he:'מכות גב',ar:'ضربات ظهر',en:'Back blows'},b:{he:'עד 5',ar:'حتى 5',en:'up to 5'}}],
     cb:[{x:30,y:13,ic:'#5',p:1,a:{he:'לחיצות בטן',ar:'ضغطات البطن',en:'Belly thrusts'},b:{he:'עד 5',ar:'حتى 5',en:'up to 5'}}],
     ca0:[{x:30,y:13,ic:'#5+5',a:{he:'גב ואז בטן',ar:'ظهر ثم بطن',en:'Back, then belly'},b:{he:'5 ועוד 5',ar:'5 ثم 5',en:'5 and 5'}}]},
   c:[{x:30,y:59,ic:'#101',a:{he:'איבד הכרה?',ar:'فقد الوعي؟',en:'Passes out?'},b:{he:'101, ואז החייאה',ar:'101 ثم إنعاش',en:'101, then CPR'},bw:1}]},
  {img:'k5',t:[10,.86],c:[{x:34,y:13,ic:'#5+5',p:1,a:{he:'5 מכות גב',ar:'5 ضربات ظهر',en:'5 back blows'},b:{he:'5 לחיצות חזה',ar:'5 ضغطات صدر',en:'5 chest pushes'}},
                           {x:34,y:57,ic:'no',a:{he:'בלי לחיצות',ar:'بدون ضغطات',en:'No belly'},b:{he:'בטן',ar:'البطن',en:'thrusts'}}]},
  null
 ],
 bleed:[
  {img:'bcall',t:[10,.88,9],c:[{x:28,y:13,ic:'#101',p:1,a:W101,b:'101'},{x:28,y:57,ic:'press',a:{he:'לחצו',ar:'اضغط',en:'Press'},b:{he:'תוך כדי שיחה',ar:'أثناء الاتصال',en:'while calling'},bw:1}]},
  {img:'b2',t:[40,.8],c:[{x:22,y:13,ic:'drop',p:1,a:{he:'לחצו',ar:'اضغط',en:'Press'},b:{he:'חזק',ar:'بقوة',en:'hard'}},
                         {x:22,y:57,ic:'press',a:{he:'אל',ar:'لا ترفع',en:'Don’t'},b:{he:'תרפו',ar:'يدك',en:'let go'},bw:1}]},
  {img:'b3',c:[{x:22,y:13,ic:'band',a:{he:'תחבושת',ar:'ضماد',en:'Bandage'},b:{he:'היטב',ar:'بإحكام',en:'firmly'}},
                         {x:22,y:57,ic:'plus',a:{he:'נספגה?',ar:'تشبّع؟',en:'Soaked?'},b:{he:'עוד אחת',ar:'أضف آخر',en:'add one'},bw:1}]},
  {img:'b4',t:[48,.77],c:[{x:28,y:13,ic:'strap',p:1,a:{he:'הלחץ לא עוצר?',ar:'الضغط لا يكفي؟',en:'Pressure fails?'},b:{he:'חוסם עורקים',ar:'عاصبة',en:'Tourniquet'}},
                         {x:26,y:57,ic:'no',a:{he:'לא על',ar:'ليس على',en:'Not on'},b:{he:'מפרק',ar:'مفصل',en:'a joint'},bw:1}]},
  {img:'b7',c:[{x:31,y:13,ic:'tag',p:1,a:{he:'רשמו',ar:'سجّل',en:'Write'},b:{he:'השעה על התגית',ar:'الوقت على الملصق',en:'time on tag'},fb:8.4},
                         {x:31,y:57,ic:'warn',a:{he:'השאירו הדוק,',ar:'أبقِها مشدودة،',en:'Keep it tight,'},b:{he:'אל תשחררו',ar:'لا تُرخِها',en:'don’t loosen'},bw:1}]},
  {img:'b6',t:[22,.9,8],c:[{x:30,y:13,ic:'blanket',a:{he:'שמרו חם',ar:'أبقِه دافئًا',en:'Keep warm'},b:{he:'והשגיחו',ar:'وراقبه',en:'and watch'}}]}
 ],
 burn:[
  {img:'u1',c:[{x:28,y:13,ic:'flame',p:1,a:{he:'עצרו, שכבו',ar:'قف، انبطح',en:'Stop, drop'},b:{he:'והתגלגלו',ar:'وتدحرج',en:'and roll'}},
               {x:28,y:57,ic:'bolt',a:{he:'חשמל?',ar:'كهرباء؟',en:'Electrical?'},b:{he:'נתקו',ar:'افصل التيار',en:'power off'},bw:1}]},
  {img:'u2',t:[16,.84,7],c:[{x:72,y:13,ic:'clock',a:{he:'מים זורמים',ar:'ماء جارٍ',en:'Running water'},b:{he:'לפחות 20 דקות',ar:'20 دقيقة على الأقل',en:'20+ min'},fa:8.8,fb:8.6}]},
  {img:'u3',c:[{x:30,y:13,ic:'ring',a:{he:'הסירו',ar:'انزع',en:'Remove'},b:{he:'תכשיטים',ar:'الحُلي',en:'jewelry'},fb:9.2}]},
  {img:'u4',c:[{x:28,y:13,ic:'film',a:{he:'ניילון נצמד',ar:'غلاف نايلون',en:'Cling film'},b:{he:'ברפיון',ar:'برفق',en:'loosely'}}]},
  {img:'call_burn',t:FA_CALL,c:[{x:28,y:13,ic:'#101',p:1,a:W101,b:'101'},{x:28,y:57,ic:'bolt',a:{he:'קשה, כימית',ar:'شديد، كيميائي',en:'Serious, chemical'},b:{he:'או חשמלית',ar:'أو كهربائي',en:'or electrical'},fa:8.4,fb:8.4,bw:1}]}
 ],
 heart:[
  {img:'h1',t:[40,.8],c:[{x:30,y:13,ic:'heart',p:1,a:{he:'לחץ בחזה',ar:'ضغط في الصدر',en:'Chest pressure'},b:{he:'לזרוע, ללסת',ar:'للذراع والفك',en:'to arm, jaw'}},
                         {x:30,y:57,ic:'breath',a:{he:'קוצר נשימה',ar:'ضيق تنفس',en:'Breathless'},b:{he:'זיעה קרה',ar:'عرق بارد',en:'cold sweat'},bw:1}]},
  {img:'h2',c:[{x:30,y:13,ic:'heartalert',p:1,a:{he:'גם בלי כאב',ar:'حتى بلا ألم',en:'Even without'},b:{he:'בחזה',ar:'في الصدر',en:'chest pain'}},
                          {x:30,y:57,ic:'breath',a:{he:'קוצר נשימה,',ar:'ضيق تنفس،',en:'Breathless,'},b:{he:'בחילה, עייפות',ar:'غثيان، إرهاق',en:'sick, very tired'},bw:1}]},
  {img:'call_heart',t:FA_CALL,c:[{x:28,y:13,ic:'#101',p:1,a:W101,b:'101'},{x:28,y:57,ic:'clock',a:{he:'כל דקה',ar:'كل دقيقة',en:'Every minute'},b:{he:'חשובה',ar:'مهمة',en:'counts'},fa:8.4,fb:9.4}]},
  {img:'h4',t:[12,.88,7],c:[{x:44,y:13,ic:'recline',a:{he:'חצי ישיבה',ar:'نصف جلوس',en:'Half sitting'},b:{he:'ברכיים כפופות',ar:'ركبتان مثنيتان',en:'knees bent'},fb:9.6}]},
  {img:'h5',c:[{x:30,y:13,ic:'pill',p:1,a:{he:'אספירין',ar:'أسبرين',en:'Aspirin'},b:{he:'300 מ״ג, ללעוס',ar:'300 ملغ، يُمضغ',en:'300 mg, chew'}},
               {x:30,y:57,ic:'no',a:{he:'לא אם יש רגישות',ar:'ليس عند الحساسية',en:'Not if allergic'},b:{he:'או דימום',ar:'أو النزيف',en:'or bleeding'},bw:1}]},
  null
 ]
 ,stroke:[
  {img:'s1',c:[{x:22,y:13,ic:'face',p:1,a:{he:'בקשו',ar:'اطلب',en:'Ask to'},b:{he:'חיוך',ar:'ابتسامة',en:'smile'}},
                         {x:22,y:57,ic:'droop',a:{he:'צד אחד',ar:'جانب',en:'One side'},b:{he:'צונח?',ar:'يتدلّى؟',en:'droops?'},bw:1,fa:8.6}]},
  {img:'s2',c:[{x:22,y:13,ic:'arms',p:1,a:{he:'הרימו',ar:'ارفع',en:'Raise'},b:{he:'ידיים',ar:'الذراعين',en:'both arms'},fb:8.6},
                         {x:22,y:57,ic:'armdrop',a:{he:'אחת',ar:'واحدة',en:'One arm'},b:{he:'צונחת?',ar:'تهبط؟',en:'drops?'},bw:1,fa:8.6}]},
  {img:'s4',c:[{x:22,y:13,ic:'speech',p:1,a:{he:'דיבור',ar:'كلام',en:'Slurred'},b:{he:'מעורפל?',ar:'متداخل؟',en:'speech?'},fb:9.4},
                         {x:22,y:57,ic:'swap',a:{he:'חזרו על',ar:'كرّر',en:'Repeat a'},b:{he:'משפט',ar:'جملة',en:'sentence'},bw:1,fa:8.6,fb:8.6}]},
  {img:'call_stroke',t:FA_CALL,c:[{x:28,y:13,ic:'#101',p:1,a:{he:'חייגו מיד',ar:'اتصل فورًا',en:'Call now'},b:'101'},{x:28,y:57,ic:'clock',a:{he:'רשמו מתי',ar:'سجّل متى',en:'Note when'},b:{he:'זה התחיל',ar:'بدأت',en:'it started'},fa:8.4,fb:9}]},
  {img:'s5',c:[{x:22,y:13,ic:'eye',a:{he:'הישארו',ar:'ابقَ',en:'Stay'},b:{he:'לידו',ar:'معه',en:'with them'},fb:9},
                         {x:22,y:57,ic:'no',a:{he:'בלי אוכל',ar:'لا طعام',en:'No food'},b:{he:'ושתייה',ar:'ولا شراب',en:'or drink'},bw:1,fa:8.6,fb:8.6}]},
  {img:'s6',t:[32,.9,4],c:[{x:33,y:13,ic:'breath',a:{he:'נושם?',ar:'يتنفس؟',en:'Breathing?'},b:{he:'על הצד',ar:'على جنبه',en:'on the side'},fb:9.6},
                {x:33,y:57,ic:'#101',a:{he:'לא נושם?',ar:'لا يتنفس؟',en:'Not breathing?'},b:FA_TXT.cpr,fa:8.4}]}
 ],
 allergy:[
  {img:'a1',c:[{x:32,y:13,ic:'pen',p:1,a:{he:'מזרק אפיפן',ar:'حقنة أدرينالين',en:'EpiPen'},b:{he:'עכשיו',ar:'الآن',en:'now'}}]},
  {img:'a2',c:[{x:32,y:13,ic:'target',p:1,a:{he:'ירך חיצונית',ar:'الفخذ الخارجي',en:'Outer thigh'},b:{he:'החזיקו לפי המזרק',ar:'ثبّته حسب الجهاز',en:'hold as pen says'}}]},
  {img:'call_allergy',t:FA_CALL,c:[{x:28,y:13,ic:'#101',p:1,a:W101,b:'101'},{x:30,y:57,ic:'speech',a:{he:'אמרו',ar:'قل',en:'Say'},b:{he:'אנפילקסיס',ar:'صدمة حساسية',en:'anaphylaxis'},fb:8}]},
  {img:'legs',c:[{x:32,y:13,ic:'legsup',p:1,a:{he:'שכיבה',ar:'استلقاء',en:'Lie down'},b:{he:'רגליים למעלה',ar:'ارفع ساقيه',en:'legs raised'},fb:9},
               {x:32,y:56,ic:'breath',a:{he:'קשה לנשום?',ar:'صعوبة تنفس؟',en:'Breathless?'},b:{he:'הושיבו אותו',ar:'أجلسه',en:'sit them up'},bw:1,fa:7.8,fb:8.4}]},
  {img:'a5',t:[8,.86,10],c:[{x:30,y:13,ic:'clock',p:1,a:{he:'אין שיפור',ar:'لا تحسّن',en:'No better'},b:{he:'תוך 5 דקות?',ar:'بعد 5 دقائق؟',en:'in 5 min?'},fa:8.2,fb:8},
                         {x:28,y:57,ic:'#2',a:{he:'מנה',ar:'جرعة',en:'Second'},b:{he:'שנייה',ar:'ثانية',en:'dose'}}]},
  {img:'b6',t:[22,.9,8],c:[{x:24,y:13,ic:'eye',a:{he:'הסימנים',ar:'قد تعود',en:'Symptoms'},b:{he:'יכולים לחזור',ar:'الأعراض',en:'can return'},fa:8.4,fb:8.2},
                         {x:24,y:57,ic:'steth',a:{he:'השגחה',ar:'مراقبة',en:'Medical'},b:{he:'רפואית',ar:'طبية',en:'check'},bw:1}]},
  null
 ],
 seizure:[
  {img:'z1',c:[{x:32,y:13,ic:'clock',p:1,a:{he:'שמרו על רוגע',ar:'ابقَ هادئًا',en:'Stay calm,'},b:{he:'רשמו את השעה',ar:'سجّل الوقت',en:'note the time'}},
               {x:32,y:57,ic:'warn',a:{he:'הזיזו רק',ar:'حرّكه فقط',en:'Move only'},b:{he:'אם בסכנה',ar:'عند الخطر',en:'if in danger'},bw:1,fa:8.6,fb:8.6}]},
  {img:'z3',t:[22,.88],c:[{x:32,y:13,ic:'pillow',p:1,a:{he:'רפדו',ar:'وسّد',en:'Cushion'},b:{he:'את הראש',ar:'الرأس',en:'the head'}},
               {x:32,y:57,ic:'no',a:{he:'שום דבר לפה,',ar:'لا شيء في الفم،',en:'Nothing in mouth,'},b:{he:'ואל תרסנו',ar:'ولا تقيّده',en:'don’t hold down'},bw:1}]},
  {img:'z2',c:[{x:34,y:13,ic:'clear',a:{he:'הרחיקו',ar:'أبعد',en:'Clear away'},b:{he:'חפצים מסוכנים',ar:'الأشياء الخطرة',en:'dangers'},fb:8.8}]},
  {img:'z4',c:[{x:34,y:13,ic:'clock',p:1,a:{he:'מדדו',ar:'احسب',en:'Time'},b:{he:'כמה זמן',ar:'مدة النوبة',en:'the seizure'},fb:9.6},
               {x:34,y:57,ic:'#101',a:{he:'מעל 5 דקות?',ar:'أكثر من 5 دقائق؟',en:'Over 5 min?'},b:{he:'חייגו 101',ar:'اتصل 101',en:'Call 101'},bw:1,fa:8.6}]},
  {img:'rec',t:[40,.8],c:[{x:33,y:13,ic:'breath',a:{he:'נושם?',ar:'يتنفس؟',en:'Breathing?'},b:{he:'על הצד',ar:'على جنبه',en:'on the side'},fb:9.6},
                {x:33,y:57,ic:'#101',a:{he:'לא נושם?',ar:'لا يتنفس؟',en:'Not breathing?'},b:FA_TXT.cpr,fa:8.4}]},
  {img:'z6',c:[{x:33,y:13,ic:'eye',a:{he:'הישארו',ar:'ابقَ معه',en:'Stay until'},b:{he:'עד שמתאושש',ar:'حتى يتعافى',en:'they recover'},fb:9}]}
 ],
 drown:[
  {img:'d1',c:[{x:34,y:13,ic:'buoy',p:1,a:{he:'הושיטו או זרקו',ar:'مدّ أو ارمِ',en:'Reach or throw'},b:{he:'אל תקפצו',ar:'لا تقفز',en:'don’t jump in'},fa:8.6,fb:9}]},
  {img:'d2',c:[{x:22,y:13,ic:'pull',p:1,a:{he:'הוציאו',ar:'أخرجه',en:'Pull them'},b:{he:'מהמים',ar:'من الماء',en:'out'},fa:8.8,fb:9},
                         {x:22,y:57,ic:'shield',a:{he:'מהר',ar:'بسرعة',en:'Fast'},b:{he:'ובבטחה',ar:'وأمان',en:'and safe'},bw:1,fb:9}]},
  {img:'call_drown',t:FA_CALL,c:[{x:28,y:13,ic:'#101',p:1,a:W101,b:'101'},{x:28,y:57,ic:'speaker',a:{he:'על רמקול',ar:'شغّل',en:'On speaker'},b:{he:'',ar:'مكبّر الصوت',en:''},fa:8.4,fb:8.4,bw:1}]},
  {img:'c6',c:[{x:36,y:13,ic:'#5',p:1,a:{he:'לא נושם?',ar:'لا يتنفس؟',en:'Not breathing?'},b:{he:'5 הנשמות קודם',ar:'5 أنفاس أولًا',en:'5 breaths first'},fa:8.4,fb:8.4},
               {x:36,y:57,ic:'push',a:{he:'ואז',ar:'ثم',en:'Then'},b:FA_TXT.cpr,bw:1}]},
  {img:'rec',t:[40,.8],c:[{x:33,y:13,ic:'breath',a:{he:'נושם?',ar:'يتنفس؟',en:'Breathing?'},b:{he:'על הצד',ar:'على جنبه',en:'on the side'},fb:9.6},
                {x:33,y:57,ic:'eye',a:{he:'והשגיחו',ar:'وراقبه',en:'and watch'},bw:1}]},
  {img:'c3',c:[{x:164,y:13,ic:'push',p:1,a:{he:'30 לחיצות',ar:'30 ضغطة',en:'30 pushes'},b:{he:'2 הנשמות',ar:'نفَسان',en:'2 breaths'},fa:8.4},
               {x:164,y:55,ic:'eye',a:{he:'עד שמגיעה',ar:'حتى تصل',en:'until help'},b:{he:'עזרה',ar:'المساعدة',en:'arrives'},bw:1}]}
 ],
 shock:[
  {img:'call_shock',t:FA_CALL,c:[{x:28,y:13,ic:'#101',p:1,a:W101,b:'101'},{x:28,y:57,ic:'warn',a:{he:'הלם',ar:'الصدمة',en:'Shock is'},b:{he:'מסכן חיים',ar:'خطيرة جدًا',en:'an emergency'},fa:8.4,fb:7.4,bw:1}]},
  {img:'b2',t:[40,.8],c:[{x:22,y:13,ic:'drop',p:1,a:{he:'עצרו',ar:'أوقف',en:'Stop the'},b:{he:'דימום',ar:'النزيف',en:'bleeding'},fb:9.2},
                         {x:22,y:57,ic:'press',a:{he:'לחצו',ar:'اضغط',en:'Press'},b:{he:'חזק',ar:'بقوة',en:'hard'},bw:1}]},
  {img:'sh3',c:[{x:30,y:13,ic:'lie',p:1,a:{he:'השכיבו',ar:'أضجِعه',en:'Lay them'},b:{he:'על הגב',ar:'على ظهره',en:'down'}}]},
  {img:'legs',c:[{x:32,y:13,ic:'legsup',p:1,a:{he:'רגליים',ar:'الساقان',en:'Legs up'},b:{he:'מעל הלב',ar:'فوق القلب',en:'above heart'},fb:9.6},
                 {x:32,y:57,ic:'no',a:{he:'לא אם פצוע',ar:'لا عند إصابة',en:'Not if hurt'},b:{he:'או קשה לנשום',ar:'أو ضيق نفَس',en:'or breathless'},bw:1,fa:8,fb:8}]},
  {img:'sh5',c:[{x:32,y:13,ic:'blanket',p:1,a:{he:'שמרו חם',ar:'أبقِه دافئًا',en:'Keep warm'},b:{he:'כסו אותו',ar:'غطّه',en:'cover them'},fb:9.6}]},
  {img:'sh6',c:[{x:24,y:13,ic:'collar',a:{he:'שחררו',ar:'فكّ',en:'Loosen'},b:{he:'בגדים',ar:'الملابس',en:'clothes'}},
                         {x:24,y:57,ic:'eye',a:{he:'הרגיעו',ar:'طمئنه',en:'Calm and'},b:{he:'והשגיחו',ar:'وراقبه',en:'watch'},bw:1}]}
 ],
 faint:[
  {img:'f1',c:[{x:36,y:13,ic:'dizzy',p:1,a:{he:'מרגישים עילפון?',ar:'تشعر بالإغماء؟',en:'Feeling faint?'},b:{he:'שבו או שכבו',ar:'اجلس أو استلقِ',en:'sit or lie down'},fa:8.4,fb:9}]},
  {img:'legs',c:[{x:36,y:13,ic:'legsup',p:1,a:{he:'על הגב',ar:'على ظهره',en:'On the back'},b:{he:'רגליים מורמות',ar:'الساقان مرفوعتان',en:'legs raised'},fb:8}]},
  {img:'f3',c:[{x:36,y:13,ic:'collar',a:{he:'שחררו',ar:'فكّ',en:'Loosen'},b:{he:'בגד צמוד',ar:'ملابس ضيّقة',en:'tight clothes'},fb:8.8}]},
  /* 31 Dec: c1 shows the check for a response, not for breathing; no-picture mode until a breathing-check picture exists */
  {big:'breath',c:[{x:34,y:13,ic:'breath',a:{he:'בדקו',ar:'افحص',en:'Check'},b:{he:'נשימה',ar:'التنفس',en:'breathing'}},
               {x:34,y:57,ic:'#101',p:1,a:{he:'אם לא,',ar:'وإلا',en:'If not,'},b:FA_TXT.cpr}]},
  {img:'f5',c:[{x:30,y:13,ic:'standup',p:1,a:{he:'קמים',ar:'انهض',en:'Get up'},b:{he:'לאט',ar:'ببطء',en:'slowly'}}]}
 ],
 call:[
  {img:'call',t:FA_CALL,c:[{x:24,y:12,ic:'#101',p:1,b:{he:'מד״א',ar:'الإسعاف',en:'Ambulance'}},
                         {x:24,y:52,ic:'#100',b:{he:'משטרה',ar:'الشرطة',en:'Police'}},
                         {x:24,y:92,ic:'#102',b:{he:'כבאות',ar:'الإطفاء',en:'Fire'}}]},
  {img:'call_heart',t:FA_CALL,c:[{x:28,y:13,ic:'speech',p:1,a:{he:'ענו על',ar:'أجب عن',en:'Answer'},b:{he:'כל שאלה',ar:'كل سؤال',en:'every question'}}]},
  {img:'call_stroke',t:FA_CALL,c:[{x:30,y:13,ic:'pin',p:1,a:{he:'כתובת מלאה',ar:'العنوان كاملًا',en:'Full address'},b:{he:'וטלפון',ar:'ورقم الهاتف',en:'and phone'}},
                                {x:30,y:57,ic:'speech',a:{he:'מה קרה',ar:'ماذا حدث',en:'What happened,'},b:{he:'וכמה נפגעים',ar:'وكم مصابًا',en:'how many hurt'},bw:1}]},
  {img:'call_shock',t:FA_CALL,c:[{x:28,y:13,ic:'clock',p:1,a:{he:'הישארו',ar:'ابقَ',en:'Stay on'},b:{he:'על הקו',ar:'على الخط',en:'the line'}},
                               {x:28,y:57,ic:'ask',a:{he:'עשו מה',ar:'نفّذ ما',en:'Do what'},b:{he:'שאומרים לכם',ar:'يقولونه لك',en:'they say'},bw:1}]},
  {img:'c9',t:[28,.86,8],c:[{x:30,y:13,ic:'ems',p:1,a:{he:'שלחו מישהו',ar:'أرسل شخصًا',en:'Send someone'},b:{he:'לכוון את הצוות',ar:'لإرشاد الفريق',en:'to guide them'}}]},
  {img:'c2',c:[{x:40,y:13,ic:'speaker',p:1,a:{he:'רמקול',ar:'مكبّر الصوت',en:'Speaker on'},b:{he:'ידיים חופשיות',ar:'يداك حرّتان',en:'hands free'}}]}
 ],
 ptsd:[
  {big:'eye',c:[{x:46,y:13,ic:'breath',a:{he:'נשימה מהירה,',ar:'تنفّس سريع،',en:'Fast breathing,'},b:{he:'רעד, קיפאון',ar:'ارتجاف، تجمّد',en:'shaking, freezing'},bw:1},
                {x:46,y:60,a:{he:'זהו',ar:'تعرّف على',en:'Notice'},b:{he:'את הסימנים',ar:'العلامات',en:'the signs'}}]},
  {big:'speech',c:[{x:46,y:13,ic:'hands',a:{he:'גשו בשקט',ar:'اقترب بهدوء',en:'Come calmly,'},b:{he:'ואמרו את שמכם',ar:'وقل اسمك',en:'say your name'},bw:1},
                   {x:46,y:60,ic:'no',a:{he:'לא לגעת',ar:'لا تلمس',en:'No touching'},b:{he:'בלי רשות',ar:'دون إذن',en:'without asking'},bw:1}]},
  {big:'shield',c:[{x:46,y:13,a:{he:'לאט, במשפטים',ar:'ببطء وبجُمل',en:'Slow, short'},b:{he:'קצרים',ar:'قصيرة',en:'sentences'}},
                   {x:46,y:52,a:{he:'"אני כאן.',ar:'"أنا هنا.',en:'"I am here.'},b:{he:'את/ה בטוח/ה"',ar:'أنت بأمان"',en:'You are safe."'}}]},
  {big:'#5',c:[{x:46,y:13,a:{he:'עגנו במציאות',ar:'ثبّته في الواقع',en:'Ground them'},b:'5-4-3-2-1'},
               {x:46,y:52,ic:'eye',a:{he:'רואים, נוגעים,',ar:'يرى، يلمس،',en:'See, touch,'},b:{he:'שומעים, מריחים',ar:'يسمع، يشمّ',en:'hear, smell'},bw:1}]},
  {big:'breath',c:[{x:46,y:13,a:{he:'שאיפה 4',ar:'شهيق 4',en:'In for 4'},b:{he:'החזקה 4, נשיפה 6',ar:'حبس 4، زفير 6',en:'hold 4, out 6'}},
                   {x:46,y:56,ic:'hands',a:{he:'נשמו',ar:'تنفّس',en:'Breathe'},b:{he:'יחד',ar:'معه',en:'together'}}]},
  {big:'quiet',c:[{x:46,y:13,a:{he:'מקום שקט',ar:'مكان هادئ',en:'A quiet place'},b:{he:'פחות רעש ואור',ar:'ضجيج وضوء أقل',en:'less noise, light'}}]},
  {big:'no',c:[{x:46,y:13,a:{he:'לא להתווכח',ar:'لا تجادل',en:'Don\'t argue'},b:{he:'לא "תירגע/י"',ar:'لا تقل "اهدأ"',en:'no "calm down"'}}]},
  {big:'ask',c:[{x:46,y:13,a:{he:'שאלו ישירות',ar:'اسأل مباشرة',en:'Ask directly'},b:{he:'וברוגע',ar:'وبهدوء',en:'and calmly'}},
                {x:46,y:56,ic:'#1201',p:1,a:{he:'ער״ן',ar:'عيران',en:'ERAN'},b:'1201'}]},
  {big:'clock',c:[{x:46,y:13,a:{he:'הישארו איתו/ה',ar:'ابقَ معه',en:'Stay with them'},b:{he:'עד שמגיעה עזרה',ar:'حتى تصل المساعدة',en:'until help comes'}}]}
 ],
 bone:[
  {img:'o1',c:[{x:22,y:13,ic:'drop',p:1,a:{he:'עצרו',ar:'أوقف',en:'Stop'},b:{he:'דימום',ar:'النزيف',en:'bleeding'},fb:9},
                         {x:24,y:57,ic:'band',a:{he:'כסו',ar:'غطِّ بقماش',en:'Cover it'},b:{he:'בבד נקי',ar:'نظيف',en:'clean'},bw:1,fa:7.4,fb:8}]},
  {img:'o3',t:[18,.86],c:[{x:30,y:13,ic:'splint',p:1,a:{he:'בלי',ar:'لا',en:'Keep it'},b:{he:'תזוזה',ar:'تحريك',en:'still'}},
               {x:30,y:57,ic:'#101',a:{he:'צוואר או גב?',ar:'الرقبة أو الظهر؟',en:'Neck or back?'},b:{he:'חייגו 101 מיד',ar:'اتصل 101 فورًا',en:'Call 101 now'},bw:1,fa:8.4,fb:8.6}]},
  {img:'o2',c:[{x:32,y:13,ic:'splint',p:1,a:{he:'קבעו',ar:'ثبّته',en:'Support it'},b:{he:'כמו שהוא',ar:'كما هو',en:'as it lies'}}]},
  {img:'o4',c:[{x:30,y:13,ic:'ice',p:1,a:{he:'קרח במגבת',ar:'ثلج بمنشفة',en:'Ice in a towel'},b:{he:'לא על העור',ar:'ليس على الجلد',en:'not on skin'},fa:8.8,fb:9}]},
  {img:'call_bone',t:FA_CALL,c:[{x:28,y:13,ic:'#101',p:1,a:W101,b:'101'},{x:28,y:57,ic:'spine',a:{he:'פציעה קשה',ar:'إصابة خطيرة',en:'Serious or'},b:{he:'או גב',ar:'أو الظهر',en:'spine injury'},fa:8.4,fb:8.4,bw:1}]},
  {img:'o5',c:[{x:36,y:13,ic:'ice',p:1,a:{he:'נקע? מנוחה,',ar:'التواء؟ راحة،',en:'Sprain? Rest,'},b:{he:'קרח, חבישה, הרמה',ar:'ثلج، ربط، رفع',en:'ice, wrap, raise'},fa:8.8,fb:8.6}]}
 ]
};
/* scene functions in the shape the guide expects: f(stepNumber) -> svg inner */
function faArt(card,i){
  return function(num){
    var L=(typeof gdLang==='function')?gdLang():'he';
    var mv=!(typeof window!=='undefined'&&window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches);
    if(FA_SCENES[card][i]===null&&typeof scFF4f==='function') return scFF4f(L,mv);
    var out=faScene(FA_SCENES[card][i],L,mv);
    num=String(num||'101'); if(/^\d{2,4}$/.test(num)&&num!=='101') out=out.replace(/>101</g,'>'+num+'<');  /* local ambulance number abroad */
    /* v471: abroad, every number in the picture is the local one (police, fire, and inside a sentence); 1201 works only in Israel */
    try{ if(typeof emIsIL==='function'&&!emIsIL()&&typeof emLocalize==='function')
      out=out.replace(/>1201</g,'>'+num+'<').replace(/>(ERAN|ער״ן|عيران)</g,'>'+(L==='he'?W101.he:L==='ar'?W101.ar:W101.en)+'<').replace(/>([^<]*\d[^<]*)</g,function(m,t){ return '>'+emLocalize(t)+'<'; }); }catch(e){}
    return out;
  };
}
if(typeof module!=='undefined') module.exports={faScene:faScene,FA_SCENES:FA_SCENES};
