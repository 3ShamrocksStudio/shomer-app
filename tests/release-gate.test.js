/* The release gate itself: what opens it and, above all, what does not. No network: GitHub's answers are made up here.
   (c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved. */
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), cp = require('child_process'), crypto = require('crypto');
const ROOT = path.resolve(__dirname, '..'), G = path.join(ROOT, 'tools/release-gate.js'), T = fs.mkdtempSync(path.join(os.tmpdir(), 'gate-'));
let bad = 0; const ok = (n, c, x) => { console.log((c ? 'PASS ' : 'FAIL ') + n + (c ? '' : '  ' + String(x).slice(-600))); if (!c) bad++; };
const env = Object.assign({}, process.env, { PROOF: path.join(T, 'proof.json'), GATE_WAIT: '0', GITHUB_REPOSITORY: 'o/r', GITHUB_TOKEN: 'x', GITHUB_RUN_ID: '77' }); delete env.GITHUB_OUTPUT; delete env.GITHUB_STEP_SUMMARY;
const node = (a, e) => { const r = cp.spawnSync('node', a, { cwd: ROOT, env: Object.assign({}, env, e || {}), encoding: 'utf8' }); return { code: r.status, out: r.stdout + r.stderr }; };
const S = JSON.parse(fs.readFileSync(path.join(ROOT, 'tools/release-gate.json'), 'utf8')).suites, print = node([G, 'print']).out.trim(), page = crypto.createHash('sha256').update(fs.readFileSync(path.join(ROOT, 'shomer.html'))).digest('hex');
const judge = change => { const d = fs.mkdtempSync(path.join(T, 'r-')); try { fs.unlinkSync(env.PROOF); } catch (e) {} const R = {}; S.forEach(s => { R[s.name] = { suite: s.name, ok: true, pass: Math.max(1, s.min || 0), failed: 0, why: [], page, print }; }); if (change) change(R); Object.keys(R).forEach(k => fs.writeFileSync(path.join(d, k + '.json'), typeof R[k] === 'string' ? R[k] : JSON.stringify(R[k]))); const r = node([G, 'verdict', d]); r.proof = fs.existsSync(env.PROOF); return r; };
const a = S[0].name, z = S[S.length - 1].name; let r;
r = judge(); ok('every suite passed: the gate opens and leaves a proof', r.code === 0 && r.proof, r.out);
const shut = (n, f) => { const r = judge(f); ok(n + ': closed, and no proof', r.code === 1 && !r.proof, r.out); };
shut('one failed check in the first suite', R => { R[a].ok = false; R[a].failed = 1; });
shut('one failed check in the last suite', R => { R[z].ok = false; R[z].failed = 1; });
shut('a failure that calls itself ok', R => { R[a].failed = 1; });
shut('one result is missing', R => { delete R[z]; });
shut('no result at all', R => { Object.keys(R).forEach(k => delete R[k]); });
shut('a result that can not be read', R => { R[a] = '{'; });
shut('a result of another page', R => { R[a].page = 'f'.repeat(64); });
shut('a result of other files', R => { R[a].print = 'f'.repeat(40); });
shut('a suite that checked nothing', R => { R[a].pass = 0; });
shut('a result of another suite', R => { R[a] = R[z]; });
ok('every suite says how many checks it must have', S.every(s => s.min >= 1), S.filter(s => !(s.min >= 1)).map(s => s.name));
[S.slice().sort((a, b) => b.min - a.min)[0]].forEach(s => shut('fewer checks than the list asks for', R => { R[s.name].pass = s.min - 1; }));
/* the publisher */
const stub = path.join(T, 'stub.js'); fs.writeFileSync(stub, 'const A=JSON.parse(process.env.ANSWERS);global.fetch=async u=>{const p=u.split("/repos/o/r")[1];const k=Object.keys(A).find(x=>p.includes(x));return k?{ok:true,status:200,json:async()=>A[k]}:{ok:false,status:500}};');
const run = (o) => Object.assign({ id: 5, path: '.github/workflows/release-gate.yml', repository: { full_name: 'o/r' }, head_repository: { full_name: 'o/r' }, event: 'push', status: 'completed', conclusion: 'success', head_branch: 'release/v1' }, o || {});
const art = n => ({ artifacts: [{ name: n, workflow_run: { id: 5 } }] }), P = 'release-proof-' + print;
const check = (o, more, noapk) => node(['-r', stub, G, 'check'].concat(noapk === false ? [] : ['--no-apk']), { ANSWERS: JSON.stringify(Object.assign({ ['name=' + P]: art(P), '/actions/runs/5': run(o) }, more || {})) });
r = check(); ok('a proof from a passed gate: may be published', r.code === 0 && /MAY BE PUBLISHED/.test(r.out), r.out);
const no = (n, r) => ok(n + ': nothing is published', r.code === 1 && /NOTHING IS PUBLISHED/.test(r.out) && !/MAY BE PUBLISHED/.test(r.out), r.out);
no('no proof for these files', check(null, { ['name=' + P]: { artifacts: [] } }));
no('the gate failed', check({ conclusion: 'failure' })); no('the gate was cancelled', check({ conclusion: 'cancelled' })); no('the gate is still running', check({ status: 'in_progress', conclusion: null }));
no('a proof made by another workflow', check({ path: '.github/workflows/other.yml' })); no('a proof from a copy of the repository', check({ head_repository: { full_name: 'x/r' } })); no('a proof from a pull request', check({ event: 'pull_request' })); no('a proof from a branch that is no release', check({ head_branch: 'main' }));
no('GitHub does not answer', node(['-r', stub, G, 'check', '--no-apk'], { ANSWERS: '{}' }));
const known = (JSON.parse(fs.readFileSync(path.join(ROOT, 'tools/release-gate.json'), 'utf8')).apk_known || []), blob = cp.execSync('git rev-parse HEAD:SHOMER.apk', { cwd: ROOT }).toString().trim(), AP = 'apk-proof-' + blob;
if (known.includes(blob)) { r = check(null, {}, false); ok('the app that was on the site before the gate: may stay', r.code === 0, r.out); }
else { const two = o => check(null, { ['name=' + AP]: { artifacts: [{ name: AP, workflow_run: { id: 9 } }] }, '/actions/runs/9': run(Object.assign({ id: 9, path: '.github/workflows/android-build.yml', head_branch: 'main' }, o || {})) }, false); ok('an app built on main by the Android workflow: may be published', two().code === 0, two().out); no('an app built elsewhere', two({ head_branch: 'x' })); }
/* a way back to a version from before the council screen: only that screen's own tests may be left out, and only by a page that was live */
{ const D = path.join(T, 'w'), g = (...a) => cp.execFileSync('git', ['-c', 'user.name=t', '-c', 'user.email=t@t', ...a], { cwd: D, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }), put = (f, v) => { fs.mkdirSync(path.dirname(path.join(D, f)), { recursive: true }); fs.writeFileSync(path.join(D, f), v); };
  const X = path.join(D, 'tools/release-gate.js'), L = (n, o) => JSON.stringify(Object.assign({ suites: n.map(x => ({ name: x, run: 'x', min: 2 })) }, o)); put('tools/release-gate.js', fs.readFileSync(G)); put('shomer.html', "var APP_VER='v1'; old"); put('tools/release-gate.json', L(['sos'])); g('init', '-q'); g('add', '-A'); g('commit', '-qm', '1'); put('shomer.html', "var APP_VER='v2'; new"); put('tools/release-gate.json', L(['sos', 'council-a'])); g('commit', '-qam', '2'); g('update-ref', 'refs/remotes/origin/main', 'HEAD');
  const go = (page, names, o) => { put('shomer.html', page); put('tools/release-gate.json', L(names, o)); g('commit', '-qam', 'x', '--allow-empty'); const d = path.join(T, 'wr'), pr = cp.execFileSync('node', [X, 'print'], { encoding: 'utf8' }).trim(); fs.rmSync(d, { recursive: true, force: true }); fs.mkdirSync(d); names.forEach(n => fs.writeFileSync(path.join(d, n + '.json'), JSON.stringify({ suite: n, ok: true, pass: 2, failed: 0, why: [], page: crypto.createHash('sha256').update(page).digest('hex'), print: pr }))); const r = cp.spawnSync('node', [X, 'verdict', d], { cwd: D, encoding: 'utf8', env: Object.assign({}, env, { PROOF: path.join(T, 'wp.json') }) }); return { code: r.status, out: r.stdout + r.stderr }; };
  const old = "var APP_VER='v3'; old", W = { way_back_to: 'v1', way_back_without: ['council-a', 'sos'] }; let r;
  r = go(old, ['sos'], W); ok('a way back to before the council screen, which says so: open', r.code === 0, r.out); r = go(old, ['sos'], { way_back_to: 'v1' }); ok('the same, but it does not say so: closed', r.code === 1, r.out);
  r = go(old, ['council-a'], W); ok('a way back without the SOS tests: closed', r.code === 1 && /sos: this suite/.test(r.out), r.out); r = go("var APP_VER='v3'; other", ['sos'], W); ok('a page that was never live leaves the council tests out: closed', r.code === 1, r.out); r = go("var APP_VER='v3'; other", ['sos'], {}); ok('a new version without the council tests: closed', r.code === 1, r.out); }
fs.rmSync(T, { recursive: true, force: true }); process.exit(bad ? 1 : 0);
