// Server code only. No local credential, Vercel secret or bearer travels through ngrok.
import { createHmac, randomBytes } from 'node:crypto'

const digest = /^[a-f0-9]{64}$/
export const rasterHeaders = ['content-type', 'x-raster-name', 'x-raster-extension', 'x-sq-part']
export const chunk = 3 * 1024 ** 2

export function laptopConfig(env) {
  const { SATQUERY_LAPTOP: tunnel, SATQUERY_SITE: site, SATQUERY_BRIDGE: key,
    SATQUERY_CLIENT_HASHES: owner } = env
  if (!/^https:\/\/[a-z0-9][a-z0-9-]{0,61}[a-z0-9]\.ngrok-free\.(app|dev)$/.test(tunnel) ||
      !/^https:\/\/[a-z0-9][a-z0-9-]{0,61}[a-z0-9]\.vercel\.app$/.test(site) ||
      !digest.test(owner) || !digest.test(key) || key === owner ||
      env.SATQUERY_SPACE || env.SATQUERY_HF_TOKEN ||
      (env.VERCEL_ENV && env.VERCEL_ENV !== 'production')) return null
  return { tunnel, site, key, owner }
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
