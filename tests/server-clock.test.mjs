// The calls function sends the server's clock fresh with every answer (cached rows, new clock), and the board keeps it under the same name.
import assert from 'node:assert/strict'; import fs from 'node:fs';
{ const t = fs.readFileSync('supabase/functions/command-feed/index.ts', 'utf8'), a = t.match(/return out\(200, [^;]*;/g); assert.equal(a.length, 2); assert(a.every((x) => /srv: Date\.now\(\) \}\)/.test(x))); }
assert.match(fs.readFileSync('dashboard.html', 'utf8'), /if\(ans&&ans\.srv\)\{ _srvSkew=ans\.srv-Date\.now\(\); window\._srvOk=1; \}/);
assert.equal((fs.readFileSync('dashboard.html', 'utf8').match(/auth\.signOut\((?!\{scope:'local'\}\))/g) || []).length, 0); for (const t of ['the server sends its own clock, fresh, with every answer', 'the board keeps that clock and counts by it', 'signing out on one screen signs out that screen only']) console.log('ok ' + t);
