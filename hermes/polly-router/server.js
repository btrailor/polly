'use strict';

const http = require('http');
const fs = require('fs');
const path = require('path');

const CONFIG_PATH = path.join(__dirname, 'config.json');
const config = JSON.parse(fs.readFileSync(CONFIG_PATH, 'utf8'));

const PORT = config.port;
const HOST = config.host;
const LOG_FILE = path.join(__dirname, config.logFile || 'polly-router.log');

// --- Logging ---

const logStream = fs.createWriteStream(LOG_FILE, { flags: 'a' });

function log(message) {
  const ts = new Date().toISOString();
  const line = `[${ts}] ${message}`;
  logStream.write(line + '\n');
  // Also print to stdout for immediate visibility
  process.stdout.write(line + '\n');
}

// --- Backend health ---

const healthCache = new Map(); // backend name -> { healthy, checkedAt }
const HEALTH_CACHE_TTL = 10000; // 10 seconds for positive results

async function checkBackendHealth(backend, force = false) {
  const now = Date.now();
  const cached = healthCache.get(backend.name);
  // Use cache for positive results within TTL; always re-check if force=true
  if (!force && cached && cached.healthy && now - cached.checkedAt < HEALTH_CACHE_TTL) {
    return cached.healthy;
  }
  // If cached as unhealthy, only use cache for 3 seconds (quick retry suppression)
  if (!force && cached && !cached.healthy && now - cached.checkedAt < 3000) {
    return cached.healthy;
  }

  return new Promise((resolve) => {
    const url = new URL(backend.healthPath || '/v1/models', backend.url);
    const req = http.get(url, { timeout: 5000 }, (res) => {
      const healthy = res.statusCode === 200;
      healthCache.set(backend.name, { healthy, checkedAt: Date.now() });
      resolve(healthy);
    });
    req.on('error', () => {
      healthCache.set(backend.name, { healthy: false, checkedAt: Date.now() });
      resolve(false);
    });
    req.on('timeout', () => {
      req.destroy();
      healthCache.set(backend.name, { healthy: false, checkedAt: Date.now() });
      resolve(false);
    });
  });
}

// --- Routing ---

function selectBackend(modelField) {
  const model = (modelField || '').toLowerCase();

  // Check routing rules in order
  for (const rule of config.routing.rules) {
    for (const keyword of rule.match) {
      if (model.includes(keyword)) {
        const backend = config.backends.find(b => b.name === rule.backend);
        if (backend) {
          return { backend, reason: `model name matched keyword "${keyword}"` };
        }
      }
    }
  }

  // Default
  const defaultBackend = config.backends.find(b => b.name === config.routing.defaultBackend);
  if (defaultBackend) {
    return { backend: defaultBackend, reason: 'default routing (no keyword match)' };
  }

  return { backend: null, reason: 'no backend available' };
}

async function selectBackendWithFallback(modelField) {
  const { backend, reason } = selectBackend(modelField);
  if (!backend) return { backend: null, reason };

  const healthy = await checkBackendHealth(backend);
  if (healthy) {
    return { backend, reason: `${reason} — backend healthy` };
  }

  log(`Backend "${backend.name}" unhealthy — trying fallback chain`);
  for (const fbName of config.routing.fallbackChain) {
    if (fbName === backend.name) continue;
    const fb = config.backends.find(b => b.name === fbName);
    if (!fb) continue;
    const fbHealthy = await checkBackendHealth(fb, true);
    if (fbHealthy) {
      return { backend: fb, reason: `fallback from "${backend.name}" to "${fb.name}"` };
    }
  }

  return { backend: null, reason: 'all backends unhealthy' };
}

// --- Proxy ---

function proxyRequest(targetBackend, reqBody, clientRes, reqHeaders) {
  return new Promise((resolve, reject) => {
    const targetUrl = new URL('/v1/chat/completions', targetBackend.url);
    const isStream = reqBody.stream === true;

    // Strip parameters that local backends (Ollama, llama.cpp) don't support.
    // Hermes sends these for reasoning models, but they cause 400 errors on local endpoints.
    const STRIP_KEYS = new Set([
      'reasoning_effort',
      'reasoning',
      'thinking',
      'thinking_budget',
      'extended_thinking',
      'budget_tokens',
      'max_thinking_tokens',
    ]);
    const cleanedBody = {};
    for (const [key, value] of Object.entries(reqBody)) {
      if (!STRIP_KEYS.has(key)) {
        cleanedBody[key] = value;
      }
    }
    cleanedBody.model = targetBackend.model;

    // Tool filtering: reduce the tools array to only what the profile needs.
    // Hermes sends 44 tools; local models crawl under that payload.
    // The profile is identified via the X-Hermes-Profile header set in each profile's model.extra_headers.
    const profileHeader = (reqHeaders['x-hermes-profile'] || '');
    const profileName = Array.isArray(profileHeader) ? profileHeader[0] : profileHeader;
    if (profileName && config.toolFilters && config.toolFilters[profileName] && config.toolFilters[profileName].allow && Array.isArray(cleanedBody.tools)) {
      const allowed = new Set(config.toolFilters[profileName].allow);
      const originalCount = cleanedBody.tools.length;
      cleanedBody.tools = cleanedBody.tools.filter(t => {
        const name = (t.function && t.function.name) || t.name || '';
        return allowed.has(name);
      });
      log(`TOOLS filter profile="${profileName}" ${originalCount}→${cleanedBody.tools.length}`);
    }

    const postBody = JSON.stringify(cleanedBody);

    const options = {
      hostname: targetUrl.hostname,
      port: targetUrl.port,
      path: targetUrl.pathname,
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Content-Length': Buffer.byteLength(postBody),
        'Authorization': 'Bearer local-no-key-required',
      },
    };

    const proxyReq = http.request(options, (proxyRes) => {
      // Forward status and headers
      clientRes.writeHead(proxyRes.statusCode, proxyRes.headers);

      proxyRes.on('data', (chunk) => {
        clientRes.write(chunk);
      });

      proxyRes.on('end', () => {
        clientRes.end();
        resolve();
      });

      proxyRes.on('error', (err) => {
        reject(err);
      });
    });

    proxyReq.on('error', (err) => {
      reject(err);
    });

    proxyReq.on('timeout', () => {
      proxyReq.destroy(new Error('Backend request timeout'));
    });

    proxyReq.setTimeout(300000); // 5 min for long generations
    proxyReq.write(postBody);
    proxyReq.end();
  });
}

// --- HTTP Server ---

const server = http.createServer(async (req, res) => {
  // CORS headers
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization');

  if (req.method === 'OPTIONS') {
    res.writeHead(204);
    res.end();
    return;
  }

  // Health endpoint
  if (req.url === '/health') {
    const healths = {};
    for (const b of config.backends) {
      healths[b.name] = await checkBackendHealth(b);
    }
    const allHealthy = Object.values(healths).every(h => h === true);
    res.writeHead(allHealthy ? 200 : 503, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({
      status: allHealthy ? 'ok' : 'degraded',
      backends: healths,
      port: PORT,
    }, null, 2));
    return;
  }

  // Models endpoint — return all backend models as if they're one provider
  if (req.url === '/v1/models' && req.method === 'GET') {
    const seen = new Set();
    const models = [];
    // Always include polly-default first
    for (const id of ['polly-default', ...config.backends.flatMap(b => b.aliases)]) {
      if (!seen.has(id)) {
        seen.add(id);
        models.push({ id, object: 'model', created: Math.floor(Date.now() / 1000), owned_by: 'polly-router' });
      }
    }
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ object: 'list', data: models }));
    return;
  }

  // Chat completions endpoint
  if (req.url === '/v1/chat/completions' && req.method === 'POST') {
    let body = '';
    req.on('data', (chunk) => { body += chunk; });
    req.on('end', async () => {
      const startTime = Date.now();

      let reqBody;
      try {
        reqBody = JSON.parse(body);
      } catch (e) {
        res.writeHead(400, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ error: { message: 'Invalid JSON', type: 'invalid_request' } }));
        return;
      }

      const requestedModel = reqBody.model || 'polly-default';
      const { backend, reason } = await selectBackendWithFallback(requestedModel);

      if (!backend) {
        log(`REJECT model="${requestedModel}" reason="${reason}" latency=${Date.now() - startTime}ms`);
        res.writeHead(502, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({
          error: {
            message: 'No healthy backend available',
            type: 'server_error',
            detail: reason,
          }
        }));
        return;
      }

      log(`ROUTE model="${requestedModel}" → backend="${backend.name}" (model="${backend.model}") reason="${reason}"`);

      try {
        await proxyRequest(backend, reqBody, res, req.headers);
        const latency = Date.now() - startTime;
        log(`DONE  backend="${backend.name}" latency=${latency}ms stream=${reqBody.stream === true}`);
      } catch (err) {
        const latency = Date.now() - startTime;
        log(`ERROR backend="${backend.name}" latency=${latency}ms error="${err.message}"`);
        // Try to send error if headers not yet sent
        if (!res.headersSent) {
          res.writeHead(502, { 'Content-Type': 'application/json' });
          res.end(JSON.stringify({
            error: {
              message: `Backend "${backend.name}" failed: ${err.message}`,
              type: 'server_error',
            }
          }));
        } else {
          res.end();
        }
      }
    });
    return;
  }

  // 404 for everything else
  res.writeHead(404, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify({ error: { message: 'Not found', path: req.url } }));
});

server.listen(PORT, HOST, () => {
  log(`Polly-router listening on http://${HOST}:${PORT}`);
  log(`Backends: ${config.backends.map(b => `${b.name}(${b.url})`).join(', ')}`);
});

server.on('error', (err) => {
  log(`SERVER ERROR: ${err.message}`);
  process.exit(1);
});

process.on('SIGTERM', () => {
  log('SIGTERM received — shutting down');
  server.close(() => process.exit(0));
});

process.on('SIGINT', () => {
  log('SIGINT received — shutting down');
  server.close(() => process.exit(0));
});