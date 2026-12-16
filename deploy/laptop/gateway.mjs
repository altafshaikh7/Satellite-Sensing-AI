// Temporary single-owner bridge. Only the existing FastAPI process touches the store.
import { createServer } from 'node:http'
import { createHash, timingSafeEqual } from 'node:crypto'
import { Readable } from 'node:stream'
import { pipeline } from 'node:stream/promises'
import { chunk, laptopCredentials, laptopConfig, rasterHeaders, signature, tunnelProof } from '../../apps/web/lib/laptop.mjs'

const read = /^\/api\/(?:status|overview|capabilities|images(?:\/(?:deletions|[a-f0-9]{32}(?:\/(?:download|preview))?))?|analyses(?:\/[a-f0-9]{32}(?:\/(?:run|report|artifacts\/[0-9]+\/[0-9]+))?)?)$/
const write = /^\/api\/(?:images|plans|operations\/plan|pairs\/validate|evaluations\/score|plans\/[a-f0-9]{32}\/submit|analyses\/[a-f0-9]{32}\/(?:run|cancel|retry))$/
const local = 'http://127.0.0.1:8000'
const expected = ['satquery_optical_v4','satquery_cdvqa_v1','satquery-cd-v1','satquery-sar-v1','satquery-fusion-v1']

function allowed(method, path) {
  if (method === 'GET') return read.test(path) ||
    /^\/api\/analyses\?(?:limit|offset)=\d{1,9}(?:&(?:limit|offset)=\d{1,9})?$/.test(path)
  if (method === 'POST') return write.test(path)
  return method === 'DELETE' && /^\/api\/images\/[a-f0-9]{32}$/.test(path)
}

function reply(res, status, code) {
  res.writeHead(status, {'Content-Type':'application/json','Cache-Control':'no-store'})
  res.end(JSON.stringify(status >= 400 ? {error:{code}} : {status:code}))
}

export async function preflight(token) {
  const get = (path, headers={}) => fetch(local+'/api/'+path, {
    headers, redirect:'error', signal:AbortSignal.timeout(30000)
  })
  if ((await get('status')).status !== 401) throw Error('Missing authentication boundary')
  const headers = {Authorization:'Bearer '+token}
  const status = await get('status', headers)
  if (!status.ok || (await status.json()).service !== 'SatQuery AI') throw Error('Local authentication failed')
  const caps = await (await get('capabilities',headers)).json()
  if (!expected.every(id=>caps.some(m=>m.model_id===id && m.available===true)))
    throw Error('Five approved specialists required')
  return expected
}

export function gateway(env, localToken, backend=fetch) {
  return httpGateway(handler(laptopConfig(env),localToken,backend))
}

// Reserve the loopback port before the operator can learn the random hostname.
// No API request is forwarded until one exact origin is pinned for this process.
export function pendingQuickTunnel(env, localToken, backend=fetch) {
  if (env.SATQUERY_TUNNEL !== 'cloudflare' || env.SATQUERY_LAPTOP !== undefined)
    throw Error('Require a fresh Quick Tunnel session')
  const credentials = laptopCredentials(env)
  validateOperator(credentials,localToken)
  let active
  const server = httpGateway((req,res)=>active ? active(req,res) : reply(res,403,'DENIED'))
  return {server, pin(origin) {
    if (active || !server.listening) throw Error('Cannot change a session origin')
    const config = laptopConfig({SATQUERY_TUNNEL:'cloudflare', SATQUERY_LAPTOP:origin,
      SATQUERY_SITE:credentials.site, SATQUERY_BRIDGE:credentials.key, SATQUERY_CLIENT_HASHES:credentials.owner})
    active = handler(config,localToken,backend)
  }}
}

function validateOperator(config,localToken) {
  if (!config || !/^[a-zA-Z0-9_-]{32,128}$/.test(localToken) ||
      createHash('sha256').update(localToken).digest('hex') === config.owner ||
      localToken === config.key) throw Error('Separate operator and relay credentials required')
}

function handler(config,localToken,backend) {
  validateOperator(config,localToken)
  const microsoft = config.provider === 'devtunnel'
  const seen = new Map()
  const starts = []
  let partial, expiry, running, failed, uploading = false
  const deadline = Date.now()+2*60*60*1000

  function assemble(key, data) {
    const [id, start, total] = key.part.split(':')
    const size = Number(total), offset = Number(start)
    if (!/^[0-9a-f]{32}:\d{1,8}:\d{1,8}$/.test(key.part) || size > 32*1024**2 ||
        offset >= size || data.length !== Math.min(chunk,size-offset)) return null
    const identity = JSON.stringify([id, size, key.name, key.ext])
    if (offset === 0) {
      partial = {identity, data:Buffer.alloc(size), offset:0}
      clearTimeout(expiry)
      expiry = setTimeout(()=>{partial=undefined},180000).unref()
    }
    if (partial?.identity !== identity || partial.offset !== offset) return null
    data.copy(partial.data, offset)
    partial.offset += data.length
    if (partial.offset < size) return false
    clearTimeout(expiry)
    const complete = partial.data
    partial = undefined
    return complete
  }

  async function handle(req,res) {
    const {method,url:path,headers:h} = req
    const now = Date.now()
    const probe = (microsoft || config.provider === 'cloudflare') && method === 'GET' && path === '/api/bridge-proof'
    if (now >= deadline || req.socket.remoteAddress !== '127.0.0.1' ||
        h.host !== config.tunnel.slice(8) || h.origin !== config.site ||
        h['x-forwarded-proto'] !== 'https' || h['x-sq-owner'] !== config.owner ||
        (microsoft && h['x-forwarded-host'] !== h.host) ||
        h['x-tunnel-authorization'] !== undefined || h.authorization || h.cookie || h['content-encoding'] ||
        Object.values(req.headersDistinct).some(v=>v.length!==1) || !(probe || allowed(method,path)))
      return reply(res,403,'DENIED')
    const nonce = h['x-sq-nonce'], mac = h['x-sq-mac']
    if (!/^\d{13}$/.test(h['x-sq-time']) || Math.abs(now-Number(h['x-sq-time'])) > 30000 ||
        !/^[0-9a-f]{32}$/.test(nonce) || !/^[0-9a-f]{64}$/.test(mac))
      return reply(res,403,'DENIED')
    const upload = path === '/api/images' && method === 'POST'
    const limit = upload ? chunk : method === 'POST' ? 16384 : 0
    const length = h['content-length'] ?? (method === 'POST' ? '' : '0')
    if (h['transfer-encoding'] || !/^\d{1,9}$/.test(length) || Number(length)>limit)
      return reply(res,413,'INVALID_LENGTH')
    const blocks = []
    let count = 0
    for await (const block of req) {
      if ((count+=block.length)>limit) return reply(res,413,'INVALID_LENGTH')
      blocks.push(block)
    }
    let data = Buffer.concat(blocks)
    const proof = signature(config,method,config.tunnel+path,new Headers(h),data)
    if (count!==Number(length) || !timingSafeEqual(Buffer.from(proof),Buffer.from(mac)) ||
        Math.abs(Date.now()-Number(h['x-sq-time']))>30000 || seen.has(nonce))
      return reply(res,403,'DENIED')
    for (const [id,time] of seen) if (time < Date.now()-60000) seen.delete(id)
    if (seen.size>=240) return reply(res,429,'RATE_LIMIT')
    seen.set(nonce,Date.now())
    if (probe) {
      res.writeHead(204, {'Cache-Control':'no-store', 'X-SQ-Proof':tunnelProof(config,mac)})
      return res.end()
    }
    // Fresh loopback request. Never pass external host, cookies, proxy headers or bearer.
    const headers = new Headers({authorization:'Bearer '+localToken,origin:local,'x-satquery-request':'1'})
    for (const name of rasterHeaders) if (name!=='x-sq-part' && h[name]) headers.set(name,h[name])
    if (upload) {
      if (uploading || running) return reply(res,429,'WORKER_BUSY')
      if (h['content-type']!=='application/octet-stream' || !['.tif','.tiff'].includes(h['x-raster-extension']))
        return reply(res,415,'TIFF_REQUIRED')
      if (h['x-sq-part'] !== undefined) {
        data = assemble({part:h['x-sq-part'],name:h['x-raster-name'],ext:h['x-raster-extension']},data)
        if (data === null) return reply(res,409,'INVALID_PART')
        if (data === false) return reply(res,202,'partial')
      }
    }
    const call = (route,timeout) => backend(local+route,{method,headers,redirect:'error',
      body:method==='POST'?data:undefined,signal:AbortSignal.timeout(timeout)})
    let route = path
    if (path.endsWith('/run')) {
      if (method === 'POST') {
        if (running || uploading) return reply(res,429,'WORKER_BUSY')
        while (starts.length && starts[0] < now-60000) starts.shift()
        if (starts.length>=6) return reply(res,429,'RATE_LIMIT')
        starts.push(now)
        running=path
        failed=undefined
        // The synchronous local run remains authoritative. Never resubmit on poll.
        void Promise.resolve().then(()=>call(path,900000)).then(async response=>{
          if (!response.ok) failed=path
          await response.body?.cancel()
        }).catch(()=>{failed=path}).finally(()=>{running=undefined})
        return reply(res,202,'running')
      }
      if (running===path) return reply(res,202,'running')
      if (failed===path) return reply(res,503,'CHECK_HISTORY')
      route=path.slice(0,-4)
    }
    if (upload) uploading=true
    try {
      const result = await call(route,95000)
      const type = result.headers.get('content-type')?.split(';')[0]
      if (![200,201,204,400,404,408,409,413,415,422,429].includes(result.status) ||
          !['application/json','image/tiff','image/png','application/octet-stream'].includes(type)) {
        await result.body?.cancel()
        return reply(res,502,'LOCAL_UNAVAILABLE')
      }
      res.setHeader('Cache-Control','private, no-store')
      res.setHeader('Content-Type',type)
      if (result.headers.has('content-disposition'))
        res.setHeader('Content-Disposition',result.headers.get('content-disposition'))
      res.writeHead(result.status)
      if (result.body) await pipeline(Readable.fromWeb(result.body),res)
      else res.end()
    } finally { if (upload) uploading=false }
  }

  return handle
}

function httpGateway(handle) {
  const server=createServer({requestTimeout:30000,headersTimeout:10000,maxHeaderSize:16384},(req,res)=>{
    Promise.resolve(handle(req,res)).catch(()=>res.headersSent ? res.destroy() : reply(res,502,'LOCAL_UNAVAILABLE'))
  })
  server.maxConnections=12
  server.setTimeout(100000,socket=>socket.destroy())
  return server
}
