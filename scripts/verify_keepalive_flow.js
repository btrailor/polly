// Verify the plugin's discover-then-list flow on a REUSED keep-alive
// connection -- the exact sequence the Supernote plugin performs.
//
// Node's fetch is used deliberately: Python's urllib3 on this Mac has a
// broken trust store (its certifi bundle is missing the Google Trust
// Services roots that Cloudflare's edge presents), so Python TLS
// verification fails against Cloudflare hosts. That was the real cause of
// the "dropped connection" seen in earlier diagnostics -- not a server
// fault and not a tunnel fault.

const https = require('https');
const { execFileSync } = require('child_process');

const PW = execFileSync(
  'security',
  ['find-generic-password', '-s', 'openclaw-taskhub-caldav', '-a', 'brett', '-w'],
  { encoding: 'utf8' },
).trim();

const BASE = 'https://taskhub.digitalartifacts.studio';
const ROUNDS = 10;

const DISCOVERY =
  '<?xml version="1.0" encoding="utf-8"?>' +
  '<propfind xmlns="DAV:" xmlns:C="urn:ietf:params:xml:ns:caldav">' +
  '<prop><displayname/><resourcetype/><C:supported-calendar-component-set/></prop></propfind>';

const VEVENTS =
  '<?xml version="1.0" encoding="utf-8"?>' +
  '<C:calendar-query xmlns:D="DAV:" xmlns:C="urn:ietf:params:xml:ns:caldav">' +
  '<D:prop><D:getetag/><C:calendar-data/></D:prop>' +
  '<C:filter><C:comp-filter name="VCALENDAR">' +
  '<C:comp-filter name="VEVENT"/></C:comp-filter></C:filter></C:calendar-query>';

const auth = 'Basic ' + Buffer.from(`brett:${PW}`).toString('base64');

// One keep-alive agent reused for every request in the round.
const agent = new https.Agent({ keepAlive: true, maxSockets: 1 });

function request(method, path, body) {
  return new Promise((resolve, reject) => {
    const opts = {
      hostname: 'taskhub.digitalartifacts.studio',
      path,
      method,
      agent,
      headers: {
        Authorization: auth,
        Depth: '1',
        'Content-Type': 'application/xml; charset=utf-8',
        'Content-Length': String(Buffer.byteLength(body || '')),
      },
    };
    const req = https.request(opts, (res) => {
      let data = '';
      res.setEncoding('utf8');
      res.on('data', (c) => {
        data += c;
      });
      res.on('end', () => resolve({ status: res.statusCode, vevents: (data.match(/BEGIN:VEVENT/g) || []).length }));
    });
    req.on('error', reject);
    if (body) req.write(body);
    req.end();
  });
}

(async () => {
  let ok = 0;
  let fail = 0;
  console.log('=== plugin flow on ONE reused keep-alive connection ===');
  for (let i = 1; i <= ROUNDS; i++) {
    try {
      const p = await request('PROPFIND', '/radicale/brett/', DISCOVERY);
      const r = await request('REPORT', '/radicale/brett/calendar/', VEVENTS);
      const good = p.status === 207 && r.status === 207 && r.vevents > 0;
      if (good) ok++;
      else fail++;
      console.log(`  round ${i}: PROPFIND=${p.status} REPORT=${r.status} vevents=${r.vevents} ${good ? 'ok' : 'BAD'}`);
    } catch (err) {
      fail++;
      console.log(`  round ${i}: FAIL ${err.message}`);
    }
  }
  console.log(`\n  --> ok=${ok} fail=${fail}`);
  agent.destroy();
})();
