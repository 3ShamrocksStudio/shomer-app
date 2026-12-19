/* © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
   SH✡MER Nature Command: the Nature view of the Command dashboard (dashboard.html).
   Same page, same account, same engine as the Person view. From dashboard.html it reads CLIENT,
   the board store (_boardLoad / _boardSave), the live feed already polled every 12 s (_FEED.rows,
   the public /dashfeed path) and the territory (_curCityObj). Case logic: nature-cases.js.
   Layer rule: layer-routing.js. Pins: shomer-pins.js + nature-pins.js (the app's own pins).

   Who sees it: only an account whose Supabase app_metadata.layers (admin-set only, never by the user) includes 'nature', or a staging
   preview (window.SHOMER_PREVIEW === true). Every other account sees no change at all.
   Data: real rows only. Nature reports (rows whose layer is 'nature' or 'both') from the public feed,
   inside the account's named areas or its territory. No sample rows: an empty area says so.
   Privacy (CLAUDE.md, 2026-10-28): type, time, a location rounded to ~1 km and the case trail.
   Never a name, an account id, a phone or a precise point. */
(function () {
  'use strict';
  var C = window.NatureCases, R = window.ShomerRouting;
  if (!C || !R) return;
  var NatDash = window.NatDash = {};
  var VIEW = 'person', LANG = 'he', F = { type: 'all', area: 'all', status: 'active' };
  var NMAP = null, NLAYER = null, SEL = null, SIG = '', SEEN = null, OPENER = null;
  var BRIDGE = 'shomer_preview_nature_v1', BRIDGE_ST = 'shomer_preview_nature_st_v1';
  function ls(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } }

  /* ── words (HE / AR / EN). House rule: no long dashes in any text. ── */
  var W = {
    he: {
      title: 'SH✡MER Nature Command', tag: 'דיווחי טבע מהשטח, מהאפליקציה SH✡MER',
      src: 'מקור: דיווחי טבע ממשתמשי האפליקציה, מעודכן', src_none: 'אין כרגע חיבור לנתונים החיים', src_pv: 'מקור: דיווחי בדיקה מהמכשיר הזה בלבד', pv: 'תצוגה מקדימה',
      k_open: 'ממתינים לשיבוץ', k_enroute: 'בדרך', k_handled: 'טופלו, ממתינים לסגירה', k_closed: 'נסגרו ב-30 הימים האחרונים', k_tth: 'זמן טיפול חציוני',
      cases: 'דיווחים', f_type: 'סוג', f_area: 'אזור', f_status: 'מצב', all: 'הכל', active: 'פתוחים', out_area: 'בשטח השיפוט',
      map: 'מפת שטח', map_note: 'כל נקודה היא מיקום מקורב, כ-1 ק״מ', by_type: 'לפי סוג', med: 'חציון',
      packages: '📦 חבילות', export: 'דוח להדפסה', csv: 'קובץ CSV',
      empty: 'אין דיווחים שמתאימים לסינון.', empty_live: 'אין עדיין דיווחי טבע באזור שלכם. דיווח חדש יופיע כאן ועל המפה, עם הודעה על המסך הזה.',
      s_open: 'דווח', s_enroute: 'בדרך', s_handled: 'טופל', s_closed: 'נסגר',
      a_enroute: 'שיבוץ: יוצאים לשטח', a_handled: 'סימון: טופל', a_close: 'סגירת הדיווח', a_reopen: 'פתיחה מחדש',
      outcome: 'מה היה הסוף?', pick: 'בחרו תוצאה', note: 'הערה קצרה (לא חובה)', note_ph: 'מה נעשה בשטח?',
      d_when: 'דווח', d_area: 'אזור', d_loc: 'מיקום מקורב', d_layer: 'שכבה', d_ended: 'המדווח/ת סימנו שהסתיים', d_danger: 'מישהו בסכנה?', d_near: 'ליד יישוב?',
      yes: 'כן', no: 'לא', unsure: 'לא בטוח', l_nature: 'טבע', l_both: 'טבע וגם SH✡MER',
      doc: 'תיעוד', no_doc: 'הדיווח הציבורי לא כולל תמונה או הערה.', trail: 'מעקב', life: 'מצב הדיווח', close: 'סגירה',
      priv: 'מוצג רק מה שצריך לטיפול: סוג, זמן, מיקום מקורב ותוצאה. בלי שמות ובלי מזהים.',
      both_note: 'הדיווח הזה מופיע גם בשכבת SH✡MER, כי ייתכן שאנשים בסכנה.', tth: 'זמן טיפול', min: 'דק׳', h: 'שע׳',
      t_moved: 'עודכן', t_closed: 'הדיווח נסגר', t_new: 'דיווח טבע חדש', t_new_n: '{n} דיווחי טבע חדשים', saved_local: 'המעקב נשמר בדפדפן הזה.',
      outcome_need: 'בחרו תוצאה לפני סגירה', early: 'סגירה מוקדמת, רק לדיווח כפול או כשלא נמצא דבר. כתבו את הסיבה, והיא נשמרת ביומן.', reason: 'הסיבה (חובה)', reason_need: 'כתבו סיבה של 10 תווים לפחות לפני סגירה מוקדמת', reason_need_re: 'כתבו סיבה של 10 תווים לפחות לפני פתיחה מחדש', unsaved: 'מה שכתבת עוד לא נשמר. לסגירה בלי לשמור, הקישו ✕.', na: 'לא רלוונטי', reporter_sees: 'המדווח/ת רואים', r_received: 'התקבל', r_handled: 'טופל',
      rep_title: 'דוח SH✡MER Nature', rep_period: 'תקופה: 30 הימים האחרונים', rep_none: 'אין דיווחים בתקופה.', print: 'הדפסה',
      col_type: 'סוג', col_area: 'אזור', col_when: 'דווח', col_status: 'מצב', col_outcome: 'תוצאה', col_tth: 'זמן טיפול (דק׳)', col_layer: 'שכבה',
      ago_now: 'עכשיו', ago_m: 'לפני {n} דק׳', ago_h: 'לפני {n} שע׳',
      v_person: 'אדם', v_nature: 'טבע', views: 'תצוגה', b_acct: '⚙ חשבון', b_exp: '⤓ ייצוא', b_out: 'יציאה', beta: 'גרסת בטא',
      open_case: 'פתיחת הדיווח', pop_block: 'הדפדפן חסם את החלון. אפשרו חלונות קופצים לאתר הזה.'
    },
    en: {
      title: 'SH✡MER Nature Command', tag: 'Nature reports from the field, from the SH✡MER app',
      src: 'Source: nature reports from app users, updated', src_none: 'No connection to live data right now', src_pv: 'Source: test reports from this device only', pv: 'Preview',
      k_open: 'Waiting to assign', k_enroute: 'En route', k_handled: 'Handled, waiting to close', k_closed: 'Closed in the last 30 days', k_tth: 'Median time to handle',
      cases: 'Reports', f_type: 'Type', f_area: 'Area', f_status: 'Status', all: 'All', active: 'Open', out_area: 'In the territory',
      map: 'Field map', map_note: 'Every point is an approximate location, about 1 km', by_type: 'By type', med: 'median',
      packages: '📦 Packages', export: 'Printable report', csv: 'CSV file',
      empty: 'No reports match these filters.', empty_live: 'No nature reports in your area yet. A new report will appear here and on the map, with a notice on this screen.',
      s_open: 'Reported', s_enroute: 'En route', s_handled: 'Handled', s_closed: 'Closed',
      a_enroute: 'Assign: heading out', a_handled: 'Mark handled', a_close: 'Close the report', a_reopen: 'Reopen',
      outcome: 'How did it end?', pick: 'Choose an outcome', note: 'Short note (optional)', note_ph: 'What was done in the field?',
      d_when: 'Reported', d_area: 'Area', d_loc: 'Approximate location', d_layer: 'Layer', d_ended: 'The reporter marked it ended', d_danger: 'Anyone in danger?', d_near: 'Near a settlement?',
      yes: 'Yes', no: 'No', unsure: 'Not sure', l_nature: 'Nature', l_both: 'Nature and SH✡MER',
      doc: 'Documentation', no_doc: 'The public report carries no photo or note.', trail: 'Trail', life: 'Report status', close: 'Close',
      priv: 'Only what the work needs: type, time, approximate location and outcome. No names, no identifiers.',
      both_note: 'This report also shows in the SH✡MER layer, because people may be at risk.', tth: 'Time to handle', min: 'min', h: 'h',
      t_moved: 'Updated', t_closed: 'Report closed', t_new: 'New nature report', t_new_n: '{n} new nature reports', saved_local: 'The trail is saved in this browser.',
      outcome_need: 'Choose an outcome before closing', early: 'Early close, only for a duplicate or when nothing was found. Write the reason; it is kept in the log.', reason: 'Reason (required)', reason_need: 'Write a reason of at least 10 characters before an early close', reason_need_re: 'Write a reason of at least 10 characters before reopening', unsaved: 'What you typed is not saved yet. To close without saving, tap ✕.', na: 'not relevant', reporter_sees: 'The reporter sees', r_received: 'Received', r_handled: 'Handled',
      rep_title: 'SH✡MER Nature report', rep_period: 'Period: last 30 days', rep_none: 'No reports in this period.', print: 'Print',
      col_type: 'Type', col_area: 'Area', col_when: 'Reported', col_status: 'Status', col_outcome: 'Outcome', col_tth: 'Time to handle (min)', col_layer: 'Layer',
      ago_now: 'now', ago_m: '{n} min ago', ago_h: '{n} h ago',
      v_person: 'Person', v_nature: 'Nature', views: 'View', b_acct: '⚙ Account', b_exp: '⤓ Export', b_out: 'Sign out', beta: 'Beta',
      open_case: 'Open the report', pop_block: 'The browser blocked the window. Allow pop-ups for this site.'
    },
    ar: {
      title: 'SH✡MER Nature Command', tag: 'بلاغات الطبيعة من الميدان، من تطبيق SH✡MER',
      src: 'المصدر: بلاغات طبيعة من مستخدمي التطبيق، محدّثة', src_none: 'لا يوجد اتصال بالبيانات المباشرة حالياً', src_pv: 'المصدر: بلاغات اختبار من هذا الجهاز فقط', pv: 'معاينة',
      k_open: 'بانتظار التكليف', k_enroute: 'في الطريق', k_handled: 'تمت المعالجة، بانتظار الإغلاق', k_closed: 'أُغلقت في آخر 30 يوماً', k_tth: 'الوقت الوسيط للمعالجة',
      cases: 'البلاغات', f_type: 'النوع', f_area: 'المنطقة', f_status: 'الحالة', all: 'الكل', active: 'مفتوحة', out_area: 'في منطقة النفوذ',
      map: 'خريطة الميدان', map_note: 'كل نقطة موقع تقريبي، نحو 1 كم', by_type: 'حسب النوع', med: 'الوسيط',
      packages: '📦 الباقات', export: 'تقرير للطباعة', csv: 'ملف CSV',
      empty: 'لا توجد بلاغات مطابقة.', empty_live: 'لا توجد بعد بلاغات طبيعة في منطقتكم. سيظهر البلاغ الجديد هنا وعلى الخريطة، مع إشعار على هذه الشاشة.',
      s_open: 'تم الإبلاغ', s_enroute: 'في الطريق', s_handled: 'تمت المعالجة', s_closed: 'مغلق',
      a_enroute: 'تكليف: الخروج للميدان', a_handled: 'تعليم: تمت المعالجة', a_close: 'إغلاق البلاغ', a_reopen: 'إعادة فتح',
      outcome: 'كيف انتهى؟', pick: 'اختر النتيجة', note: 'ملاحظة قصيرة (اختياري)', note_ph: 'ماذا حدث في الميدان؟',
      d_when: 'وقت البلاغ', d_area: 'المنطقة', d_loc: 'موقع تقريبي', d_layer: 'الطبقة', d_ended: 'المُبلّغ أشار إلى أنه انتهى', d_danger: 'هل أحد في خطر؟', d_near: 'قرب بلدة؟',
      yes: 'نعم', no: 'لا', unsure: 'غير متأكد', l_nature: 'طبيعة', l_both: 'طبيعة و SH✡MER',
      doc: 'التوثيق', no_doc: 'البلاغ العام لا يتضمن صورة أو ملاحظة.', trail: 'السجل', life: 'حالة البلاغ', close: 'إغلاق',
      priv: 'فقط ما يلزم للعمل: النوع، الوقت، موقع تقريبي والنتيجة. بلا أسماء وبلا معرّفات.',
      both_note: 'هذا البلاغ يظهر أيضاً في طبقة SH✡MER، لأن أشخاصاً قد يكونون في خطر.', tth: 'وقت المعالجة', min: 'د', h: 'س',
      t_moved: 'تم التحديث', t_closed: 'أُغلق البلاغ', t_new: 'بلاغ طبيعة جديد', t_new_n: '{n} بلاغات طبيعة جديدة', saved_local: 'السجل محفوظ في هذا المتصفح.',
      outcome_need: 'اختر نتيجة قبل الإغلاق', early: 'إغلاق مبكر، فقط لبلاغ مكرر أو عندما لم يُعثر على شيء. اكتب السبب، ويُحفظ في السجل.', reason: 'السبب (إلزامي)', reason_need: 'اكتب سبباً من 10 أحرف على الأقل قبل الإغلاق المبكر', reason_need_re: 'اكتب سبباً من 10 أحرف على الأقل قبل إعادة الفتح', unsaved: 'ما كتبته لم يُحفظ بعد. للإغلاق دون حفظ، اضغط ✕.', na: 'غير ذي صلة', reporter_sees: 'المُبلّغ يرى', r_received: 'تم الاستلام', r_handled: 'تمت المعالجة',
      rep_title: 'تقرير SH✡MER Nature', rep_period: 'الفترة: آخر 30 يوماً', rep_none: 'لا توجد بلاغات في هذه الفترة.', print: 'طباعة',
      col_type: 'النوع', col_area: 'المنطقة', col_when: 'وقت البلاغ', col_status: 'الحالة', col_outcome: 'النتيجة', col_tth: 'وقت المعالجة (د)', col_layer: 'الطبقة',
      ago_now: 'الآن', ago_m: 'قبل {n} د', ago_h: 'قبل {n} س',
      v_person: 'أشخاص', v_nature: 'طبيعة', views: 'العرض', b_acct: '⚙ الحساب', b_exp: '⤓ تصدير', b_out: 'خروج', beta: 'نسخة تجريبية',
      open_case: 'فتح البلاغ', pop_block: 'المتصفح منع النافذة. اسمحوا بالنوافذ المنبثقة لهذا الموقع.'
    }
  };
  /* type words; the pin itself (glyph, colour) comes from shomer-pins.js + nature-pins.js */
  var TY = {
    dumping:        { he: 'השלכת פסולת', en: 'Illegal dumping', ar: 'رمي نفايات' },
    reserve_hazard: { he: 'מפגע בשמורה', en: 'Hazard in a reserve', ar: 'خطر في محمية' },
    pollution:      { he: 'זיהום', en: 'Pollution', ar: 'تلوّث' },
    animal_injured: { he: 'חיה פצועה', en: 'Injured animal', ar: 'حيوان مصاب' },
    animal_abuse:   { he: 'התעללות בבעל חיים', en: 'Animal abuse', ar: 'إساءة لحيوان' },
    wildfire:       { he: 'שריפת חורש', en: 'Forest fire', ar: 'حريق أحراش' },
    animal:         { he: 'בעל חיים (מ-SOS)', en: 'Animal (from SOS)', ar: 'حيوان (من SOS)' },
    envhaz:         { he: 'מפגע סביבתי (מ-SOS)', en: 'Environmental hazard (from SOS)', ar: 'خطر بيئي (من SOS)' },
    rabies_animal:  { he: 'כלבת, חיה מסוכנת', en: 'Rabies, dangerous animal', ar: 'سعار، حيوان خطر' }
  };
  var OC = {
    animal_rescued: { he: 'החיה חולצה ושוחררה', en: 'Animal rescued and released', ar: 'تم إنقاذ الحيوان وإطلاقه' },
    animal_vet:     { he: 'הועברה לטיפול וטרינרי', en: 'Taken for veterinary care', ar: 'نُقل لعلاج بيطري' },
    waste_removed:  { he: 'הפסולת פונתה', en: 'Waste removed', ar: 'أُزيلت النفايات' },
    source_stopped: { he: 'מקור הזיהום נעצר', en: 'Pollution source stopped', ar: 'أُوقف مصدر التلوث' },
    fire_out:       { he: 'האש כובתה', en: 'Fire put out', ar: 'أُطفئ الحريق' },
    enforcement:    { he: 'הועבר לאכיפה', en: 'Passed to enforcement', ar: 'أُحيل إلى جهة إنفاذ' },
    no_finding:     { he: 'לא נמצא בשטח', en: 'Nothing found on site', ar: 'لم يُعثر على شيء في الموقع' },
    duplicate:      { he: 'כפילות', en: 'Duplicate report', ar: 'بلاغ مكرر' }
  };
  function t(k, n) { var s = (W[LANG] && W[LANG][k] != null) ? W[LANG][k] : (W.he[k] != null ? W.he[k] : k); return n == null ? s : String(s).replace('{n}', n); }
  function ty(k) { var x = TY[k]; return x ? (x[LANG] || x.he) : String(k); }
  function oc(k) { var x = OC[k]; return x ? (x[LANG] || x.he) : ''; }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function ago(ts) { var mn = Math.round((Date.now() - ts) / 60000); if (mn < 1) return t('ago_now'); if (mn < 60) return t('ago_m', mn); if (mn < 48 * 60) return t('ago_h', Math.round(mn / 60)); return full(ts).slice(0, 10); }
  function hm(ts) { return window.ilHM ? ilHM(ts) : new Date(ts).toTimeString().slice(0, 5); }
  function full(ts) { return window.ilFull ? ilFull(ts) : new Date(ts).toISOString(); }
  function dur(m) { if (m == null) return '-'; return m < 60 ? m + ' ' + t('min') : (Math.round(m / 6) / 10) + ' ' + t('h'); }
  function dirOf() { return LANG === 'en' ? 'ltr' : 'rtl'; }
  function pins() { return window.SHOMER_PINS || null; }

  /* ── who may see the Nature view ── */
  function ent() { return (window.CLIENT && Array.isArray(CLIENT.layers)) ? CLIENT.layers : ['shomer']; }
  function natAllowed() { return ent().indexOf('nature') >= 0 || window.SHOMER_PREVIEW === true; }
  function personAllowed() { return ent().indexOf('shomer') >= 0; }
  /* Supabase app_metadata.layers (admin-set only) -> the layers this account turned on. Missing = the Person layer (every account today). */
  window.lyrEntitled = function (v) { var a = Array.isArray(v) ? v.filter(function (x) { return x === 'shomer' || x === 'nature'; }) : []; return a.length ? a : ['shomer']; };
  NatDash.allowed = natAllowed;

  /* ── data: real rows only ── */
  function areas() { var a = (window.CLIENT && Array.isArray(CLIENT.areas)) ? CLIENT.areas : []; return a.filter(function (x) { return x && x.id && typeof x.lat === 'number' && typeof x.lng === 'number'; }); }
  function areaName(id) { var a = areas().filter(function (x) { return x.id === id; })[0]; return a ? (a[LANG] || a.he || a.id) : t('out_area'); }
  function center() { var c = window._curCityObj; return (c && typeof c.lat === 'number' && typeof c.lng === 'number' && !c.pending && (c.lat || c.lng)) ? { lat: c.lat, lng: c.lng } : null; }
  function feedOK() { var F2 = window._FEED; return !!(F2 && F2.rows && F2.lastAt && (Date.now() - F2.lastAt) < 9e4); }
  /* staging preview only: a report sent from the app on this same device (no backend involved) */
  function bridgeRows() {
    if (window.SHOMER_PREVIEW !== true) return [];
    var a = []; try { a = JSON.parse(ls(BRIDGE) || '[]'); } catch (e) { a = []; }
    return (Array.isArray(a) ? a : []).filter(function (r) { return r && r.id && TY[r.type] && typeof r.ts === 'number'; }).map(function (r) {
      var p = C.coarse(+r.lat, +r.lng) || { lat: null, lng: null };
      return { id: String(r.id), type: r.type, ts: r.ts, lat: p.lat, lng: p.lng, photo: (typeof r.photo === 'string' && r.photo.indexOf('data:image/') === 0) ? r.photo : null,
        note: String(r.note || '').slice(0, 140), layer: r.layer === 'both' ? 'both' : 'nature', danger: r.danger, near: r.near, preview: true };
    });
  }
  function bridgeStatus(id, st) {
    if (window.SHOMER_PREVIEW !== true) return;
    var o = {}; try { o = JSON.parse(ls(BRIDGE_ST) || '{}') || {}; } catch (e) { o = {}; }
    o[id] = { st: C.reporterStatus(st), at: Date.now() }; ls(BRIDGE_ST, JSON.stringify(o));
  }
  function cases() {
    var B = window._boardLoad ? _boardLoad() : { reviews: {} }, rv0 = B.reviews || {};
    var rows = (window._FEED && _FEED.rows) || {};
    var list = C.fromFeed(rows, R.feedLayer, { areas: areas(), center: center(), km: 18, days: 90 }).concat(bridgeRows());
    var A = areas();
    list.forEach(function (c) {
      var rv = rv0[c.id];
      c.state = (rv && rv.status) ? rv : null;
      c.area = (c.lat != null && A.length) ? C.areaOf(c.lat, c.lng, A) : null;
    });
    return list.sort(function (a, b) {
      var sa = C.statusOf(a.state), sb = C.statusOf(b.state), ra = (sa === 'closed' ? 2 : sa === 'handled' ? 1 : 0), rb = (sb === 'closed' ? 2 : sb === 'handled' ? 1 : 0);
      return (ra - rb) || (b.ts - a.ts);
    });
  }
  function findCase(id) { return cases().filter(function (c) { return c.id === id; })[0] || null; }

  function move(id, to, opts) {
    var c = findCase(id); if (!c || !window._boardLoad) return false;
    var nx = C.step(c.state, to, opts || {}); if (!nx) return false;
    var B = _boardLoad(); B.reviews = B.reviews || {}; B.reviews[id] = nx; _boardSave(B);
    if (c.preview) bridgeStatus(id, to);
    SIG = ''; render(true); if (SEL === id) openCase(id, true);
    say(to === 'closed' ? t('t_closed') : t('t_moved') + ': ' + t('s_' + to), 'polite');
    return true;
  }
  NatDash.move = move;

  /* one live region for this view (screen readers) + a visible caption for everyone */
  function say(msg, urgency) {
    var dl = document.getElementById('nd-dr-live'); if (dl) { dl.textContent = ''; setTimeout(function () { dl.textContent = msg; }, 60); }   /* inside the open drawer (aria-modal) */
    var lv = document.getElementById('nd-live'); if (lv) { lv.setAttribute('aria-live', urgency === 'assertive' ? 'assertive' : 'polite'); lv.textContent = ''; setTimeout(function () { lv.textContent = msg; }, 60); }
    var o = document.getElementById('nd-toast'); if (o) o.remove();
    var d = document.createElement('div'); d.id = 'nd-toast'; d.className = 'nd-toast'; d.setAttribute('aria-hidden', 'true'); d.textContent = msg;
    document.body.appendChild(d); setTimeout(function () { try { d.remove(); } catch (e) {} }, 4000);
  }

  /* ── the view switch in the top bar (only for accounts that may see Nature) ── */
  var _picked = false;
  window.lyrInit = function () {
    var el = document.getElementById('lyr'); if (!el) return;
    if (!natAllowed()) { el.innerHTML = ''; el.hidden = true; if (VIEW !== 'person') setView('person', true); return; }
    if (!_picked) { _picked = true; NatDash.pickInitial(); return; }
    el.hidden = false; el.setAttribute('aria-label', VIEW === 'nature' ? t('views') : 'תצוגה');
    var on = VIEW === 'nature';
    el.innerHTML = [['person', '👤', on ? t('v_person') : 'אדם'], ['nature', '🌿', on ? t('v_nature') : 'טבע']].map(function (p) {
      return '<button type="button" class="tbtn lyr-b' + (p[0] === 'nature' ? ' nat' : '') + '" data-v="' + p[0] + '" aria-pressed="' + (VIEW === p[0]) + '"><span aria-hidden="true">' + p[1] + '</span> ' + esc(p[2]) + '</button>';
    }).join('') + '<button type="button" class="tbtn lyr-b pk" id="lyr-pk">' + esc(on ? t('packages') : '📦 חבילות') + '</button>';
    el.querySelectorAll('.lyr-b[data-v]').forEach(function (b) { b.onclick = function () { setView(b.getAttribute('data-v')); }; });
    el.querySelector('#lyr-pk').onclick = function () { NatDash.openPackages(this); };
  };
  NatDash.openPackages = function (opener) {
    if (!window.NaturePlans) return;
    NaturePlans.openPanel(VIEW === 'nature' ? LANG : 'he', { layers: ent(), org: (window.CLIENT && CLIENT.org) || '' }, opener || document.activeElement);
  };
  NatDash.view = function () { return VIEW; };
  NatDash.isOn = function () { return VIEW === 'nature'; };
  NatDash.pickInitial = function () {
    var q = ''; try { q = new URLSearchParams(location.search).get('view') || ''; } catch (_) {}
    var saved = ls('shomer_dash_view');
    var want = (q === 'nature' || q === 'person') ? q : ((saved === 'nature' || saved === 'person') ? saved : (personAllowed() ? 'person' : 'nature'));
    if (want === 'nature' && !natAllowed()) want = 'person';
    setView(want, true);
  };
  function setView(v, quiet) {
    if (v === 'nature' && !natAllowed()) { NatDash.openPackages(); return; }
    if (v === 'person' && !personAllowed() && natAllowed()) { NatDash.openPackages(); return; }
    var was = VIEW; VIEW = v; if (!quiet) ls('shomer_dash_view', v);
    document.body.classList.toggle('nat-view', v === 'nature');
    var lg = document.querySelector('#app .topbar .logo-img');
    if (lg) { lg.src = v === 'nature' ? 'nature-assets/nature-logo-white.png' : 'SHOMER_logo_big.png'; lg.alt = v === 'nature' ? 'SH✡MER Nature' : 'SH✡MER'; }
    var sm = document.querySelector('#app .topbar .brand small'); if (sm) { if (_smOrig === undefined) _smOrig = sm.textContent; sm.textContent = v === 'nature' ? 'Nature Command' : _smOrig; }
    chrome(v === 'nature');
    window.lyrInit();
    if (v === 'nature') { SIG = ''; render(true); setTimeout(function () { try { if (NMAP) { NMAP.invalidateSize(); fitMap(); } } catch (_) {} }, 80); }
    else if (was === 'nature') { try { if (window.MAP) setTimeout(function () { MAP.invalidateSize(); }, 80); if (window.boardRefresh) boardRefresh(); } catch (_) {} }
  }
  NatDash.setView = setView;

  /* the top bar follows the Nature view's language; the Person view gets its own words back */
  var CHROME = [['acct-btn', 'b_acct'], ['export-btn', 'b_exp'], ['signout', 'b_out'], ['plan-badge', 'beta']];
  var _orig = {}, _expOrig, _smOrig, _titleOrig;
  function chrome(on) {
    CHROME.forEach(function (c) {
      var el = document.getElementById(c[0]); if (!el) return;
      if (_orig[c[0]] === undefined) _orig[c[0]] = el.textContent;
      el.textContent = on ? t(c[1]) : _orig[c[0]];
    });
    var ex = document.getElementById('export-btn');
    if (ex) { if (_expOrig === undefined) _expOrig = ex.onclick; ex.onclick = on ? function () { NatDash.exportReport(); } : _expOrig; }
    var tb = document.querySelector('#app .topbar'); if (tb) { if (on) { tb.setAttribute('lang', LANG); } else { tb.removeAttribute('lang'); } }
    try { if (_titleOrig === undefined) _titleOrig = document.title; document.title = on ? t('title') : _titleOrig; } catch (_) {}
  }

  /* ── render ── */
  function shell() {
    var host = document.getElementById('nat-view'); if (!host) return null;
    if (host.getAttribute('data-lang') === LANG && host.firstChild) return host;
    if (NMAP) { try { NMAP.remove(); } catch (_) {} NMAP = null; NLAYER = null; }
    host.setAttribute('data-lang', LANG); host.setAttribute('dir', dirOf()); host.setAttribute('lang', LANG);
    host.innerHTML = '<div class="nd-wrap">'
      + '<div class="nd-head"><div class="nd-title"><h2 id="nd-h" tabindex="-1">' + esc(t('title')) + '</h2><span>' + esc(t('tag')) + '</span></div>'
      + '<span class="nd-src" id="nd-src"></span><span class="nd-sp"></span>'
      + '<span class="nd-langs" role="group" aria-label="Language / שפה / اللغة">' + [['he', 'עב', 'עברית'], ['ar', 'عر', 'العربية'], ['en', 'EN', 'English']].map(function (p) { return '<button type="button" data-l="' + p[0] + '" lang="' + p[0] + '" aria-label="' + p[2] + '" aria-pressed="' + (p[0] === LANG) + '">' + p[1] + '</button>'; }).join('') + '</span>'
      + '<button type="button" class="nd-btn" id="nd-pk">' + esc(t('packages')) + '</button>'
      + '<button type="button" class="nd-btn" id="nd-csv">' + esc(t('csv')) + '</button>'
      + '<button type="button" class="nd-btn pri" id="nd-export">' + esc(t('export')) + '</button></div>'
      + '<dl class="nd-sum" id="nd-sum" aria-live="off"></dl>'
      + '<div class="nd-main"><section class="nd-card cases" aria-labelledby="nd-cases-h"><div class="nd-ch"><h3 id="nd-cases-h">' + esc(t('cases')) + '</h3><span class="nd-n" id="nd-count"></span></div>'
      + '<div class="nd-filters" id="nd-filters"></div><div class="nd-list" id="nd-list"></div></section>'
      + '<section class="nd-card" aria-labelledby="nd-map-h"><div class="nd-ch"><h3 id="nd-map-h">' + esc(t('map')) + '</h3><span class="nd-mapnote">' + esc(t('map_note')) + '</span></div><div id="nat-map" role="region" aria-label="' + esc(t('map')) + '"></div><div class="nd-legend" id="nd-legend"></div></section></div>'
      + '<section class="nd-card" aria-labelledby="nd-bt-h" id="nd-bt"><div class="nd-ch"><h3 id="nd-bt-h">' + esc(t('by_type')) + '</h3></div><div class="nd-bars" id="nd-bars"></div></section>'
      + '<p class="nd-priv">' + esc(t('priv')) + ' ' + esc(t('saved_local')) + '</p>'
      + '<p class="nd-priv" dir="ltr">© 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.</p>'
      + '<div class="nd-sr" id="nd-live" role="status" aria-live="polite"></div>'
      + '</div>';
    host.querySelectorAll('.nd-langs button').forEach(function (b) { b.onclick = function () { LANG = b.getAttribute('data-l'); ls('shomer_nat_lang', LANG); SIG = ''; render(true); chrome(true); window.lyrInit(); var nb = document.querySelector('.nd-langs button[data-l="' + LANG + '"]'); if (nb) nb.focus(); if (SEL) openCase(SEL, true); }; });
    host.querySelector('#nd-export').onclick = function () { NatDash.exportReport(); };
    host.querySelector('#nd-csv').onclick = function () { NatDash.exportCSV(); };
    host.querySelector('#nd-pk').onclick = function () { NatDash.openPackages(this); };
    return host;
  }

  function render(force) {
    if (VIEW !== 'nature') return;
    var all = cases();
    var sig = LANG + '|' + JSON.stringify(F) + '|' + feedOK() + '|' + all.map(function (c) { return c.id + ':' + C.statusOf(c.state) + ':' + (c.state && c.state.at || 0); }).join(',') + '|' + Math.floor(Date.now() / 6e4);
    /* announce reports that arrived since the last look (never on the first paint) */
    var fresh = [];
    if (SEEN) all.forEach(function (c) { if (!SEEN[c.id] && C.statusOf(c.state) === 'open') fresh.push(c); });
    SEEN = SEEN || {}; all.forEach(function (c) { SEEN[c.id] = 1; });
    if (!force && sig === SIG) return;
    SIG = sig;
    var keep = document.activeElement, keepId = keep && (keep.id || (keep.getAttribute && keep.getAttribute('data-id')));
    var host = shell(); if (!host) return;
    var m = C.metrics(all, { days: 30 });
    var src = host.querySelector('#nd-src');
    src.innerHTML = window.SHOMER_PREVIEW === true ? esc(t('src_pv')) : feedOK() ? esc(t('src')) + ' <time>' + esc(hm(window._FEED.lastAt)) + '</time>' : '<span class="nd-warn">' + esc(t('src_none')) + '</span>';
    if (window.SHOMER_PREVIEW === true) src.innerHTML += ' <span class="nd-pv">' + esc(t('pv')) + '</span>';
    var sum = [['k_open', m.open], ['k_enroute', m.enroute], ['k_handled', m.handled], ['k_closed', m.closedInPeriod], ['k_tth', dur(m.medianHandleMin)]];
    host.querySelector('#nd-sum').innerHTML = sum.map(function (s) { return '<div' + (s[0] === 'k_open' && s[1] ? ' class="warn"' : '') + '><dt>' + esc(t(s[0])) + '</dt><dd>' + esc(s[1]) + '</dd></div>'; }).join('');
    /* filters */
    var types = []; all.forEach(function (c) { if (types.indexOf(c.type) < 0) types.push(c.type); });
    var A = areas();
    function sel(id, label, opts, cur) { return '<label for="' + id + '">' + esc(t(label)) + '</label><select id="' + id + '">' + opts.map(function (o) { return '<option value="' + esc(o[0]) + '"' + (o[0] === cur ? ' selected' : '') + '>' + esc(o[1]) + '</option>'; }).join('') + '</select>'; }
    var fh = host.querySelector('#nd-filters');
    if (F.type !== 'all' && types.indexOf(F.type) < 0) F.type = 'all';
    fh.innerHTML = '<div>' + sel('nd-f-type', 'f_type', [['all', t('all')]].concat(types.map(function (k) { return [k, ty(k)]; })), F.type) + '</div>'
      + (A.length ? '<div>' + sel('nd-f-area', 'f_area', [['all', t('all')]].concat(A.map(function (a) { return [a.id, a[LANG] || a.he || a.id]; })), F.area) + '</div>' : '')
      + '<div>' + sel('nd-f-status', 'f_status', [['active', t('active')], ['all', t('all')], ['open', t('s_open')], ['enroute', t('s_enroute')], ['handled', t('s_handled')], ['closed', t('s_closed')]], F.status) + '</div>';
    fh.querySelectorAll('select').forEach(function (s) { s.onchange = function () { F[s.id.replace('nd-f-', '')] = s.value; render(true); var n = document.getElementById(s.id); if (n) n.focus(); }; });
    var shown = C.filter(all, F);
    host.querySelector('#nd-count').textContent = shown.length + ' / ' + all.length;
    var lh = host.querySelector('#nd-list');
    lh.innerHTML = shown.length ? '<ul>' + shown.map(itemHTML).join('') + '</ul>' : '<p class="nd-empty">' + esc(all.length ? t('empty') : t('empty_live')) + '</p>';
    lh.querySelectorAll('.nd-item').forEach(function (b) { b.onclick = function () { openCase(b.getAttribute('data-id'), false, b); }; });
    drawMap(shown);
    /* by type: only types that have reports, with real counts and medians */
    var bt = host.querySelector('#nd-bt'); bt.hidden = !all.length;
    var max = 1; types.forEach(function (k) { max = Math.max(max, m.byType[k] || 0); });
    var P = pins();
    host.querySelector('#nd-bars').innerHTML = '<ul>' + types.map(function (k) {
      var n = m.byType[k] || 0, mins = []; all.forEach(function (c) { if (c.type === k) { var h = C.handleMinutes(c.ts, c.state); if (h != null) mins.push(h); } });
      var col = P && P.TYPES[k] ? P.TYPES[k].color : '#2E8B57';
      return '<li class="nd-bar"><span>' + esc(ty(k)) + '</span><span class="tr" aria-hidden="true"><i style="width:' + (n / max * 100).toFixed(0) + '%;background:' + col + '"></i></span><b>' + n + '</b><em>' + esc(t('med')) + ' ' + esc(dur(C.median(mins))) + '</em></li>';
    }).join('') + '</ul>';
    if (fresh.length) {
      say(fresh.length === 1 ? t('t_new') + ': ' + ty(fresh[0].type) + ', ' + areaName(fresh[0].area) : t('t_new_n', fresh.length), 'polite');
      fresh.forEach(function (c) { var it = host.querySelector('.nd-item[data-id="' + c.id + '"]'); if (it) it.classList.add('nd-flash'); });
    }
    if (keepId) { var back = document.getElementById(keepId) || host.querySelector('[data-id="' + keepId + '"]'); if (back && back !== keep) { try { back.focus(); } catch (_) {} } }
  }
  NatDash.render = function () { render(true); };

  function itemHTML(c) {
    var st = C.statusOf(c.state);
    return '<li><button type="button" class="nd-item' + (SEL === c.id ? ' sel' : '') + '" data-id="' + esc(c.id) + '">'
      + '<span class="nd-ic" aria-hidden="true">' + (pins() ? pins().icon((pins().TYPES[c.type] || {}).icon || 'clipboard', 20) : '') + '</span>'
      + '<span class="nd-tx"><span class="nd-tt">' + esc(ty(c.type)) + (c.layer === 'both' ? '<span class="nd-both">' + esc(t('l_both')) + '</span>' : '') + '</span>'
      + '<span class="nd-mt">' + esc(areaName(c.area)) + ', <time>' + esc(ago(c.ts)) + '</time></span>'
      + (st === 'closed' && c.state && c.state.outcome ? '<span class="nd-oc">✓ ' + esc(oc(c.state.outcome)) + '</span>' : '') + '</span>'
      + '<span class="nd-st ' + st + '">' + esc(t('s_' + st)) + '</span></button></li>';
  }

  function drawMap(list) {
    var el = document.getElementById('nat-map'); if (!el || !window.L) return;
    if (!NMAP) {
      NMAP = L.map(el, { zoomControl: true, attributionControl: true, zoomSnap: 0.5, keyboard: true }).setView([31.6, 34.95], 8);
      try { NMAP.attributionControl.setPrefix(false); } catch (_) {}
      L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}', { maxZoom: 17, attribution: 'Esri, HERE, OpenStreetMap' }).addTo(NMAP);
      NLAYER = L.layerGroup().addTo(NMAP); NMAP._fitted = false;
    }
    NLAYER.clearLayers();
    areas().forEach(function (a) { L.circle([a.lat, a.lng], { radius: (a.r || 4) * 1000, color: '#2E8B57', weight: 1.5, dashArray: '5 6', fillOpacity: .04, interactive: false }).addTo(NLAYER); });
    var pts = [], P = pins(), drawn = {};
    list.forEach(function (c) {
      if (c.lat == null || !P) return; var st = C.statusOf(c.state);
      var label = ty(c.type) + ', ' + t('s_' + st) + ', ' + areaName(c.area) + ', ' + ago(c.ts);
      var mk = L.marker([c.lat, c.lng], { icon: L.divIcon({ className: 'sp-pin' + (st === 'closed' ? ' sp-dim' : ''), html: P.eventPin(P.TYPES[c.type] ? c.type : 'viol'), iconSize: [40, 50], iconAnchor: [20, 48], tooltipAnchor: [0, -44] }), keyboard: true, title: label, zIndexOffset: st === 'closed' ? 600 : 1000 });
      mk.bindTooltip(esc(label), { direction: 'top' });
      mk.on('click', function () { openCase(c.id, false, mk.getElement && mk.getElement()); });
      mk.on('add', function () { var e = mk.getElement && mk.getElement(); if (e) { e.setAttribute('role', 'button'); e.setAttribute('aria-label', t('open_case') + ': ' + label); } });
      mk.addTo(NLAYER); pts.push([c.lat, c.lng]); drawn[c.type] = 1;
    });
    var lg = document.getElementById('nd-legend');
    if (lg && P) lg.innerHTML = Object.keys(drawn).map(function (k) { return '<span><i style="background:' + (P.TYPES[k] || {}).color + '"></i>' + esc(ty(k)) + '</span>'; }).join('');
    NMAP._pts = pts; if (!NMAP._fitted) fitMap();
  }
  function fitMap() {
    if (!NMAP) return; var pts = (NMAP._pts || []).concat(areas().map(function (a) { return [a.lat, a.lng]; }));
    if (pts.length) { try { NMAP.fitBounds(L.latLngBounds(pts).pad(0.2), { maxZoom: 13 }); NMAP._fitted = true; } catch (_) {} return; }
    var c = center(); if (c) { try { NMAP.setView([c.lat, c.lng], 11); NMAP._fitted = true; } catch (_) {} }
  }

  /* ── one report: a side drawer (dialog). Focus goes in, Esc closes, focus returns to the opener. ── */
  function openCase(id, keepFocus, opener) {
    var c = findCase(id); if (!c) return; SEL = id; if (opener) OPENER = opener;
    var st = C.statusOf(c.state);
    var old = document.getElementById('nd-ov'); if (old) old.remove();
    var ov = document.createElement('div'); ov.id = 'nd-ov'; ov.className = 'nd-ov'; ov.setAttribute('dir', dirOf()); ov.setAttribute('lang', LANG);
    var log = (c.state && c.state.log) || [];
    function lastOf(s) { for (var i = log.length - 1; i >= 0; i--) if (log[i].st === s) return log[i]; return null; }
    var steps = ['open', 'enroute', 'handled', 'closed'], rk = steps.indexOf(st);
    var stepsHTML = steps.map(function (s, i) {
      var e = i === 0 ? null : lastOf(s), na = !!(e && e.na && i <= rk), ts = i === 0 ? c.ts : (e && e.ts);
      return '<li class="' + (na ? 'na' : (i <= rk ? 'done' : '')) + (i === rk ? ' cur' : '') + '"' + (i === rk ? ' aria-current="step"' : '') + '>' + esc(t('s_' + s)) + (na ? '<time>' + esc(t('na')) + '</time>' : (ts && i <= rk ? '<time>' + esc(hm(ts)) + '</time>' : '')) + '</li>'; }).join('');
    var yn = function (v) { return v === true ? t('yes') : v === false ? t('no') : t('unsure'); };
    var docHTML = (c.photo ? '<img class="nd-photo" alt="' + esc(t('doc') + ': ' + ty(c.type)) + '" src="' + esc(c.photo) + '">' : '') + (c.note ? '<p>' + esc(c.note) + '</p>' : '');
    if (!docHTML) docHTML = '<p class="nd-note">' + esc(t('no_doc')) + '</p>';
    var acts = '';
    if (st === 'open') acts += '<button type="button" class="nd-btn pri" data-go="enroute">' + esc(t('a_enroute')) + '</button>';
    if (st === 'enroute') acts += '<button type="button" class="nd-btn pri" data-go="handled">' + esc(t('a_handled')) + '</button>';
    var early = st === 'open' || st === 'enroute', ocList = early ? C.EARLY : C.OUTCOMES;
    var closeHTML = st === 'closed'
      ? '<p class="nd-oc">✓ ' + esc(oc(c.state.outcome)) + '</p>' + (c.state.note ? '<p>' + esc(c.state.note) + '</p>' : '') + '<label for="nd-re-why">' + esc(t('reason')) + '</label><textarea id="nd-re-why" maxlength="300" aria-required="true"></textarea><div class="nd-err" id="nd-re-err" role="alert"></div><div class="nd-acts"><button type="button" class="nd-btn" id="nd-reopen-go">' + esc(t('a_reopen')) + '</button></div>'
      : '<div class="nd-close">' + (early ? '<p class="nd-note" id="nd-early">' + esc(t('early')) + '</p>' : '') + '<label for="nd-oc">' + esc(t('outcome')) + '</label><select id="nd-oc"' + (early ? ' aria-describedby="nd-early"' : '') + '><option value="">' + esc(t('pick')) + '</option>' + ocList.map(function (k) { return '<option value="' + k + '">' + esc(oc(k)) + '</option>'; }).join('') + '</select>'
        + '<label for="nd-note">' + esc(t(early ? 'reason' : 'note')) + '</label><textarea id="nd-note" maxlength="300"' + (early ? ' aria-required="true"' : ' placeholder="' + esc(t('note_ph')) + '"') + '></textarea>'
        + '<div class="nd-err" id="nd-oc-err" role="alert"></div><div class="nd-acts"><button type="button" class="nd-btn go" id="nd-close-go">' + esc(t('a_close')) + '</button></div></div>';
    ov.innerHTML = '<div class="nd-dr" role="dialog" aria-modal="true" aria-labelledby="nd-dr-h">'
      + '<div class="nd-dh"><span class="nd-dic" aria-hidden="true">' + (pins() ? pins().icon((pins().TYPES[c.type] || {}).icon || 'clipboard', 22) : '') + '</span><h3 id="nd-dr-h" tabindex="-1" aria-describedby="nd-dr-st">' + esc(ty(c.type)) + '</h3><span class="nd-st ' + st + '" id="nd-dr-st">' + esc(t('s_' + st)) + '</span><button type="button" class="nd-x" aria-label="' + esc(t('close')) + '">✕</button></div>'
      + '<div class="nd-db">'
      + (c.layer === 'both' ? '<p class="nd-sec nd-bothnote">' + esc(t('both_note')) + '</p>' : '')
      + '<section class="nd-sec" aria-labelledby="nd-life-h"><h4 id="nd-life-h">' + esc(t('life')) + '</h4><ol class="nd-steps">' + stepsHTML + '</ol><div class="nd-acts">' + acts + '</div></section>'
      + '<section class="nd-sec"><dl class="nd-kv"><dt>' + esc(t('d_when')) + '</dt><dd dir="ltr">' + esc(full(c.ts)) + '</dd>'
      + '<dt>' + esc(t('d_area')) + '</dt><dd>' + esc(areaName(c.area)) + '</dd>'
      + '<dt>' + esc(t('d_loc')) + '</dt><dd dir="ltr">' + (c.lat != null ? c.lat.toFixed(2) + ', ' + c.lng.toFixed(2) + ' (~1 km)' : '-') + '</dd>'
      + '<dt>' + esc(t('d_layer')) + '</dt><dd>' + esc(c.layer === 'both' ? t('l_both') : t('l_nature')) + '</dd>'
      + (c.danger != null ? '<dt>' + esc(t('d_danger')) + '</dt><dd>' + esc(yn(c.danger)) + '</dd>' : '')
      + (c.type === 'wildfire' && c.near !== undefined ? '<dt>' + esc(t('d_near')) + '</dt><dd>' + esc(yn(c.near)) + '</dd>' : '')
      + (c.ended ? '<dt>' + esc(t('d_ended')) + '</dt><dd>' + esc(t('yes')) + '</dd>' : '')
      + '<dt>' + esc(t('tth')) + '</dt><dd>' + esc(dur(C.handleMinutes(c.ts, c.state))) + '</dd>'
      + (c.preview ? '<dt>' + esc(t('reporter_sees')) + '</dt><dd>' + esc(C.reporterStatus(st) === 'handled' ? t('r_handled') : t('r_received')) + '</dd>' : '')
      + '</dl></section>'
      + '<section class="nd-sec" aria-labelledby="nd-doc-h"><h4 id="nd-doc-h">' + esc(t('doc')) + '</h4>' + docHTML + '</section>'
      + '<section class="nd-sec" aria-labelledby="nd-out-h"><h4 id="nd-out-h">' + esc(t('outcome')) + '</h4>' + closeHTML + '</section>'
      + (log.length ? '<section class="nd-sec" aria-labelledby="nd-tr-h"><h4 id="nd-tr-h">' + esc(t('trail')) + '</h4><ul class="nd-trail">' + log.map(function (x) { return '<li><time dir="ltr">' + esc(full(x.ts)) + '</time> ' + esc(t('s_' + x.st)) + (x.na ? ' (' + esc(t('na')) + ')' : '') + (x.outcome ? ', ' + esc(oc(x.outcome)) : '') + (x.note ? ': ' + esc(x.note) : '') + '</li>'; }).join('') + '</ul><p class="nd-note">' + esc(t('saved_local')) + '</p></section>' : '')
      + '<p class="nd-priv">' + esc(t('priv')) + '</p>'
      + '</div><div class="nd-sr" id="nd-dr-live" role="status" aria-live="polite"></div></div>';
    document.body.appendChild(ov);
    function close() { ov.remove(); SEL = null; SIG = ''; render(true); var o = OPENER; OPENER = null; var back = o && o.isConnected ? o : (o && o.getAttribute && document.querySelector('.nd-item[data-id="' + o.getAttribute('data-id') + '"]')); try { (back || document.getElementById('nd-h')).focus(); } catch (_) {} }
    function typed() { var a = ov.querySelector('#nd-note'), r = ov.querySelector('#nd-re-why'); return !!((a && a.value.trim()) || (r && r.value.trim())); }
    function softClose() { if (typed()) { say(t('unsaved'), 'polite'); return; } close(); }   /* Esc / backdrop never throw away a typed reason */
    ov.addEventListener('click', function (e) { if (e.target === ov) softClose(); });
    ov.querySelector('.nd-x').onclick = close;
    ov.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { softClose(); return; }
      if (e.key !== 'Tab') return;
      var f = Array.prototype.filter.call(ov.querySelectorAll('button,select,textarea,[href]'), function (x) { return !x.disabled; });
      if (!f.length) return; var a = f[0], z = f[f.length - 1];
      if (e.shiftKey && document.activeElement === a) { e.preventDefault(); z.focus(); } else if (!e.shiftKey && document.activeElement === z) { e.preventDefault(); a.focus(); }
    });
    ov.querySelectorAll('[data-go]').forEach(function (b) { b.onclick = function () { move(id, b.getAttribute('data-go')); }; });
    var rg = ov.querySelector('#nd-reopen-go');
    if (rg) rg.onclick = function () {
      var w = ov.querySelector('#nd-re-why').value;
      if (w.trim().length < C.MIN_REASON) { ov.querySelector('#nd-re-err').textContent = t('reason_need_re'); ov.querySelector('#nd-re-why').setAttribute('aria-invalid', 'true'); ov.querySelector('#nd-re-why').focus(); return; }
      move(id, 'open', { note: w });
    };
    var cg = ov.querySelector('#nd-close-go');
    if (cg) cg.onclick = function () {
      var o = ov.querySelector('#nd-oc').value, n = ov.querySelector('#nd-note').value;
      if (!o) { ov.querySelector('#nd-oc-err').textContent = t('outcome_need'); ov.querySelector('#nd-oc').setAttribute('aria-invalid', 'true'); ov.querySelector('#nd-oc').focus(); return; }
      if ((early || C.EARLY.indexOf(o) >= 0) && n.trim().length < C.MIN_REASON) { ov.querySelector('#nd-oc-err').textContent = t('reason_need'); ov.querySelector('#nd-note').setAttribute('aria-invalid', 'true'); ov.querySelector('#nd-note').focus(); return; }
      move(id, 'closed', { outcome: o, note: n });
    };
    try { ov.querySelector('#nd-dr-h').focus(); } catch (_) {}
  }
  NatDash.openCase = function (id) { openCase(id); };

  /* ── export: printable report in a pop-up window + CSV. No names, ~1 km locations. ── */
  function rowsFor() {
    return C.filter(cases(), F).map(function (c) {
      var st = C.statusOf(c.state), hmn = C.handleMinutes(c.ts, c.state);
      return [ty(c.type), areaName(c.area), full(c.ts), t('s_' + st), st === 'closed' ? oc(c.state.outcome) : '', hmn == null ? '' : hmn, c.layer === 'both' ? t('l_both') : t('l_nature')];
    });
  }
  function head() { return [t('col_type'), t('col_area'), t('col_when'), t('col_status'), t('col_outcome'), t('col_tth'), t('col_layer')]; }
  NatDash.exportCSV = function () {
    var csv = '﻿' + C.toCSV(head(), rowsFor());
    try {
      var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
      a.download = 'shomer-nature-' + (window._ilDay ? _ilDay(Date.now()) : 'report') + '.csv'; document.body.appendChild(a); a.click(); setTimeout(function () { a.remove(); }, 0);
    } catch (e) {}
  };
  NatDash.reportHTML = function () {
    var all = cases(), m = C.metrics(all, { days: 30 }), rows = rowsFor(), dir = dirOf();
    var org = (window.CLIENT && CLIENT.org) || '';
    var css = 'body{font-family:Heebo,Alef,Arial,sans-serif;color:#08142c;margin:28px;direction:' + dir + ';font-size:14px}h1{font-size:22px;margin:0}.sub{color:#454c5c;margin:4px 0 16px}'
      + 'dl{display:flex;gap:10px;flex-wrap:wrap;margin:10px 0 18px}dl div{border:1px solid #d9dce3;border-radius:10px;padding:8px 12px}dt{font-size:12px;color:#454c5c}dd{margin:0;font-weight:700;font-size:18px}'
      + 'table{width:100%;border-collapse:collapse;font-size:12.5px}th,td{border-bottom:1px solid #e3e6ec;padding:6px 5px;text-align:start}th{background:#f1f3f7}.f{margin-top:16px;font-size:11px;color:#454c5c}'
      + 'button{font:inherit;padding:8px 14px;border-radius:8px;border:1px solid #08142c;background:#08142c;color:#fff;cursor:pointer;margin-bottom:12px}@media print{button{display:none}}';
    return '<!DOCTYPE html><html lang="' + LANG + '" dir="' + dir + '"><head><meta charset="utf-8"><meta name="copyright" content="© 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."><title>' + esc(t('rep_title')) + '</title><style>' + css + '</style></head><body>'
      + '<button type="button" onclick="window.print()">' + esc(t('print')) + '</button>'
      + '<h1>' + esc(t('rep_title')) + '</h1>'
      + '<p class="sub">' + esc(org) + (org ? ', ' : '') + esc(t('rep_period')) + ', ' + esc(full(Date.now())) + '</p>'
      + '<dl><div><dt>' + esc(t('k_open')) + '</dt><dd>' + m.open + '</dd></div><div><dt>' + esc(t('k_enroute')) + '</dt><dd>' + m.enroute + '</dd></div><div><dt>' + esc(t('k_handled')) + '</dt><dd>' + m.handled + '</dd></div><div><dt>' + esc(t('k_closed')) + '</dt><dd>' + m.closedInPeriod + '</dd></div><div><dt>' + esc(t('k_tth')) + '</dt><dd>' + esc(dur(m.medianHandleMin)) + '</dd></div></dl>'
      + (rows.length ? '<table><thead><tr>' + head().map(function (h) { return '<th scope="col">' + esc(h) + '</th>'; }).join('') + '</tr></thead><tbody>'
        + rows.map(function (r) { return '<tr>' + r.map(function (v) { return '<td>' + esc(v) + '</td>'; }).join('') + '</tr>'; }).join('') + '</tbody></table>' : '<p>' + esc(t('rep_none')) + '</p>')
      + '<p class="f">' + esc(t('priv')) + ' ' + (window.SHOMER_PREVIEW === true ? esc(t('src_pv')) + ' (' + esc(t('pv')) + ')' : esc(t('src')) + ' ' + esc(window._FEED && _FEED.lastAt ? full(_FEED.lastAt) : '')) + '.<br>© 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.</p></body></html>';
  };
  NatDash.exportReport = function () {
    var w = window.open('', 'shomer_nature_report', 'popup,width=960,height=760');
    if (!w) { say(t('pop_block'), 'assertive'); return; }
    w.document.open(); w.document.write(NatDash.reportHTML()); w.document.close();
  };

  /* language: ?nlang= or the last choice */
  try { var q = new URLSearchParams(location.search).get('nlang'); var sv = ls('shomer_nat_lang'); LANG = (q === 'en' || q === 'ar' || q === 'he') ? q : ((sv === 'en' || sv === 'ar') ? sv : 'he'); } catch (_) {}
  /* refresh when the 12 s feed poll brings something new (render() skips when nothing changed) */
  var _lastFeed = 0;
  setInterval(function () {
    if (VIEW !== 'nature' || document.getElementById('nd-ov')) return;
    var la = (window._FEED && _FEED.lastAt) || 0; if (la === _lastFeed) return; _lastFeed = la;
    try { render(false); } catch (_) {}
  }, 2000);
  window.addEventListener('storage', function (e) { if (e.key === BRIDGE && VIEW === 'nature') render(true); });
  /* the account may already be set up when this file runs */
  try { if (window.CLIENT && document.getElementById('lyr')) window.lyrInit(); } catch (_) {}
})();
