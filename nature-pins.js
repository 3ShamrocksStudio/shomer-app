/* © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
   Nature report pins for the Command map, on the app's own pin (shomer-pins.js: same teardrop,
   same glyph set, generated from shomer.html). The app has no Nature pin types of its own yet, so
   each Nature type borrows the app's glyph for that meaning: paw (the app's animal glyph and colour),
   fire (the app's fire glyph and colour), clipboard (the app's "report" glyph) for dumping,
   pollution and reserve hazards. When the app adds its own Nature types to its TYPES table,
   tools/sync-pins.js carries them into shomer-pins.js and those win: nothing here overrides a type
   the app already defines. Load after shomer-pins.js. */
(function () {
  'use strict';
  var P = window.SHOMER_PINS; if (!P || !P.TYPES) return;
  var NAT = {
    animal_injured: { color: '#B0489E', icon: 'paw', he: 'חיה פצועה', en: 'Injured animal' },
    animal_abuse:   { color: '#B0489E', icon: 'paw', he: 'התעללות בבעל חיים', en: 'Animal abuse' },
    animal:         { color: '#B0489E', icon: 'paw', he: 'בעל חיים', en: 'Animal' },
    rabies_animal:  { color: '#B0489E', icon: 'paw', he: 'כלבת, חיה מסוכנת', en: 'Rabies, dangerous animal' },
    wildfire:       { color: '#D9480F', icon: 'fire', he: 'שריפת חורש', en: 'Forest fire' },
    dumping:        { color: '#8A7A1E', icon: 'clipboard', he: 'השלכת פסולת', en: 'Illegal dumping' },
    pollution:      { color: '#2A8C99', icon: 'clipboard', he: 'זיהום', en: 'Pollution' },
    reserve_hazard: { color: '#2E8B57', icon: 'clipboard', he: 'מפגע בשמורה', en: 'Hazard in a reserve' },
    envhaz:         { color: '#2E8B57', icon: 'clipboard', he: 'מפגע סביבתי', en: 'Environmental hazard' }
  };
  Object.keys(NAT).forEach(function (k) {
    if (P.TYPES[k] || !P.glyph(NAT[k].icon)) return;
    P.TYPES[k] = { color: NAT[k].color, icon: NAT[k].icon };
    ['he', 'en'].forEach(function (l) { if (P.LBL[l] && !P.LBL[l][k]) P.LBL[l][k] = NAT[k][l]; });
  });
  P.NATURE = Object.keys(NAT);
})();
