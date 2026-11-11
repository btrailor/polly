// Does HTTP/2 reuse fail through this tunnel, and does response SIZE matter?
//
// The failing case is PROPFIND (1.3 KB) then REPORT (700 KB) on ONE reused
// connection. Node's https agent (HTTP/1.1) passed 10/10 on that. Python
// requests (HTTP/2) fails it consistently.
//
// The tablet's client is React Native's fetch -- HTTP/2 on both Android
// (OkHttp) and iOS (NSURLSession) -- so whether HTTP/2 reuse is broken
// matters for the tablet, not for my diagnostics.
//
// This tests node's pure HTTP/2 client and its HTTP/1.1 client against a
// SMALL response and a LARGE one, to separate the two variables.

const http2 = require('http2');
const https = require('https');
const { execFileSync } = require('child_process');

const PW = execFileSync(
  'security',
  ['find-generic-password', '-s', 'openclaw-taskhub-caldav', '-a', 'brett', '-w'],
  { encoding: 'utf8' },
).trim();

const HOST = 'taskhub.digitalartifacts.studio';
const BASE = `https://${HOST}`;
const AUTH = 'Basic ' + Buffer.from(`brett:${PW}`).toString('base64');
const ROUNDS = 8;

const SMALL = '<?xml version="1.0"?><propfind xmlns="DAV:"><prop><current-user-principal/></prop></propfind>';
const LARGE =
  '<?xml version="1.0"?><C:calendar-query xmlns:D="DAV:" ' +
  'xmlns:C="urn:ietf:params:xml:ns:caldav"><D:prop><D:getetag/>' +
  '<C:calendar-data/></D:prop><C:filter><C:comp-filter name="VCALENDAR">' +
  '<C:comp-filter name="VEVENT"/></C:comp-filter></C:filter></C:calendar-query>';

function h2Request(session, path, body) {
  return new Promise((resolve, reject) => {
    const stream = session.request({
      ':method': 'PROPFIND',
      ':path': path,
      authorization: AUTH,
      depth: '1',
      'content-type': 'application/xml; charset=utf-8',
      'content-length': String(Buffer.byteLength(body)),
    });
    let data = '';
    let status = 0;
    stream.setEncoding('utf8');
    stream.on('response', (h) => {
      status = Number(h[':status']);
    });
    stream.on('data', (c) => {
      data += c;
    });
    stream.on('end', () => resolve({ status, len: data.length, vevents: (data.match(/BEGIN:VEVENT/g) || []).length }));
    stream.on('error', reject);
    stream.end(body);
  });
}

function httpsRequest(agent, path, body) {
  return new Promise((resolve, reject) => {
    const req = https.request(
      {
        hostname: HOST,
        path,
        method: 'PROPFIND',
        agent,
        headers: {
          Authorization: AUTH,
          Depth: '1',
          'Content-Type': 'application/xml; charset=utf-8',
          'Content-Length': String(Buffer.byteLength(body)),
        },
      },
      (res) => {
        let data = '';
        res.setEncoding('utf8');
        res.on('data', (c) => {
          data += c;
        });
        res.on('end', () =>
          resolve({ status: res.statusCode, len: data.length, vevents: (data.match(/BEGIN:VEVENT/g) || []).length }),
        );
      },
    );
    req.on('error', reject);
    req.end(body);
  });
}

async function h2Trial(label, path, body) {
  let ok = 0;
  let fail = 0;
  let detail = '';
  const session = http2.connect(BASE);
  session.on('error', () => {});
  for (let i = 0; i < ROUNDS; i++) {
    try {
      const r = await h2Request(session, path, body);
      if (r.status === 207) {
        ok++;
        detail = ` vevents=${r.vevents}`;
      } else fail++;
    } catch (e) {
      fail++;
      detail = ` last=${e.message}`;
    }
  }
  session.close();
  console.log(`  ${label.padEnd(46)} ok=${ok} fail=${fail}${detail}`);
}

async function httpsTrial(label, path, body) {
  let ok = 0;
  let fail = 0;
  let detail = '';
  const agent = new https.Agent({ keepAlive: true, maxSockets: 1 });
  for (let i = 0; i < ROUNDS; i++) {
    try {
      const r = await httpsRequest(agent, path, body);
      if (r.status === 207) {
        ok++;
        detail = ` vevents=${r.vevents}`;
      } else fail++;
    } catch (e) {
      fail++;
      detail = ` last=${e.message}`;
    }
  }
  agent.destroy();
  console.log(`  ${label.padEnd(46)} ok=${ok} fail=${fail}${detail}`);
}

(async () => {
  console.log('=== HTTP/2 (node http2), one session reused ===');
  await h2Trial('small response (PROPFIND principal)', '/radicale/brett/', SMALL);
  await h2Trial('large response (REPORT 700KB)', '/radicale/brett/calendar/', LARGE);

  console.log('\n=== HTTP/1.1 (node https), one agent reused ===');
  await httpsTrial('small response (PROPFIND principal)', '/radicale/brett/', SMALL);
  await httpsTrial('large response (REPORT 700KB)', '/radicale/brett/calendar/', LARGE);
})();
