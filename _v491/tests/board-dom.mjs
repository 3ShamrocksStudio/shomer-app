// Runs the real dashboard.html in jsdom, signed in, with the network, the map tiles and the geocoder faked.
// Needs jsdom and leaflet 1.9.4: JSDOM_DIR=/path/with/node_modules
import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module';
const req = createRequire(path.resolve(process.env.JSDOM_DIR || '.', 'x.js')); const { JSDOM, VirtualConsole } = req('jsdom');
const leaflet = fs.readFileSync(req.resolve('leaflet/dist/leaflet.js'), 'utf8');
export const tick = (ms = 30) => new Promise((r) => setTimeout(r, ms));
export async function board({ html = 'dashboard.html', user, answer, geo, log = [], rpc, store, token = 'T' }) {
  const inl = (s) => '<script>' + s.replace(/<\/script/gi, '<\\/script') + '</script>';
  let src = fs.readFileSync(html, 'utf8')
    .replace(/<script src="https:\/\/cdnjs[^>]*leaflet[^>]*><\/script>/, () => inl(leaflet))
    .replace(/<script src="https:\/\/cdn\.jsdelivr[^>]*supabase[^>]*><\/script>/, () => inl('window.supabase={createClient:function(){return window.__sb;}};'))
    .replace(/<script src="(shomer-pins\.js|shomer-cmd-map\.js)[^"]*"><\/script>/g, (_, f) => inl(fs.readFileSync(f, 'utf8')));
  const errors = [], navs = [], vc = new VirtualConsole(); vc.on('jsdomError', (e) => { if (/navigation/.test(e.message)) navs.push(1); if (!/Not implemented|Could not load/.test(e.message)) errors.push(e.message + ' ' + ((e.detail && e.detail.stack) || '').split('\n')[1]); });
  const dom = new JSDOM(src, { url: 'https://www.shomer-app.co.il/dashboard.html?evp=0', runScripts: 'dangerously', pretendToBeVisual: true, virtualConsole: vc, beforeParse(w) {
    w.matchMedia = () => ({ matches: false, addListener() {}, addEventListener() {} }); w.ResizeObserver = class { observe() {} disconnect() {} }; w.scrollTo = () => {};
    w.HTMLElement.prototype.scrollIntoView = () => {}; Object.defineProperty(w.HTMLElement.prototype, 'clientWidth', { get: () => 900 }); Object.defineProperty(w.HTMLElement.prototype, 'clientHeight', { get: () => 600 });
    w.AbortController = AbortController; w.AudioContext = undefined; const sess = { access_token: token, user }; for (const k in store || {}) w.localStorage.setItem(k, store[k]);
    w.__sb = { auth: { getSession: async () => ({ data: { session: w.__out ? null : sess } }), getUser: async () => ({ data: { user } }), onAuthStateChange: () => ({ data: { subscription: { unsubscribe() {} } } }), signOut: async () => ({}) } };
    w.fetch = async (u, o) => { u = String(u); log.push(u); const ok = (j) => ({ ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(j)), text: async () => JSON.stringify(j) });
      if (/crime-stats\.json/.test(u)) return ok(JSON.parse(fs.readFileSync('crime-stats.json', 'utf8')));
      if (/reverse/.test(u)) return geo ? ok(geo(u)) : { ok: false, json: async () => null };
      if (/dashfeed|command-feed/.test(u)) { let a = answer(u); if (a && /command-feed/.test(u) && !a.rows && !a.no) a = { rows: a, days: {}, ev: {}, on: 0 }; if (a && a.no) return { ok: false, status: 403, json: async () => ({ error: a.no }) }; return a ? ok(a) : { ok: false, status: 502, json: async () => null }; }
      if (rpc && /\/rest\/v1\/rpc\//.test(u)) { if (w.__off) throw new TypeError('Failed to fetch'); const r = await rpc(u.split('/rpc/')[1], JSON.parse(o.body), o.headers.Authorization, w); return { ok: !r.message, status: r.message ? 400 : 200, json: async () => JSON.parse(JSON.stringify(r)) }; }
      return { ok: false, status: 404, json: async () => null, text: async () => '' }; };
  } });
  const w = dom.window; await tick(400); return { w, log, errors, navs, text: (sel) => { const e = w.document.querySelector(sel); return e ? e.textContent.replace(/\s+/g, ' ').trim() : null; } };
}
