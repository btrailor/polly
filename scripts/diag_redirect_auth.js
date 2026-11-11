// Decisive test: does a redirect preserve the Authorization header?
//
// The tablet's last requests were:
//   PROPFIND http://192.168.1.199:9090/radicale  -> 307 Temporary Redirect
//                                               -> http://192.168.1.199:9090/radicale/
//
// The plugin's serverUrl is whatever Brett typed. If it has no trailing
// slash, the FIRST request lands on the 307. Whether the credential
// survives that redirect decides everything:
//
//   auth survives  -> 207, discovery works
//   auth dropped   -> 401, and the plugin throws AuthError, which is
//                     exactly the message "The server rejected those
//                     credentials"
//
// node's fetch follows redirects the way React Native's fetch does, so
// this reproduces the tablet's behaviour.

const http = require('http');
const { execFileSync } = require('child_process');

const PW = execFileSync(
  'security',
  ['find-generic-password', '-s', 'openclaw-taskhub-caldav', '-a', 'brett', '-w'],
  { encoding: 'utf8' },
).trim();

function authHeader() {
  return 'Basic ' + Buffer.from('brett:' + PW).toString('base64');
}

const BODY = '<?xml version="1.0"?><propfind xmlns="DAV:"><prop><current-user-principal/></prop></propfind>';

async function test(label, url, useFetch) {
  try {
    if (useFetch) {
      const res = await fetch(url, {
        method: 'PROPFIND',
        headers: {
          Authorization: authHeader(),
          Depth: '0',
          'Content-Type': 'application/xml; charset=utf-8',
        },
        body: BODY,
        redirect: 'follow',
      });
      const text = await res.text();
      console.log(`  ${label.padEnd(50)} -> ${res.status}  ${text.slice(0, 60).replace(/\n/g, ' ')}`);
      return res.status;
    }
    const u = new URL(url);
    const res = await new Promise((resolve, reject) => {
      const r = http.request(
        {
          hostname: u.hostname,
          port: u.port,
          path: u.pathname,
          method: 'PROPFIND',
          headers: {
            Authorization: authHeader(),
            Depth: '0',
            'Content-Type': 'application/xml; charset=utf-8',
            'Content-Length': Buffer.byteLength(BODY),
          },
        },
        (x) => {
          let d = '';
          x.on('data', (c) => (d += c));
          x.on('end', () => resolve({ status: x.statusCode, loc: x.headers.location, body: d }));
        },
      );
      r.on('error', reject);
      r.end(BODY);
    });
    console.log(`  ${label.padEnd(50)} -> ${res.status}  location=${res.loc || '-'}`);
    return res.status;
  } catch (e) {
    console.log(`  ${label.padEnd(50)} -> FAIL ${e.message}`);
    return 0;
  }
}

(async () => {
  console.log('=== the server answers the no-trailing-slash path with a redirect ===');
  await test('NO trailing slash, no redirect follow', 'http://192.168.1.199:9090/radicale', false);
  await test('with trailing slash, no redirect follow', 'http://192.168.1.199:9090/radicale/', false);

  console.log('\n=== fetch() FOLLOWS the redirect -- does the credential survive? ===');
  await test('fetch, NO trailing slash (follows 307)', 'http://192.168.1.199:9090/radicale', true);
  await test('fetch, WITH trailing slash', 'http://192.168.1.199:9090/radicale/', true);

  console.log('\n=== the public hostname, same two forms ===');
  await test('fetch, public NO trailing slash', 'https://taskhub.digitalartifacts.studio/radicale', true);
  await test('fetch, public WITH trailing slash', 'https://taskhub.digitalartifacts.studio/radicale/', true);

  console.log('\n=== what if the credential is NOT sent at all? ===');
  try {
    const res = await fetch('http://192.168.1.199:9090/radicale/', {
      method: 'PROPFIND',
      headers: { Depth: '0', 'Content-Type': 'application/xml; charset=utf-8' },
      body: BODY,
    });
    console.log(`  ${'no credential at all'.padEnd(50)} -> ${res.status}`);
  } catch (e) {
    console.log(`  no credential at all -> FAIL ${e.message}`);
  }
})();
