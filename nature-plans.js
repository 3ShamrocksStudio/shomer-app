/* © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
   SH✡MER packages: one price list for Command (dashboard.html) and the public pricing page (pricing.html).
   Person = SH✡MER Command, Nature = SH✡MER Nature Command, Bundle = both layers in one account.
   DRAFT PRICES (14 Dec 2026, not approved yet): every amount below is a draft for Dave's review.
   Prices are in ILS, before VAT. Nothing here takes a payment, and nothing is wired to a payment provider.
   The "choose plan" form keeps what is typed in memory only. It sends nothing and stores nothing:
   set NaturePlans.submit = function (request) { return Promise } to connect it (TODO, not built). */
(function () {
  'use strict';
  var NP = window.NaturePlans = window.NaturePlans || {};
  var CONTACT = 'support@shomer-app.co.il';

  /* DRAFT: amounts and limits for review. yr = 10 x mo (two months free on a yearly plan). */
  var PLANS = [
    { id: 'pilot', layer: 'pick', price: { once: 2500 }, seats: 2, areas: 1 },
    { id: 'person', layer: 'shomer', price: { quote: true }, seats: 5, areas: 1 },
    { id: 'nat_site', layer: 'nature', price: { mo: 349, yr: 3490 }, seats: 2, areas: 1 },
    { id: 'nat_area', layer: 'nature', price: { mo: 1490, yr: 14900 }, seats: 10, areas: 10 },
    { id: 'bundle', layer: 'both', price: { mo: 2390, yr: 23900 }, seats: 15, areas: 10 }
  ];

  var W = {
    he: {
      h: 'חבילות SH✡MER', sub: 'אפשר להפעיל שכבה אחת או את שתיהן באותו חשבון. אין חיוב כפול. המחירים לפני מע״מ.',
      col_plan: 'חבילה', col_get: 'מה מקבלים', col_price: 'מחיר', choose: 'בחירת חבילה', on: 'פעיל בחשבון שלך',
      pilot: 'פיילוט ל-90 יום', pilot_who: 'קהילה או אזור אחד, לפני החלטה',
      person: 'SH✡MER Command', person_who: 'עירייה, מועצה, קב״ט, רכז קהילה',
      nat_site: 'SH✡MER Nature Command, אתר', nat_site_who: 'חווה, מסלול טיולים, מפעיל פעילות בשטח',
      nat_area: 'SH✡MER Nature Command, אזור', nat_area_who: 'מועצה אזורית, מחוז שמורות, גוף גנים וטבע',
      bundle: 'Command + Nature Command', bundle_who: 'מועצות שצריכות את שתי השכבות',
      p_once: '{n} ₪ חד פעמי', p_mo: '{n} ₪ לחודש', p_yr: 'או {n} ₪ לשנה', p_quote: 'אחרי הפיילוט: הצעת מחיר לפי מספר התושבים', vat: '+ מע״מ',
      i_layer_pick: 'שכבת אדם או שכבת טבע, לבחירתכם', i_layer_shomer: 'שכבת אדם: קריאות SOS ודיווחים מהקהילה, חי על המפה', i_layer_nature: 'שכבת טבע: דיווחים על בעלי חיים, אשפה, זיהום, מפגעים ושריפות', i_layer_both: 'שתי השכבות באותו חשבון, אירוע ששייך לשתיהן מופיע בשתיהן',
      i_area1: 'אזור אחד', i_site: 'אתר אחד, עד 5 ק״מ מנקודת המרכז', i_areas: 'עד {n} אזורים בשמות שלכם', i_terr: 'שטח השיפוט של המועצה ועד {n} אזורי טבע',
      i_seats: 'עד {n} כניסות לצוות', i_alert_p: 'התראת SOS בצליל, בהבהוב ובכיתוב על המסך', i_alert_n: 'הודעה על כל דיווח טבע חדש, על המסך ולקורא מסך',
      i_cases: 'מעקב תיק: דווח, בדרך, טופל, נסגר עם תוצאה', i_report: 'דוח להדפסה וקובץ CSV', i_tth: 'זמן טיפול חציוני ולפי סוג', i_resp: 'יומן תגובה וזמני תגובה לכל אירוע', i_90: '90 יום, ואחר כך מחליטים',
      note: 'בלי שמות, בלי טלפונים ובלי מיקום מדויק של אף משתמש: כל נקודה על המפה מעוגלת לכ-1 ק״מ.',
      f_h: 'בקשה להפעלת חבילה', f_intro: 'שלושה צעדים קצרים. נחזור אליכם לאישור תוך יום עסקים אחד.', f_step: 'צעד {n} מתוך 3',
      f_plan: 'איזו חבילה?', f_bill: 'איך משלמים?', f_bill_mo: 'חודשי', f_bill_yr: 'שנתי', f_bill_once: 'חד פעמי (פיילוט)', f_bill_q: 'הצעת מחיר', f_layer: 'איזו שכבה בפיילוט?', f_l_shomer: 'אדם', f_l_nature: 'טבע',
      f_org: 'שם הארגון', f_type: 'סוג הארגון', f_area: 'איזה אזור או אתר?', f_area_ph: 'למשל: יער בן שמן',
      t_city: 'עירייה או מועצה מקומית', t_region: 'מועצה אזורית', t_nature: 'גוף טבע או שמורה', t_site: 'חווה או מפעיל בשטח', t_other: 'אחר',
      f_name: 'שם איש הקשר', f_mail: 'אימייל', f_phone: 'טלפון (לא חובה)',
      f_next: 'הבא', f_back: 'חזרה', f_send: 'שליחת הבקשה', f_close: 'סגירה', f_copy: 'העתקת הפרטים', f_copied: 'הפרטים הועתקו',
      f_need: 'חסר: {n}', f_mail_bad: 'האימייל לא נראה תקין', f_review: 'בדקו את הפרטים',
      f_ok: 'הבקשה התקבלה. נחזור אליכם לאישור תוך יום עסקים אחד.',
      f_off: 'הבקשה עוד לא נשלחה: שליחה מהמסך הזה עוד לא מחוברת. שלחו את הפרטים ל-{m} ונחזור אליכם לאישור תוך יום עסקים אחד. שום דבר לא נשמר ולא נשלח מהמסך.',
      f_draft: 'אין תשלום במסך הזה.'
    },
    en: {
      h: 'SH✡MER packages', sub: 'Turn on one layer or both in the same account. No double charge. Prices before VAT.',
      col_plan: 'Package', col_get: 'What you get', col_price: 'Price', choose: 'Choose this package', on: 'Active on your account',
      pilot: '90-day pilot', pilot_who: 'One community or area, before you decide',
      person: 'SH✡MER Command', person_who: 'City and local councils, security officers, community coordinators',
      nat_site: 'SH✡MER Nature Command, Site', nat_site_who: 'Farms, hiking trails, outdoor operators',
      nat_area: 'SH✡MER Nature Command, Area', nat_area_who: 'Regional councils, reserve districts, parks bodies',
      bundle: 'Command + Nature Command', bundle_who: 'Councils that need both layers',
      p_once: '₪{n} one time', p_mo: '₪{n} a month', p_yr: 'or ₪{n} a year', p_quote: 'After the pilot: a quote by number of residents', vat: '+ VAT',
      i_layer_pick: 'Person layer or Nature layer, your choice', i_layer_shomer: 'Person layer: SOS calls and community reports, live on the map', i_layer_nature: 'Nature layer: reports on animals, dumping, pollution, hazards and fires', i_layer_both: 'Both layers in one account; an event that belongs to both shows in both',
      i_area1: 'One area', i_site: 'One site, up to 5 km from its centre', i_areas: 'Up to {n} areas, named by you', i_terr: 'The council territory and up to {n} nature areas',
      i_seats: 'Up to {n} team logins', i_alert_p: 'SOS alert with sound, flash and on-screen caption', i_alert_n: 'Notice of every new nature report, on screen and to screen readers',
      i_cases: 'Case tracking: reported, en route, handled, closed with an outcome', i_report: 'Printable report and CSV file', i_tth: 'Median time to handle, overall and by type', i_resp: 'Response log and response times for each event', i_90: '90 days, then you decide',
      note: 'No names, no phone numbers and no precise location of any user: every point on the map is rounded to about 1 km.',
      f_h: 'Request a package', f_intro: 'Three short steps. We will confirm within one business day.', f_step: 'Step {n} of 3',
      f_plan: 'Which package?', f_bill: 'How do you pay?', f_bill_mo: 'Monthly', f_bill_yr: 'Yearly', f_bill_once: 'One time (pilot)', f_bill_q: 'Quote', f_layer: 'Which layer for the pilot?', f_l_shomer: 'Person', f_l_nature: 'Nature',
      f_org: 'Organisation name', f_type: 'Type of organisation', f_area: 'Which area or site?', f_area_ph: 'For example: Ben Shemen Forest',
      t_city: 'City or local council', t_region: 'Regional council', t_nature: 'Nature body or reserve', t_site: 'Farm or outdoor operator', t_other: 'Other',
      f_name: 'Contact name', f_mail: 'Email', f_phone: 'Phone (optional)',
      f_next: 'Next', f_back: 'Back', f_send: 'Send request', f_close: 'Close', f_copy: 'Copy the details', f_copied: 'Details copied',
      f_need: 'Missing: {n}', f_mail_bad: 'That email does not look right', f_review: 'Check your details',
      f_ok: 'Request received. We will confirm within one business day.',
      f_off: 'Not sent yet: sending from this screen is not connected. Email these details to {m} and we will confirm within one business day. Nothing was saved or sent from this screen.',
      f_draft: 'No payment on this screen.'
    },
    ar: {
      h: 'باقات SH✡MER', sub: 'يمكن تشغيل طبقة واحدة أو الطبقتين في الحساب نفسه. بلا دفع مزدوج. الأسعار قبل ضريبة القيمة المضافة.',
      col_plan: 'الباقة', col_get: 'ماذا تحصلون', col_price: 'السعر', choose: 'اختيار هذه الباقة', on: 'مفعّلة في حسابكم',
      pilot: 'تجربة لمدة 90 يوماً', pilot_who: 'مجتمع أو منطقة واحدة، قبل اتخاذ القرار',
      person: 'SH✡MER Command', person_who: 'بلديات ومجالس محلية، مسؤولو أمن، منسّقو مجتمع',
      nat_site: 'SH✡MER Nature Command، موقع', nat_site_who: 'مزارع، مسارات تنزّه، منظّمو نشاطات في الطبيعة',
      nat_area: 'SH✡MER Nature Command، منطقة', nat_area_who: 'مجالس إقليمية، مناطق محميات، هيئات حدائق وطبيعة',
      bundle: 'Command + Nature Command', bundle_who: 'مجالس تحتاج الطبقتين',
      p_once: '{n} ₪ مرة واحدة', p_mo: '{n} ₪ شهرياً', p_yr: 'أو {n} ₪ سنوياً', p_quote: 'بعد التجربة: عرض سعر حسب عدد السكان', vat: '+ ض.ق.م',
      i_layer_pick: 'طبقة الأشخاص أو طبقة الطبيعة، حسب اختياركم', i_layer_shomer: 'طبقة الأشخاص: نداءات SOS وبلاغات المجتمع، مباشرة على الخريطة', i_layer_nature: 'طبقة الطبيعة: بلاغات عن حيوانات، نفايات، تلوّث، مخاطر وحرائق', i_layer_both: 'الطبقتان في حساب واحد؛ الحدث الذي يخص الطبقتين يظهر في كلتيهما',
      i_area1: 'منطقة واحدة', i_site: 'موقع واحد، حتى 5 كم من مركزه', i_areas: 'حتى {n} مناطق بأسماء تختارونها', i_terr: 'منطقة نفوذ المجلس وحتى {n} مناطق طبيعة',
      i_seats: 'حتى {n} حسابات دخول للفريق', i_alert_p: 'تنبيه SOS بصوت ووميض ونص على الشاشة', i_alert_n: 'إشعار بكل بلاغ طبيعة جديد، على الشاشة ولقارئ الشاشة',
      i_cases: 'متابعة الملف: تم الإبلاغ، في الطريق، تمت المعالجة، أُغلق مع نتيجة', i_report: 'تقرير للطباعة وملف CSV', i_tth: 'الوقت الوسيط للمعالجة، إجمالاً وحسب النوع', i_resp: 'سجل استجابة وأوقات الاستجابة لكل حدث', i_90: '90 يوماً، ثم تقرّرون',
      note: 'بلا أسماء وبلا أرقام هواتف وبلا موقع دقيق لأي مستخدم: كل نقطة على الخريطة مقرّبة إلى نحو 1 كم.',
      f_h: 'طلب تفعيل باقة', f_intro: 'ثلاث خطوات قصيرة. سنعود إليكم بالتأكيد خلال يوم عمل واحد.', f_step: 'الخطوة {n} من 3',
      f_plan: 'أي باقة؟', f_bill: 'كيف تدفعون؟', f_bill_mo: 'شهري', f_bill_yr: 'سنوي', f_bill_once: 'مرة واحدة (تجربة)', f_bill_q: 'عرض سعر', f_layer: 'أي طبقة في التجربة؟', f_l_shomer: 'أشخاص', f_l_nature: 'طبيعة',
      f_org: 'اسم المؤسسة', f_type: 'نوع المؤسسة', f_area: 'أي منطقة أو موقع؟', f_area_ph: 'مثلاً: غابة بن شيمن',
      t_city: 'بلدية أو مجلس محلي', t_region: 'مجلس إقليمي', t_nature: 'هيئة طبيعة أو محمية', t_site: 'مزرعة أو منظّم نشاطات', t_other: 'أخرى',
      f_name: 'اسم جهة الاتصال', f_mail: 'البريد الإلكتروني', f_phone: 'الهاتف (اختياري)',
      f_next: 'التالي', f_back: 'رجوع', f_send: 'إرسال الطلب', f_close: 'إغلاق', f_copy: 'نسخ التفاصيل', f_copied: 'تم نسخ التفاصيل',
      f_need: 'ناقص: {n}', f_mail_bad: 'البريد الإلكتروني لا يبدو صحيحاً', f_review: 'راجعوا التفاصيل',
      f_ok: 'تم استلام الطلب. سنعود إليكم بالتأكيد خلال يوم عمل واحد.',
      f_off: 'لم يُرسل الطلب بعد: الإرسال من هذه الشاشة غير موصول. أرسلوا التفاصيل إلى {m} وسنعود إليكم بالتأكيد خلال يوم عمل واحد. لم يُحفظ أو يُرسل أي شيء من هذه الشاشة.',
      f_draft: 'لا يوجد دفع في هذه الشاشة.'
    }
  };
  function L(l) { return W[l] ? l : 'he'; }
  function t(l, k, n) { var s = W[L(l)][k]; if (s == null) s = W.he[k]; if (s == null) s = k; return n == null ? s : String(s).replace('{n}', n).replace('{m}', n); }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function money(n) { return Number(n).toLocaleString('en-US'); }
  function dir(l) { return L(l) === 'en' ? 'ltr' : 'rtl'; }

  function includes(p, l) {
    var a = [];
    if (p.id === 'pilot') a.push(t(l, 'i_layer_pick'), t(l, 'i_area1'), t(l, 'i_seats', p.seats), t(l, 'i_alert_p') + ' / ' + t(l, 'i_alert_n'), t(l, 'i_report'), t(l, 'i_tth'), t(l, 'i_90'));
    if (p.id === 'person') a.push(t(l, 'i_layer_shomer'), t(l, 'i_area1'), t(l, 'i_seats', p.seats), t(l, 'i_alert_p'), t(l, 'i_resp'), t(l, 'i_report'));
    if (p.id === 'nat_site') a.push(t(l, 'i_layer_nature'), t(l, 'i_site'), t(l, 'i_seats', p.seats), t(l, 'i_alert_n'), t(l, 'i_cases'), t(l, 'i_report'), t(l, 'i_tth'));
    if (p.id === 'nat_area') a.push(t(l, 'i_layer_nature'), t(l, 'i_areas', p.areas), t(l, 'i_seats', p.seats), t(l, 'i_alert_n'), t(l, 'i_cases'), t(l, 'i_report'), t(l, 'i_tth'));
    if (p.id === 'bundle') a.push(t(l, 'i_layer_both'), t(l, 'i_terr', p.areas), t(l, 'i_seats', p.seats), t(l, 'i_alert_p'), t(l, 'i_alert_n'), t(l, 'i_cases'), t(l, 'i_resp'), t(l, 'i_report'), t(l, 'i_tth'));
    return a;
  }
  function priceHTML(p, l) {
    var x = p.price;
    if (x.quote) return '<b>' + esc(t(l, 'p_once', money(2500))) + '</b> <span>' + esc(t(l, 'pilot')) + '</span><span>' + esc(t(l, 'p_quote')) + '</span>';
    if (x.once) return '<b>' + esc(t(l, 'p_once', money(x.once))) + '</b><span>' + esc(t(l, 'vat')) + '</span>';
    return '<b>' + esc(t(l, 'p_mo', money(x.mo))) + '</b><span>' + esc(t(l, 'p_yr', money(x.yr))) + '</span><span>' + esc(t(l, 'vat')) + '</span>';
  }
  /* which plans an account already has, from its layers */
  function activeFor(layers) {
    var a = Array.isArray(layers) ? layers : [];
    var s = a.indexOf('shomer') >= 0, n = a.indexOf('nature') >= 0;
    return s && n ? 'bundle' : n ? 'nature' : s ? 'person' : '';
  }

  /* the price list as a table (used by the Command panel and by pricing.html) */
  NP.tableHTML = function (lang, opts) {
    var l = L(lang), o = opts || {}, act = activeFor(o.layers);
    var rows = PLANS.map(function (p) {
      var on = act && (p.id === act || (act === 'nature' && (p.id === 'nat_site' || p.id === 'nat_area')));
      return '<tr' + (on ? ' class="np-on"' : '') + '><th scope="row"><b>' + esc(t(l, p.id)) + '</b><span>' + esc(t(l, p.id + '_who')) + '</span>'
        + (on ? '<span class="np-act">' + esc(t(l, 'on')) + '</span>' : '') + '</th>'
        + '<td><ul>' + includes(p, l).map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></td>'
        + '<td class="np-price">' + priceHTML(p, l) + '</td>'
        + '<td><button type="button" class="np-choose" data-plan="' + p.id + '" aria-label="' + esc(t(l, 'choose') + ': ' + t(l, p.id)) + '">' + esc(t(l, 'choose')) + '</button></td></tr>';
    }).join('');
    return '<table class="np-tbl"><caption class="np-cap">' + esc(t(l, 'sub')) + '</caption><thead><tr><th scope="col">' + esc(t(l, 'col_plan')) + '</th><th scope="col">' + esc(t(l, 'col_get')) + '</th><th scope="col">' + esc(t(l, 'col_price')) + '</th><th scope="col"><span class="np-sr">' + esc(t(l, 'choose')) + '</span></th></tr></thead><tbody>' + rows + '</tbody></table>'
      + '<p class="np-note">' + esc(t(l, 'note')) + ' ' + esc(t(l, 'f_draft')) + '</p>';
  };
  NP.bind = function (host, lang, ctx) {
    host.querySelectorAll('.np-choose').forEach(function (b) { b.onclick = function () { NP.openForm(b.getAttribute('data-plan'), lang, ctx, b); }; });
  };

  /* ── dialogs: role=dialog, labelled, focus inside, Esc closes, focus goes back to the opener ── */
  function dialog(id, l, html, opener, wide) {
    var old = document.getElementById(id); if (old) old.remove();
    var ov = document.createElement('div'); ov.id = id; ov.className = 'acct-ov np-ov';
    ov.innerHTML = '<div class="acct-card np-card" role="dialog" aria-modal="true" aria-labelledby="' + id + '-h" dir="' + dir(l) + '" lang="' + L(l) + '"' + (wide ? ' style="max-width:860px"' : ' style="max-width:520px"') + '>' + html + '</div>';
    document.body.appendChild(ov);
    function close() { ov.remove(); try { if (opener && opener.focus) opener.focus(); } catch (_) {} }
    ov.addEventListener('click', function (e) { if (e.target === ov) close(); });
    ov.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { e.stopPropagation(); close(); return; }
      if (e.key !== 'Tab') return;
      var f = Array.prototype.filter.call(ov.querySelectorAll('button,input,select,textarea,a[href],[tabindex="0"]'), function (x) { return !x.disabled && x.offsetParent !== null; });
      if (!f.length) return; var a = f[0], z = f[f.length - 1];
      if (e.shiftKey && document.activeElement === a) { e.preventDefault(); z.focus(); } else if (!e.shiftKey && document.activeElement === z) { e.preventDefault(); a.focus(); }
    });
    var x = ov.querySelector('.acct-x'); if (x) x.onclick = close;
    var h = ov.querySelector('#' + id + '-h'); if (h) { h.setAttribute('tabindex', '-1'); try { h.focus(); } catch (_) {} }
    return { el: ov, close: close };
  }

  /* the packages panel inside Command */
  NP.openPanel = function (lang, ctx, opener) {
    var l = L(lang), c = ctx || {};
    var d = dialog('np-panel', l, '<div class="acct-head"><h3 id="np-panel-h">📦 ' + esc(t(l, 'h')) + '</h3><button type="button" class="acct-x" aria-label="' + esc(t(l, 'f_close')) + '">✕</button></div>'
      + '<div class="np-wrap">' + NP.tableHTML(l, { layers: c.layers }) + '</div>', opener || document.activeElement, true);
    NP.bind(d.el, l, c);
    return d;
  };

  /* the "choose plan" form: three short steps, then a review. Kept in memory only. */
  NP.openForm = function (planId, lang, ctx, opener) {
    var l = L(lang), c = ctx || {};
    var S = { step: 1, plan: PLANS.some(function (p) { return p.id === planId; }) ? planId : 'pilot', bill: '', layer: 'shomer', org: c.org || '', type: '', area: '', name: '', mail: '', phone: '', done: '' };
    var d = dialog('np-form', l, '<div id="np-form-body"></div>', opener || document.activeElement);
    var body = d.el.querySelector('#np-form-body');
    function plan() { return PLANS.filter(function (p) { return p.id === S.plan; })[0]; }
    function bills() { var x = plan().price; return x.once || x.quote ? [x.quote ? 'q' : 'once'] : ['mo', 'yr']; }
    function radio(name, val, label, cur) { return '<label class="np-rad"><input type="radio" name="' + name + '" value="' + esc(val) + '"' + (val === cur ? ' checked' : '') + '> <span>' + esc(label) + '</span></label>'; }
    function field(id, label, val, type, req, ph) { return '<label class="np-lbl" for="np-' + id + '">' + esc(label) + (req ? ' <span aria-hidden="true">*</span>' : '') + '</label><input class="np-in" id="np-' + id + '" type="' + (type || 'text') + '" value="' + esc(val) + '"' + (req ? ' required aria-required="true"' : '') + (ph ? ' placeholder="' + esc(ph) + '"' : '') + ' dir="' + (type === 'email' || type === 'tel' ? 'ltr' : 'auto') + '" autocomplete="' + (id === 'mail' ? 'email' : id === 'phone' ? 'tel' : id === 'name' ? 'name' : id === 'org' ? 'organization' : 'off') + '">'; }
    function summary() {
      var p = plan(), b = S.bill === 'mo' ? t(l, 'f_bill_mo') : S.bill === 'yr' ? t(l, 'f_bill_yr') : S.bill === 'q' ? t(l, 'f_bill_q') : t(l, 'f_bill_once');
      var tyL = S.type ? t(l, 't_' + S.type) : '';
      return [[t(l, 'f_plan'), t(l, p.id) + (p.id === 'pilot' ? ' (' + t(l, S.layer === 'nature' ? 'f_l_nature' : 'f_l_shomer') + ')' : '')], [t(l, 'f_bill'), b], [t(l, 'f_org'), S.org], [t(l, 'f_type'), tyL], [t(l, 'f_area'), S.area], [t(l, 'f_name'), S.name], [t(l, 'f_mail'), S.mail], [t(l, 'f_phone'), S.phone]].filter(function (r) { return r[1]; });
    }
    function draw(focusFirst) {
      if (bills().indexOf(S.bill) < 0) S.bill = bills()[0];
      var h = '<div class="acct-head"><h3 id="np-form-h">' + esc(t(l, 'f_h')) + '</h3><button type="button" class="acct-x" aria-label="' + esc(t(l, 'f_close')) + '">✕</button></div>';
      if (S.done) {
        h += '<div class="np-done" role="status">' + esc(S.done === 'ok' ? t(l, 'f_ok') : t(l, 'f_off', CONTACT)) + '</div>'
          + (S.done === 'ok' ? '' : '<dl class="np-sum">' + summary().map(function (r) { return '<dt>' + esc(r[0]) + '</dt><dd>' + esc(r[1]) + '</dd>'; }).join('') + '</dl>')
          + '<div class="np-acts">' + (S.done === 'ok' ? '' : '<button type="button" class="np-b" id="np-copy">' + esc(t(l, 'f_copy')) + '</button>') + '<button type="button" class="np-b pri" id="np-x2">' + esc(t(l, 'f_close')) + '</button></div><div class="np-live" aria-live="polite" id="np-live"></div>';
      } else {
        h += '<div class="acct-sub">' + esc(t(l, 'f_intro')) + '</div><div class="np-step" id="np-step">' + esc(S.step === 4 ? t(l, 'f_review') : t(l, 'f_step', S.step)) + '</div>';
        if (S.step === 1) {
          h += '<fieldset class="np-fs"><legend>' + esc(t(l, 'f_plan')) + '</legend>' + PLANS.map(function (p) { return radio('np-plan', p.id, t(l, p.id), S.plan); }).join('') + '</fieldset>'
            + '<fieldset class="np-fs"><legend>' + esc(t(l, 'f_bill')) + '</legend>' + bills().map(function (b) { var p = plan().price; var lb = b === 'mo' ? t(l, 'f_bill_mo') + ', ' + t(l, 'p_mo', money(p.mo)) : b === 'yr' ? t(l, 'f_bill_yr') + ', ' + t(l, 'p_yr', money(p.yr)).replace(/^(or|או|أو) /, '') : b === 'q' ? t(l, 'f_bill_q') : t(l, 'f_bill_once') + ', ' + t(l, 'p_once', money(p.once)); return radio('np-bill', b, lb + (b === 'q' ? '' : ' ' + t(l, 'vat')), S.bill); }).join('') + '</fieldset>'
            + (S.plan === 'pilot' ? '<fieldset class="np-fs"><legend>' + esc(t(l, 'f_layer')) + '</legend>' + radio('np-layer', 'shomer', t(l, 'f_l_shomer'), S.layer) + radio('np-layer', 'nature', t(l, 'f_l_nature'), S.layer) + '</fieldset>' : '');
        } else if (S.step === 2) {
          h += field('org', t(l, 'f_org'), S.org, 'text', true)
            + '<label class="np-lbl" for="np-type">' + esc(t(l, 'f_type')) + ' <span aria-hidden="true">*</span></label><select class="np-in" id="np-type" required aria-required="true"><option value=""></option>' + ['city', 'region', 'nature', 'site', 'other'].map(function (k) { return '<option value="' + k + '"' + (S.type === k ? ' selected' : '') + '>' + esc(t(l, 't_' + k)) + '</option>'; }).join('') + '</select>'
            + field('area', t(l, 'f_area'), S.area, 'text', true, t(l, 'f_area_ph'));
        } else if (S.step === 3) {
          h += field('name', t(l, 'f_name'), S.name, 'text', true) + field('mail', t(l, 'f_mail'), S.mail, 'email', true) + field('phone', t(l, 'f_phone'), S.phone, 'tel', false);
        } else {
          h += '<dl class="np-sum">' + summary().map(function (r) { return '<dt>' + esc(r[0]) + '</dt><dd>' + esc(r[1]) + '</dd>'; }).join('') + '</dl><p class="np-note">' + esc(t(l, 'f_draft')) + '</p>';
        }
        h += '<div class="np-err" id="np-err" role="alert"></div><div class="np-acts">'
          + (S.step > 1 ? '<button type="button" class="np-b" id="np-back">' + esc(t(l, 'f_back')) + '</button>' : '')
          + '<button type="button" class="np-b pri" id="np-next">' + esc(S.step === 4 ? t(l, 'f_send') : t(l, 'f_next')) + '</button></div>';
      }
      body.innerHTML = h;
      var x = body.querySelector('.acct-x'); if (x) x.onclick = d.close;
      var x2 = body.querySelector('#np-x2'); if (x2) x2.onclick = d.close;
      var cp = body.querySelector('#np-copy'); if (cp) cp.onclick = function () {
        var txt = summary().map(function (r) { return r[0] + ': ' + r[1]; }).join('\n');
        var ok = function () { var lv = body.querySelector('#np-live'); if (lv) lv.textContent = t(l, 'f_copied'); };
        try { navigator.clipboard.writeText(txt).then(ok, function () {}); } catch (_) {}
      };
      body.querySelectorAll('input[type=radio]').forEach(function (r) { r.onchange = function () { read(); if (r.name === 'np-plan') draw(false); }; });
      var bk = body.querySelector('#np-back'); if (bk) bk.onclick = function () { read(); S.step--; draw(true); };
      var nx = body.querySelector('#np-next'); if (nx) nx.onclick = next;
      body.querySelectorAll('input.np-in').forEach(function (i) { i.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); next(); } }); });
      if (focusFirst) { var f = S.done ? body.querySelector('.np-done') : body.querySelector('#np-step'); if (f) { f.setAttribute('tabindex', '-1'); try { f.focus(); } catch (_) {} } }
    }
    function read() {
      var g = function (n) { var r = body.querySelector('input[name="' + n + '"]:checked'); return r ? r.value : null; };
      if (S.step === 1) { S.plan = g('np-plan') || S.plan; S.bill = g('np-bill') || S.bill; S.layer = g('np-layer') || S.layer; }
      var v = function (id) { var e = body.querySelector('#np-' + id); return e ? String(e.value || '').trim().slice(0, 120) : null; };
      ['org', 'type', 'area', 'name', 'mail', 'phone'].forEach(function (k) { var x = v(k); if (x !== null) S[k] = x; });
    }
    function next() {
      read();
      var err = body.querySelector('#np-err'), miss = [];
      if (S.step === 2) { if (!S.org) miss.push(['org', 'f_org']); if (!S.type) miss.push(['type', 'f_type']); if (!S.area) miss.push(['area', 'f_area']); }
      if (S.step === 3) { if (!S.name) miss.push(['name', 'f_name']); if (!S.mail) miss.push(['mail', 'f_mail']); }
      if (miss.length) { err.textContent = t(l, 'f_need', miss.map(function (m) { return t(l, m[1]); }).join(', ')); var f = body.querySelector('#np-' + miss[0][0]); if (f) { f.setAttribute('aria-invalid', 'true'); f.focus(); } return; }
      if (S.step === 3 && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(S.mail)) { err.textContent = t(l, 'f_mail_bad'); var m = body.querySelector('#np-mail'); m.setAttribute('aria-invalid', 'true'); m.focus(); return; }
      if (S.step < 4) { S.step++; draw(true); return; }
      /* step 4: send. TODO: connect NaturePlans.submit to the sales inbox / CRM. Until then nothing leaves this screen. */
      var req = { plan: S.plan, billing: S.bill, pilotLayer: S.plan === 'pilot' ? S.layer : null, org: S.org, orgType: S.type, area: S.area, contact: S.name, email: S.mail, phone: S.phone, lang: l, at: Date.now() };
      if (typeof NP.submit === 'function') {
        var nx2 = body.querySelector('#np-next'); if (nx2) nx2.disabled = true;
        Promise.resolve().then(function () { return NP.submit(req); }).then(function () { S.done = 'ok'; draw(true); }, function () { S.done = 'off'; draw(true); });
      } else { S.done = 'off'; draw(true); }
    }
    draw(false);
    return d;
  };

  NP.PLANS = PLANS; NP.words = W; NP.activeFor = activeFor; NP.CONTACT = CONTACT;
})();
