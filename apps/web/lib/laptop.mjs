// Server code only. Keep SatQuery secrets local to their respective trust boundaries.
import { createHash, createHmac, randomBytes } from 'node:crypto'

const digest = /^[a-f0-9]{64}$/
export const rasterHeaders = ['content-type', 'x-raster-name', 'x-raster-extension', 'x-sq-part']
export const chunk = 3 * 1024 ** 2

export function laptopCredentials(env) {
  const { SATQUERY_SITE: site, SATQUERY_BRIDGE: key, SATQUERY_CLIENT_HASHES: owner } = env
  if (typeof site !== 'string' || !/^https:\/\/[a-z0-9][a-z0-9-]{0,61}[a-z0-9]\.vercel\.app$/.test(site) ||
      !digest.test(owner) || !digest.test(key) || key === owner ||
      createHash('sha256').update(key).digest('hex') === owner ||
      env.SATQUERY_SPACE || env.SATQUERY_HF_TOKEN ||
      (env.VERCEL_ENV && env.VERCEL_ENV !== 'production')) return null
  return { site, key, owner }
}

export function laptopConfig(env) {
  const tunnel = env.SATQUERY_LAPTOP
  const provider = env.SATQUERY_TUNNEL ?? 'ngrok'
  const dev = provider === 'devtunnel' &&
    /^https:\/\/[a-z0-9][a-z0-9-]{0,56}[a-z0-9]-8787\.[a-z][a-z0-9]{1,9}\.devtunnels\.ms$/.test(tunnel)
  const validHost = dev || (provider === 'cloudflare'
    ? /^https:\/\/[a-z0-9][a-z0-9-]{0,61}[a-z0-9]\.trycloudflare\.com$/.test(tunnel)
    : provider === 'ngrok' && /^https:\/\/[a-z0-9][a-z0-9-]{0,61}[a-z0-9]\.ngrok-free\.(app|dev)$/.test(tunnel))
  const credentials = laptopCredentials(env)
  if (!validHost || typeof tunnel !== 'string' || !credentials) return null
  return { tunnel, provider, ...credentials }
}

// Reject operator mistakes before sending a credential. Microsoft verifies the
// signature at its edge. Decoding these claims never authenticates an API call.
export function devTunnelHeaders(config, token) {
  if (config?.provider !== 'devtunnel' || typeof token !== 'string' || token.length > 8192 ||
      !/^[\w-]+\.[\w-]+\.[\w-]+$/.test(token)) return null
  try {
    const claims = JSON.parse(Buffer.from(token.split('.')[1], 'base64url').toString('utf8'))
    const now = Date.now()/1000
    if (claims.iss !== 'https://tunnels.api.visualstudio.com/' || claims.scp !== 'connect' ||
        !Number.isSafeInteger(claims.exp) || claims.exp <= now ||
        !Number.isSafeInteger(claims.nbf) || claims.nbf > now ||
        typeof claims.tunnelId !== 'string' || typeof claims.clusterId !== 'string' ||
        config.tunnel !== 'https://'+claims.tunnelId+'-8787.'+claims.clusterId+'.devtunnels.ms') return null
    return {'x-tunnel-authorization':'tunnel '+token}
  } catch { return null }
}

// A reassigned Quick Tunnel must prove possession of the session key before
// the relay forwards a request. Domain separation keeps this out of the request MAC.
export function tunnelProof(config, requestMac) {
  return createHmac('sha256', Buffer.from(config.key, 'hex'))
    .update('satquery-quick-proof-v1\n' + requestMac).digest('hex')
}

export function signature(config, method, url, headers, body) {
  const meta = ['satquery-laptop-v1', config.site, config.owner, method, url,
    ...['x-sq-time', 'x-sq-nonce', ...rasterHeaders].map(name => headers.get(name))]
  return createHmac('sha256', Buffer.from(config.key, 'hex'))
    .update(JSON.stringify(meta)).update('\n').update(body).digest('hex')
}

export function sign(config, method, url, headers, body) {
  headers.set('origin', config.site)
  headers.set('x-sq-owner', config.owner)
  headers.set('x-sq-time', String(Date.now()))
  headers.set('x-sq-nonce', randomBytes(16).toString('hex'))
  headers.set('x-sq-mac', signature(config, method, url, headers, body))
}
