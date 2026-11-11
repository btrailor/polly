// Final verification of the Supernote plugin's flow, using the live credential.
//
// Node's fetch is used because Python's urllib3 on this Mac has a broken
// trust store (its certifi bundle lacks the Google Trust Services roots
// that Cloudflare's edge presents, so every TLS verification fails). That
// was the real cause of the "dropped connection" seen in earlier
// diagnostics -- not a server fault.
//
// This replays what the plugin does:
//   1. PROPFIND /.well-known/caldav for current-user-principal
//   2. PROPFIND the principal for calendar-home-set
//   3. PROPFIND Depth:1 on the home for the collections
//   4. REPORT a VEVENT query against each calendar collection
//
// and it checks BOTH passwords, to confirm which one the plugin needs.

const { execFileSync } = require('child_process');

const PW = execFileSync('security', ['find-generic-password', '-s', 'openclaw-taskhub-caldav', '-a', 'brett', '-w'], { encoding: 'utf8' }).trim();
const WEB_PW = JSON.parse(
  execFileSync('cat', ['/Users/brettgershon/.openclaw/workspace/main/.secrets/taskhub-account.json'], { encoding: 'utf8' }),
).web_password;

const BASE = 'https://taskhub.digitalartifacts.studio';
const DISCOVERY_BODY =
  '<?xml version="1.0" encoding="utf-8"?>' +
  '<propfind xmlns="DAV:" xmlns:C="urn:ietf:params:xml:ns:caldav">' +
  '<prop><displayname/><resourcetype/><C:supported-calendar-component-set/></prop></propfind>';

function headers(user, pass, depth, body) {
  const h = {
    Authorization: 'Basic ' + Buffer.from(`${user}:${pass}`).toString('base64'),
    Depth: String(depth),
    'Content-Type': 'application/xml; charset=utf-8',
  };
  if (body) h['Content-Length'] = String(Buffer.byteLength(body));
  return h;
}

async function propfind(url, user, pass, depth, body) {
  const res = await fetch(url, { method: 'PROPFIND', headers: headers(user, pass, depth, body), body });
  const text = res.status === 207 ? await res.text() : '';
  return { status: res.status, text };
}

async function report(url, user, pass, comp) {
  const body =
    '<?xml version="1.0" encoding="utf-8"?>' +
    '<C:calendar-query xmlns:D="DAV:" xmlns:C="urn:ietf:params:xml:ns:caldav">' +
    '<D:prop><D:getetag/><C:calendar-data/></D:prop>' +
    '<C:filter><C:comp-filter name="VCALENDAR">' +
    `<C:comp-filter name="${comp}"/></C:comp-filter></C:filter></C:calendar-query>`;
  const res = await fetch(url, { method: 'REPORT', headers: headers(user, pass, 1, body), body });
  const text = await res.text();
  return { status: res.status, count: (text.match(new RegExp(`BEGIN:${comp}`, 'g')) || []).length };
}

function parseCollections(xml) {
  const out = [];
  const re = /<response>(.*?)<\/response>/gs;
  let m;
  while ((m = re.exec(xml)) !== null) {
    const chunk = m[1];
    if (!/<resourcetype>[\s\S]*?<C:calendar\s*\/>/.test(chunk)) continue;
    const href = (chunk.match(/<href>(.*?)<\/href>/) || [])[1];
    const dn = (chunk.match(/<displayname>(.*?)<\/displayname>/) || [])[1];
    const comps = [...chunk.matchAll(/<C:comp name="(\w+)"/g)].map((x) => x[1]);
    if (href) out.push({ href, name: dn || '', comps });
  }
  return out;
}

(async () => {
  console.log('=== WHICH PASSWORD DOES THE PLUGIN NEED? ===');
  for (const [label, pw] of [['CalDAV password (keychain)', PW], ['web login password', WEB_PW]]) {
    const r = await propfind(`${BASE}/radicale/brett/`, 'brett', pw, 0, DISCOVERY_BODY);
    const verdict = r.status === 207 ? '(accepted)' : '(rejected)';
    console.log(`  ${label.padEnd(28)} -> ${r.status} ${verdict}`);
  }

  console.log('\n=== PLUGIN DISCOVERY WALK (CalDAV password) ===');
  const principal = await propfind(`${BASE}/.well-known/caldav`, 'brett', PW, 0,
    '<?xml version="1.0"?><propfind xmlns="DAV:"><prop><current-user-principal/></prop></propfind>');
  console.log(`  step 1 principal PROPFIND -> ${principal.status}`);
  const pHref = (principal.text.match(/<current-user-principal>[\s\S]*?<href>(.*?)<\/href>/) || [])[1];
  console.log(`         principal href = ${pHref}`);

  const home = await propfind(`${BASE}${pHref}`, 'brett', PW, 0,
    '<?xml version="1.0"?><propfind xmlns="DAV:" xmlns:C="urn:ietf:params:xml:ns:caldav"><prop><C:calendar-home-set/></prop></propfind>');
  console.log(`  step 2 home PROPFIND -> ${home.status}`);
  const homeHref = (home.text.match(/<C:calendar-home-set>[\s\S]*?<href>(.*?)<\/href>/) || [])[1];
  console.log(`         home href = ${homeHref}`);

  const disc = await propfind(`${BASE}${homeHref}`, 'brett', PW, 1, DISCOVERY_BODY);
  console.log(`  step 3 discovery PROPFIND -> ${disc.status}`);
  const cols = parseCollections(disc.text);
  const taskLists = cols.filter((c) => c.comps.includes('VTODO'));
  const calendars = cols.filter((c) => c.comps.includes('VEVENT'));
  console.log(`\n  Task lists (VTODO) [${taskLists.length}]`);
  for (const c of taskLists) console.log(`    - ${c.name}  ${c.comps}  ${c.href}`);
  console.log(`  Calendars (VEVENT) [${calendars.length}]`);
  for (const c of calendars) console.log(`    - ${c.name}  ${c.comps}  ${c.href}`);

  console.log('\n=== step 4: REPORT a VEVENT query on each calendar ===');
  for (const c of calendars) {
    const r = await report(`${BASE}${c.href}`, 'brett', PW, 'VEVENT');
    console.log(`  ${c.name.padEnd(10)} -> ${r.status}  VEVENTs=${r.count}`);
  }
  for (const c of taskLists) {
    const r = await report(`${BASE}${c.href}`, 'brett', PW, 'VTODO');
    console.log(`  ${c.name.padEnd(10)} -> ${r.status}  VTODOs=${r.count}`);
  }
})();
