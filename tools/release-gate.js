#!/usr/bin/env node
/* THE RELEASE GATE. Nothing reaches a user unless every release test passed on GitHub for exactly these files.
   A failed gate blocks the site and the Android app. Never skip, weaken or temporarily disable a test to ship.

   1. Push the finished version to a branch release/<version>. The workflow "Release gate" runs every suite listed in tools/release-gate.json.
   2. Each suite writes down its result. The last job (verdict) passes only if every listed suite handed in a result, for this very page,
      with no failure, and at least as many checks as the list says. A result that is missing is a failure.
   3. Only then is there a proof for these files (an artifact named after their fingerprint, made by that run).
   4. The site (site.yml) and the Android app (android-build.yml) each ask for the proof first. No proof, or no answer: nothing is published.

   node tools/release-gate.js plan                  the list, as a job matrix
   node tools/release-gate.js run <suite>           run one suite and write result/<suite>.json
   node tools/release-gate.js verdict <dir>         judge all results; prints the fingerprint
   node tools/release-gate.js check                 is there a proof for the files checked out here? (exit 1 = publish nothing)
   node tools/release-gate.js print                 the fingerprint of the files checked out here
   (c) 2026-2027 3Shamrocks Studio (Dave Markovich). All rights reserved. */
'use strict';
const fs = require('fs'), path = require('path'), cp = require('child_process'), crypto = require('crypto');
const ROOT = path.resolve(__dirname, '..'), LIST = 'tools/release-gate.json', WF = '.github/workflows/release-gate.yml', APKWF = '.github/workflows/android-build.yml';
const git = (...a) => cp.execFileSync('git', a, { cwd: ROOT, maxBuffer: 1 << 28, stdio: ['ignore', 'pipe', 'ignore'] }).toString();
const tryGit = (...a) => { try { return git(...a); } catch (e) { return ''; } };
const sha = b => crypto.createHash('sha256').update(b).digest('hex');
const stop = m => { console.log('::error::' + m); process.exit(1); };
const list = () => JSON.parse(fs.readFileSync(path.join(ROOT, LIST), 'utf8'));
/* Everything in the repository counts: pages, rules, native code, tests and this gate. Two files are outside it, because they are made after
   the tests: the built app (it has a proof of its own, below) and the stamp for the check on the computer that pushes. */
const OUTSIDE = ['SHOMER.apk', 'tools/ft/link-pass.json'];
const fingerprint = (at = 'HEAD') => sha(git('ls-tree', '-r', '-z', at).split('\0').filter(l => l && !OUTSIDE.includes(l.split('\t')[1])).sort().join('\n')).slice(0, 40);
const page = () => sha(fs.readFileSync(path.join(ROOT, 'shomer.html')));

function plan() { console.log('suites=' + JSON.stringify(list().suites.map(s => ({ name: s.name, webkit: !!s.webkit, screen: !!s.screen })))); }

function run(name) {
  const A = list(), s = A.suites.find(x => x.name === name); if (!s) stop('no such suite: ' + name);
  const r = cp.spawnSync('bash', ['-o', 'pipefail', '-c', s.run], { cwd: ROOT, env: Object.assign({}, process.env, s.env || {}, A.way_back_to ? { FT_WAY_BACK_TO: A.way_back_to } : {}), maxBuffer: 1 << 29, timeout: (s.minutes || 30) * 60000, killSignal: 'SIGKILL' });
  const out = String(r.stdout || '') + String(r.stderr || ''), L = out.split('\n');
  const pass = L.filter(l => /^\s*(PASS|ok|✓)(\s|:|$)/.test(l)).length, bad = L.filter(l => /^\s*(FAIL|not ok|✗)(\s|:|$)/.test(l)), said = !s.must || out.includes(s.must);
  let wall = ''; try { wall = cp.execFileSync('bash', ['.github/demo/netwall.sh', 'report'], { cwd: ROOT }).toString(); } catch (e) { wall = 'WALL NOT OK ' + (e.stdout || ''); }
  console.log(L.filter(l => !/^\s*(PASS|ok|✓)(\s|:|$)/.test(l) && l.length < 2000).join('\n').slice(-20000));
  bad.forEach(x => console.log('FAILED CHECK: ' + x.trim().slice(0, 1500)));   // whole and always: the text above is cut
  const why = []; if (r.status !== 0) why.push('it ended with ' + (r.error ? r.error.code : r.signal || r.status)); if (bad.length) why.push(bad.length + ' failed'); if (!(s.min >= 1)) why.push('the list does not say how many checks it must have'); if (pass < Math.max(1, s.min || 0)) why.push('only ' + pass + ' checks passed, ' + s.min + ' expected'); if (!said) why.push('it never said "' + s.must + '"'); if (!/THROUGH 0\b/.test(wall)) why.push('the test wall is not clean');
  const res = { suite: name, ok: !why.length, attempt: +process.env.GITHUB_RUN_ATTEMPT || 1, pass, failed: bad.length, why, page: page(), print: fingerprint(), fails: bad.slice(0, 20).map(x => x.slice(0, 300)) };
  fs.mkdirSync(path.join(ROOT, 'result'), { recursive: true }); fs.writeFileSync(path.join(ROOT, 'result', name + '.json'), JSON.stringify(res, null, 1));
  console.log((res.ok ? 'SUITE PASSED ' : 'SUITE FAILED ') + name + ': ' + pass + ' passed, ' + bad.length + ' failed' + (why.length ? ' (' + why.join('; ') + ')' : ''));
  if (!res.ok) stop('the suite ' + name + ' did not pass: ' + why.join('; ') + '. This version must not reach anyone.');
}

/* the page of a version that was live before, only its number is new: the way back */
function wasLive() { const bare = t => t.replace(/var APP_VER='v\d+'/, ''), cur = bare(fs.readFileSync(path.join(ROOT, 'shomer.html'), 'utf8'));
  return tryGit('log', '-n', '80', '--format=%H', 'origin/main', '--', 'shomer.html').split('\n').filter(Boolean).some(c => bare(tryGit('show', c + ':shomer.html')) === cur); }

function verdict(dir) {
  const A = list(), S = A.suites, why = [], rows = [], P = page(), F = fingerprint(), back = wasLive();
  if (!S.length) why.push('the list of suites is empty');
  /* A way back is a page that was live before. It can not pass tests for faults that were found and fixed after it, so link.py leaves those out and says so
     (way_back_to in the list). Everything else is asked of it. No other page may use that. */
  if (A.way_back_to && !back) why.push('the list says this is a way back to ' + A.way_back_to + ', but this page was never live');
  if (back) console.log('The page is a version that was live before (the way back).');
  for (const s of S) { let r = null; try { r = JSON.parse(fs.readFileSync(path.join(dir, s.name + '.json'), 'utf8')); } catch (e) {}
    if (!r) { why.push(s.name + ': no result'); rows.push([s.name, 'NO RESULT', '']); continue; }
    const bad = []; if (r.suite !== s.name) bad.push('a result of another suite'); if (r.ok !== true || r.failed !== 0) bad.push('failed: ' + (r.why || []).join('; ')); if (!(s.min >= 1) || !(r.pass >= s.min)) bad.push('too few checks'); if (r.page !== P || r.print !== F) bad.push('tested on other files');
    if (bad.length) why.push(s.name + ': ' + bad.join(', ')); rows.push([s.name, (bad.length ? 'FAILED' : 'passed') + (r.attempt > 1 ? ' (try ' + r.attempt + ')' : ''), r.pass + ' / ' + r.failed]); }
  /* a version can't pass by asking less than the version before it: same suites or more, and no fewer checks in each */
  const notes = []; if (!tryGit('rev-parse', 'origin/main').trim()) why.push('main could not be read, so nobody can tell whether tests were taken away');
  const before = tryGit('show', 'origin/main:' + LIST); if (before) for (const o of JSON.parse(before).suites) { const n = S.find(x => x.name === o.name); if (!n) { if (back && A.way_back_to && /^council-/.test(o.name) && (A.way_back_without || []).includes(o.name)) { notes.push(o.name + ': not asked, ' + A.way_back_to + ' has no council screen of this kind'); continue; } why.push(o.name + ': this suite is on main and was taken off the list'); continue; } if (!back && (n.min || 0) < (o.min || 0)) why.push(o.name + ': asks for fewer checks than main does'); for (const k of ['run', 'must', 'env']) if (JSON.stringify(n[k]) !== JSON.stringify(o[k])) notes.push(o.name + ': "' + k + '" is not what it is on main'); }
  const T = tryGit('diff', '--name-only', 'origin/main', 'HEAD', '--', 'tests', 'tools', '.github').split('\n').filter(Boolean); if (T.length) notes.push('test files that are not the same as on main: ' + T.join(', '));
  const md = ['| Suite | Result | Passed / failed |', '|---|---|---|', ...rows.map(r => '| ' + r.join(' | ') + ' |'), '', ...notes.map(x => '- Look at this: ' + x)].join('\n'); notes.forEach(x => console.log('LOOK: ' + x)); console.log(rows.map(r => r.join('  ')).join('\n')); if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, (why.length ? '## NOT passed: this version must not reach anyone\n' : '## Passed\n') + md + '\n');
  if (why.length) { why.forEach(w => console.log('::error::' + w)); stop('The release gate is closed: ' + why.length + ' things are wrong.'); }
  fs.writeFileSync(process.env.PROOF || path.join(ROOT, 'proof.json'), JSON.stringify({ print: F, page: P, version: (fs.readFileSync(path.join(ROOT, 'shomer.html'), 'utf8').match(/var APP_VER='(v\d+)'/) || [])[1], suites: rows }, null, 1));
  if (process.env.GITHUB_OUTPUT) fs.appendFileSync(process.env.GITHUB_OUTPUT, 'print=' + F + '\n'); console.log('GATE OPEN for ' + F + ': ' + S.length + ' suites, all passed.');
}

function github() {
  const repo = process.env.GITHUB_REPOSITORY, H = { Accept: 'application/vnd.github+json', Authorization: 'Bearer ' + process.env.GITHUB_TOKEN };
  const api = async p => { const r = await fetch('https://api.github.com/repos/' + repo + p, { headers: H }); if (!r.ok) throw new Error('GitHub answered ' + r.status + ' for ' + p.split('?')[0]); return r.json(); };
  const proven = async (name, wf, fits) => { for (const a of (await api('/actions/artifacts?per_page=100&name=' + name)).artifacts) { if (a.name !== name || !a.workflow_run) continue; const r = await api('/actions/runs/' + a.workflow_run.id);
    if (r.path.split('@')[0] === wf && r.repository.full_name === repo && r.head_repository && r.head_repository.full_name === repo && fits(r)) return r; } return null; };
  return { api, proven };
}
const passed = r => r.event === 'push' && r.status === 'completed' && r.conclusion === 'success' && /^release\//.test(r.head_branch);

async function check() {
  const { api, proven } = github();
  const F = fingerprint(); console.log('These files: ' + F + '  (page ' + page().slice(0, 16) + ')'); let r, why = [];
  try {
    /* the proof is there a moment before its run is over: wait for the end, it is not taken on trust */
    for (let i = process.env.GATE_WAIT === undefined ? 9 : +process.env.GATE_WAIT; i > 0; i--) { const a = (await api('/actions/artifacts?per_page=100&name=release-proof-' + F)).artifacts[0]; if (!a || !a.workflow_run || (await api('/actions/runs/' + a.workflow_run.id)).status === 'completed') break; await new Promise(k => setTimeout(k, 20000)); }
    r = await proven('release-proof-' + F, WF, passed);
    if (r) console.log('Every release test passed for exactly these files: run ' + r.id + ', branch ' + r.head_branch); else why.push('no passed release gate for exactly these files. Push them to release/<version> and let every test pass first');
    if (!process.argv.includes('--no-apk')) { const blob = git('rev-parse', 'HEAD:SHOMER.apk').trim(), known = (list().apk_known || []).includes(blob), own = known ? null : await proven('apk-proof-' + blob, APKWF, r => r.head_branch === 'main' /* it is made only after the gate's proof, the build and the manifest check; what goes red later does not change the app */);
      if (known || own) console.log('The Android app on the site: ' + (known ? 'the one that was there already' : 'built by run ' + own.id)); else why.push('SHOMER.apk was not built by the Android workflow from a version that passed'); }
  } catch (e) { why.push('the proof could not be read (' + e.message + ')'); }
  if (why.length) { if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, '## Nothing was published\n- ' + why.join('\n- ') + '\n'); stop('NOTHING IS PUBLISHED: ' + why.join('; ')); }
  console.log('MAY BE PUBLISHED'); if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, '## May be published\nEvery release test passed for these files.\n');
}
const [, , what, arg] = process.argv;
if (what === 'plan') plan(); else if (what === 'run') run(arg); else if (what === 'verdict') verdict(path.resolve(arg)); else if (what === 'check') check(); else if (what === 'print') console.log(fingerprint()); else stop('plan | run <suite> | verdict <dir> | check | print');
