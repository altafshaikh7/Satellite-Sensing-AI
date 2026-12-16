// Server-only Vercel function. The browser sends an individual SatQuery token.
import { createHash, timingSafeEqual } from 'node:crypto'

import { devTunnelHeaders, laptopConfig, rasterHeaders, sign, tunnelProof } from '../lib/laptop.mjs'

export async function relay(request, env, upstream = fetch) {
  const fail = (status, code) => Response.json({error:{code}}, {
    status, headers:{'Cache-Control':'no-store'}
  })
  const {SATQUERY_SITE: site, SATQUERY_SPACE: space, SATQUERY_BRIDGE: bridge,
    SATQUERY_HF_TOKEN: token, SATQUERY_CLIENT_HASHES: clients} = env
  const temporary = env.SATQUERY_LAPTOP !== undefined || env.SATQUERY_TUNNEL !== undefined
  const laptop = temporary && laptopConfig(env)
  if (temporary ? !laptop : !/^https:\/\/[a-z0-9.-]+$/.test(site) || !/^https:\/\/[a-z0-9-]+\.hf\.space$/.test(space)
      || !/^[0-9a-f]{64}$/.test(bridge) || !token || !clients) return fail(503,'RELAY_NOT_CONFIGURED')
  const microsoft = laptop?.provider === 'devtunnel'
  const edge = microsoft ? devTunnelHeaders(laptop, env.SATQUERY_DEVTUNNEL_TOKEN) : {}
  if (!edge || (!microsoft && env.SATQUERY_DEVTUNNEL_TOKEN !== undefined))
    return fail(503,'RELAY_NOT_CONFIGURED')
  const {headers, method} = request
  const url = new URL(request.url)
  if (!['GET','POST','DELETE'].includes(method) || url.origin !== site ||
      (method !== 'GET' && headers.get('origin') !== site) ||
      (headers.has('origin') && headers.get('origin') !== site) ||
      headers.get('x-satquery-request') !== '1') return fail(403,'CROSS_ORIGIN_DENIED')
  if (temporary && (url.searchParams.getAll('route').length > 1 ||
      (url.pathname !== '/api/relay' && url.searchParams.has('route') && url.searchParams.get('route') !== url.pathname.slice(5)))) return fail(400,'AMBIGUOUS_ROUTE')
  const auth = /^Bearer ([A-Za-z0-9_-]{32,128})$/.exec(headers.get('authorization') || '')
  if (!auth) return fail(401,'SATQUERY_TOKEN_REQUIRED')
  const owner = createHash('sha256').update(auth[1]).digest('hex')
  if (!clients.split(',').includes(owner)) return fail(401,'SATQUERY_TOKEN_REQUIRED')
  const route = url.pathname === '/api/relay' ? url.searchParams.get('route') : url.pathname.slice(5)
  if (!route || !/^(status|overview|images|capabilities|plans|operations|pairs|analyses|evaluations)(\/[a-z0-9_-]+)*$/.test(route))
    return fail(404,'UNKNOWN_ROUTE')
  const target = new URL('/api/'+route, temporary ? laptop.tunnel : space)
  for (const name of ['offset','limit']) {
    const v = url.searchParams.get(name)
    if (v !== null && /^\d{1,9}$/.test(v)) target.searchParams.set(name, v)
  }
  const out = temporary ? new Headers(edge) : new Headers({'X-HF-Authorization':'Bearer '+token, 'X-SQ-Bridge':bridge, 'X-SQ-Owner':owner})
  for (const name of rasterHeaders) {
    if (headers.has(name)) out.set(name, headers.get(name))
  }
  const max = route === 'images' ? 3 * 1024**2 : 16384
  if (Number(headers.get('content-length')) > max) return fail(413,'REQUEST_TOO_LARGE')
  try {
    const body = method === 'POST' ? await request.arrayBuffer() : undefined
    if (body && body.byteLength > max) return fail(413,'REQUEST_TOO_LARGE')
    const signal = AbortSignal.timeout(105000)
    if (microsoft || laptop?.provider === 'cloudflare') {
      // Never send imagery or user queries to a stale/reassigned Quick Tunnel.
      const probe = new URL('/api/bridge-proof',laptop.tunnel)
      const proofHeaders = new Headers(edge)
      sign(laptop,'GET',probe.href,proofHeaders,new Uint8Array())
      const response = await upstream(probe,{method:'GET',headers:proofHeaders,
        redirect:'manual',cache:'no-store',signal})
      await response.body?.cancel()
      if (response.status === 429) return fail(429,'CAPACITY_OR_QUOTA_LIMIT')
      const proof = response.headers.get('x-sq-proof')
      const expected = tunnelProof(laptop,proofHeaders.get('x-sq-mac'))
      if (response.status !== 204 || !proof || !/^[a-f0-9]{64}$/.test(proof) ||
          !timingSafeEqual(Buffer.from(proof),Buffer.from(expected)))
        return fail(503,'PRIVATE_BACKEND_UNAVAILABLE')
    }
    if (temporary) sign(laptop,method,target.href,out,new Uint8Array(body))
    const response = await upstream(target, {method,headers:out,body,redirect:'manual',
      signal,cache:'no-store'})
    if (response.status === 429) return fail(429,'CAPACITY_OR_QUOTA_LIMIT')
    if (response.status >= 500 || response.status === 401 || response.status === 403 ||
        (response.status >= 300 && response.status < 400)) return fail(503,'PRIVATE_BACKEND_UNAVAILABLE')
    const type = (response.headers.get('content-type') || '').split(';')[0]
    if (response.status !== 204 && !['application/json','image/tiff','image/png',
      'application/octet-stream','image/jpeg'].includes(type)) return fail(502,'UNEXPECTED_BACKEND_RESPONSE')
    const result = new Headers({'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff'})
    for (const key of ['content-type','content-disposition']) {
      if (response.headers.has(key)) result.set(key, response.headers.get(key))
    }
    return new Response(response.body, {status:response.status,headers:result})
  } catch (error) {
    return error.name === 'TimeoutError' ? fail(504,'TIMEOUT_CHECK_HISTORY') : fail(503,'PRIVATE_BACKEND_UNAVAILABLE')
  }
}

export default {fetch: request => relay(request, process.env)}
