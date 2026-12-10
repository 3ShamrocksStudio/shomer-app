/* Merges background-location + foreground-service permissions into the generated
   AndroidManifest.xml. Runs in CI after `cap add android`. */
const fs = require('fs');
const path = require('path');
const manifestPath = path.resolve(__dirname, '..', 'android', 'app', 'src', 'main', 'AndroidManifest.xml');
const additionsPath = path.resolve(__dirname, '..', 'android-config', 'AndroidManifest-additions.xml');
if (!fs.existsSync(manifestPath)) { console.log('no manifest yet — skipping'); process.exit(0); }
if (!fs.existsSync(additionsPath)) { console.log('no additions file — skipping'); process.exit(0); }
let manifest = fs.readFileSync(manifestPath, 'utf8');
const additions = fs.readFileSync(additionsPath, 'utf8');
// extract <uses-permission> lines from additions
const perms = (additions.match(/<uses-permission[^>]*\/>/g) || []);
let added = 0;
for (const p of perms) {
  const nameMatch = p.match(/android:name="([^"]+)"/);
  if (nameMatch && manifest.indexOf(nameMatch[1]) === -1) {
    manifest = manifest.replace('<application', '    ' + p + '\n    <application');
    added++;
  }
}
/* <uses-feature> lines (e.g. microphone optional) - same de-duplication by name. */
const feats = (additions.match(/<uses-feature[^>]*\/>/g) || []);
for (const f of feats) {
  const nm = f.match(/android:name="([^"]+)"/);
  if (nm && manifest.indexOf('"' + nm[1] + '"') === -1) { manifest = manifest.replace('<application', '    ' + f + '\n    <application'); added++; }
}
/* SHOMER's own foreground services live in android-config too — the merger used to
   drop them, so AlarmForegroundService and ShakeService never reached the APK. */
/* Self-closing form first (bounded so it cannot run past its own '>'), otherwise the
   full block. A single non-greedy pattern stopped at the <property/> INSIDE
   ShakeService and emitted an unterminated <service>, which broke manifest merge. */
const services = (additions.match(/<service\b[^>]*\/>|<service\b[\s\S]*?<\/service>/g) || []);
let svc = 0;
/* v458: the PLAY-SAFE build (SHOMER_PLAYSAFE=1) has no AccessibilityService at all, so the merged
   manifest carries no BIND_ACCESSIBILITY_SERVICE and Play needs no accessibility declaration. */
const PLAYSAFE = process.env.SHOMER_PLAYSAFE === '1';
if (PLAYSAFE) console.log('PLAY-SAFE build: VolumeA11yService left out');
for (const s of services) {
  const nm = s.match(/android:name="([^"]+)"/);
  if (PLAYSAFE && nm && /VolumeA11yService/.test(nm[1])) continue;
  /* Only inject SHOMER's OWN services. Plugin services (e.g. the background-geolocation
     one) already come from the plugin's AAR manifest; re-declaring them here makes the
     merger fail on conflicting attributes. */
  if (nm && nm[1].indexOf('il.co.shomerapp.') === 0 && manifest.indexOf(nm[1]) === -1) {
    manifest = manifest.replace('</application>', '        ' + s + '\n    </application>');
    svc++;
  }
}
/* Receivers (boot restart) — same SHOMER-owned filter as services. */
const receivers = (additions.match(/<receiver\b[^>]*\/>|<receiver\b[\s\S]*?<\/receiver>/g) || []);
let rcv = 0;
for (const rr of receivers) {
  const nm = rr.match(/android:name="([^"]+)"/);
  if (nm && nm[1].indexOf('il.co.shomerapp.') === 0 && manifest.indexOf(nm[1]) === -1) {
    manifest = manifest.replace('</application>', '        ' + rr + '\n    </application>');
    rcv++;
  }
}
console.log('applied', rcv, 'receiver(s)');
/* v454: SHOMER's own activities (the lock-screen SOS countdown), same filter. Self-closing only. */
const acts = (additions.match(/<activity\b[^>]*\/>/g) || []);
let act = 0;
for (const aa of acts) {
  const nm = aa.match(/android:name="([^"]+)"/);
  if (nm && nm[1].indexOf('il.co.shomerapp.') === 0 && manifest.indexOf(nm[1]) === -1) {
    manifest = manifest.replace('</application>', '        ' + aa + '\n    </application>');
    act++;
  }
}
console.log('applied', act, 'activit(ies)');
/* Invite App Links: the shomer-invite-links intent-filter goes inside MainActivity. */
const linkFilter = (additions.match(/<intent-filter android:autoVerify="true">[\s\S]*?<\/intent-filter>/) || [])[0];
if (linkFilter && manifest.indexOf('android:pathPrefix="/i"') === -1) {
  const actRe = /(<activity\b[^>]*android:name="[^"]*MainActivity"[\s\S]*?)(<\/activity>)/;
  if (actRe.test(manifest)) {
    manifest = manifest.replace(actRe, function (m, body, end) { return body + '            ' + linkFilter + '\n        ' + end; });
    console.log('applied invite App Links intent-filter to MainActivity');
  } else { console.log('MainActivity not found - App Links filter NOT applied'); }
}
/* v453: <queries> (TextToSpeech for the volume-SOS practice screen). */
const qs = (additions.match(/<queries>[\s\S]*?<\/queries>/) || [])[0];
if (qs && manifest.indexOf('android.intent.action.TTS_SERVICE') === -1) {
  manifest = manifest.replace('<application', qs + '\n    <application');
  console.log('applied <queries> (TTS_SERVICE)');
}
/* audit 1210: HTTPS only - point the app at SHOMER's network security config (cleartext off) and
   drop any usesCleartextTraffic="true" the Capacitor template added. */
manifest = manifest.replace(/\s+android:usesCleartextTraffic="true"/g, '');
if (manifest.indexOf('android:networkSecurityConfig') === -1) {
  manifest = manifest.replace(/<application\b/, '<application android:networkSecurityConfig="@xml/shomer_network_security_config" android:usesCleartextTraffic="false"');
  console.log('applied network security config (cleartext off)');
}
fs.writeFileSync(manifestPath, manifest);
console.log('applied', added, 'permission(s) and', svc, 'service(s) to AndroidManifest.xml');
