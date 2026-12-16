// Plain HTTP is confined to loopback. Emulate only the tunnel's TLS termination.
import { request } from 'node:http'
import { once } from 'node:events'
import { createHash, randomBytes } from 'node:crypto'
import test from 'node:test'
import assert from 'node:assert/strict'
import { relay } from '../../apps/web/api/relay.mjs'
import { chunk, sign, laptopConfig } from '../../apps/web/lib/laptop.mjs'
import { gateway, pendingQuickTunnel } from './gateway.mjs'

const key = ()=>randomBytes(32).toString('hex')
const token=key(), localToken=process.env.SQ_FIXTURE_TOKEN || key()
const site='https://example.vercel.app', domain='test.ngrok-free.app'
const env={SATQUERY_LAPTOP:'https://'+domain,SATQUERY_SITE:site,SATQUERY_BRIDGE:key(),
  SATQUERY_CLIENT_HASHES:createHash('sha256').update(token).digest('hex')}
const headers={origin:site,authorization:'Bearer '+token,'x-satquery-request':'1'}
const input=(route,method='GET',body,extra={})=>new Request(site+'/api/'+route,{
  method,headers:{...headers,...extra},...(body === undefined ? {} : {body})})

async function attach(t, backend, server=gateway(env,localToken,backend)) {
  server.listen(0,'127.0.0.1')
  await once(server,'listening')
  t.after(()=>{server.close();server.closeAllConnections()})
  return (url,init,changes={})=>new Promise((resolve,reject)=>{
    const h={...Object.fromEntries(init.headers),host:url.host,'x-forwarded-proto':'https'}
    assert.equal(h.authorization,undefined)
    assert.equal(h.cookie,undefined)
    assert.equal(h['x-sq-bridge'],undefined)
    assert.equal(h['x-hf-authorization'],undefined)
    // Simulate transport tampering only after checking the relay's own headers.
    Object.assign(h,changes)
    const req=request({hostname:'127.0.0.1',port:server.address().port,method:init.method,
      headers:h,path:url.pathname+url.search},res=>{
      const parts=[]
      res.on('data',part=>parts.push(part))
      res.on('end',()=>resolve(new Response(res.statusCode===204?null:Buffer.concat(parts),{status:res.statusCode,headers:res.headers})))
    })
    req.on('error',reject)
    req.end(init.body ? Buffer.from(init.body) : undefined)
  })
}

test('fail closed on invalid tunnel, credentials, preview, route and browser origin',async()=>{
  for (const x of [{SATQUERY_LAPTOP:'http://'+domain},{SATQUERY_LAPTOP:'https://'+domain+'.example'},
    {SATQUERY_HF_TOKEN:key()},{VERCEL_ENV:'preview'},{SATQUERY_CLIENT_HASHES:key()+','+key()}])
    assert.equal((await relay(input('status'),{...env,...x},assert.fail)).status,503)
  for (const [route,h,status] of [['status',{authorization:'Bearer '+key()},401],
    ['images',{origin:'https://other.vercel.app'},403],['session/bootstrap',{},404],
    ['status?route=images',{},400],['status?route=status',{authorization:'Bearer '+key()},401],['relay?route=images&route=status',{},400]])
    assert.equal((await relay(input(route,'GET',undefined,h),env,assert.fail)).status,status)
  assert.throws(()=>gateway(env,token))
})

test('verify signature, host, HTTPS, origin, body, freshness, owner and single use',async t=>{
  let calls=0
  const send=await attach(t,async(url,o)=>{
    calls++
    assert.equal(url,'http://127.0.0.1:8000/api/plans')
    assert.equal(o.headers.get('authorization'),'Bearer '+localToken)
    assert.equal(o.headers.get('origin'),'http://127.0.0.1:8000')
    assert.equal(o.headers.get('cookie'),null)
    return Response.json({ok:true})
  })
  const url=new URL(env.SATQUERY_LAPTOP+'/api/plans')
  const init={headers:new Headers(),method:'POST',body:Buffer.from('{}')}
  sign(laptopConfig(env),'POST',url.href,init.headers,init.body)
  for(const h of [{host:'example.com'},{'x-forwarded-proto':'http'},{origin:'https://other.vercel.app'},
    {'x-sq-owner':key()},{'x-sq-mac':key()},{'x-sq-time':'1000000000000'},{'x-raster-name':'bad'}])
    assert.equal((await send(url,init,h)).status,403)
  assert.equal((await send(url,{...init,body:Buffer.from('[]')})).status,403)
  assert.equal((await send(new URL('/api/images',url),init)).status,403)
  assert.equal((await send(url,init)).status,200)
  assert.equal((await send(url,init)).status,403)
  assert.equal(calls,1)
})

test('refuse unordered transfers, excessive sizes and unapproved media',async t=>{
  const send=await attach(t,assert.fail)
  const file={'content-type':'application/octet-stream','x-raster-extension':'.tif'}
  for(const [extra,status] of [[{'x-sq-part':key().slice(0,32)+':1:2'},409],
    [{'x-sq-part':key().slice(0,32)+':0:33554433'},409],[{'x-raster-extension':'.png'},415]])
    assert.equal((await relay(input('images','POST',Buffer.alloc(1),{...file,...extra}),env,send)).status,status)
  assert.equal((await relay(input('images','POST',Buffer.alloc(chunk+1),file),env,send)).status,413)
})

test('a running analysis cannot be started again and polls never repeat the POST',async t=>{
  let finish, calls=0
  const send=await attach(t,async(url,o)=>{
    if(o.method==='POST'){
      calls++
      await new Promise(resolve=>{finish=resolve})
    }
    return Response.json({analysis_id:'a'.repeat(32)})
  })
  const run='analyses/'+'a'.repeat(32)+'/run'
  const call=method=>relay(input(run,method),env,send)
  assert.equal((await call('POST')).status,202)
  assert.equal((await call('POST')).status,429)
  assert.equal((await call('GET')).status,202)
  finish()
  assert.equal((await call('GET')).status,200)
  assert.equal(calls,1)
})

// Only Microsoft validates a signed token. These random bytes exercise local
// configuration checks and the emulated edge, never an external provider.
function devFixture(overrides={}) {
  const now = Math.floor(Date.now()/1000)
  const payload = {tunnelId:'example-id',clusterId:'inc1',scp:'connect',
    iss:'https://tunnels.api.visualstudio.com/',nbf:now-5,exp:now+600,...overrides}
  const jwt = [key(),Buffer.from(JSON.stringify(payload)).toString('base64url'),key()].join('.')
  return {...env,SATQUERY_TUNNEL:'devtunnel',SATQUERY_DEVTUNNEL_TOKEN:jwt,
    SATQUERY_LAPTOP:'https://example-id-8787.inc1.devtunnels.ms'}
}
const dev = devFixture()
function microsoftEdge(send) {
  return (url,init,changes)=>{
    assert.equal(url.origin,dev.SATQUERY_LAPTOP)
    assert.equal(init.redirect,'manual')
    const h=new Headers(init.headers)
    assert.equal(h.get('x-tunnel-authorization'),'tunnel '+dev.SATQUERY_DEVTUNNEL_TOKEN)
    h.delete('x-tunnel-authorization')
    h.set('x-forwarded-host',url.host)
    return send(url,{...init,headers:h},changes)
  }
}

test('Dev Tunnels requires a scoped current credential matching the exact private origin',async()=>{
  for(const entry of [devFixture({exp:0}),devFixture({nbf:9999999999}),devFixture({scp:'host'}),
    devFixture({scp:'connect manage'}),devFixture({clusterId:'usw2'}),devFixture({tunnelId:'other'}),
    devFixture({iss:'unknown'}),{...dev,SATQUERY_DEVTUNNEL_TOKEN:undefined},
    {...dev,SATQUERY_DEVTUNNEL_TOKEN:'invalid'}, {...env,SATQUERY_DEVTUNNEL_TOKEN:key()}])
    assert.equal((await relay(input('status'),entry,assert.fail)).status,503)
  for (const host of ['example-id-8000.inc1','example-id-8787','example-id-8787.inc1.test',
    'example-id-8787-inspect.inc1','name@example-id-8787.inc1','example-id-8787.inc1.devtunnels.ms.bad'])
    assert.equal(laptopConfig({...dev,SATQUERY_LAPTOP:'https://'+host+'.devtunnels.ms'}),null)
  for(const suffix of ['/',':443','?x','#x','.evil'])
    assert.equal(laptopConfig({...dev,SATQUERY_LAPTOP:dev.SATQUERY_LAPTOP+suffix}),null)
  for(const status of [200,302,401,403,429]){
    let count=0
    const res=await relay(input('images','POST','private'),dev,async(url,init)=>{
      count++
      assert.equal(url.pathname,'/api/bridge-proof')
      assert.equal(init.body,undefined)
      return new Response('provider body',{status})
    })
    assert.equal(count,1)
    assert.equal(res.status,status===429?429:503)
    assert.doesNotMatch(await res.text(),/provider body/)
  }
})

test('Dev Tunnels proof and payload retain host, HTTPS, origin and nonce protection',async t=>{
  let calls=0
  const send=await attach(t,null,gateway(dev,localToken,async(_,opts)=>{
    calls++
    assert.equal(opts.headers.get('x-tunnel-authorization'),null)
    return Response.json({ok:true})
  }))
  const edge=microsoftEdge(send)
  const res=await relay(input('status','GET',undefined,{'x-tunnel-authorization':'untrusted'}),dev,
    async(url,init)=>{
      for(const h of [{host:'localhost'},{'x-forwarded-host':'other'},{origin:'http://localhost'},
        {'x-forwarded-proto':'http'},{'x-tunnel-authorization':'unexpected'}])
        assert.equal((await edge(url,init,h)).status,403)
      const ok=await edge(url,init)
      assert.equal((await edge(url,init)).status,403)
      return ok
    })
  assert.equal(res.status,200)
  assert.equal(calls,1)
})

const quick = {...env,SATQUERY_TUNNEL:'cloudflare',SATQUERY_LAPTOP:'https://fixed-test.trycloudflare.com'}

test('Quick Tunnel pin is explicit, session-specific and immutable',async t=>{
  for(const origin of [undefined,'http://a-b.trycloudflare.com',quick.SATQUERY_LAPTOP+'/',
    'https://foo.bar.trycloudflare.com','https://example.ngrok-free.app',
    quick.SATQUERY_LAPTOP+':443',quick.SATQUERY_LAPTOP+'@example.com',quick.SATQUERY_LAPTOP+'.evil.org'])
    assert.equal((await relay(input('status'),{...quick,SATQUERY_LAPTOP:origin},assert.fail)).status,503)
  assert.equal(laptopConfig({...quick,SATQUERY_TUNNEL:undefined}),null)
  assert.equal(laptopConfig({...quick,SATQUERY_BRIDGE:token}),null)
  const {SATQUERY_LAPTOP,...pendingEnv}=quick
  const pending=pendingQuickTunnel(pendingEnv,localToken,async()=>Response.json({ok:true}))
  delete pendingEnv.SATQUERY_BRIDGE
  const send=await attach(t,null,pending.server)
  const url=new URL(SATQUERY_LAPTOP+'/api/status')
  const msg={method:'GET',headers:new Headers()}
  sign(laptopConfig(quick),'GET',url.href,msg.headers,new Uint8Array())
  assert.equal((await send(url,msg)).status,403)
  assert.throws(()=>pending.pin('https://wrong.example'))
  pending.pin(SATQUERY_LAPTOP)
  assert.throws(()=>pending.pin('https://changed.trycloudflare.com'))
  for(const changes of [{host:'other.trycloudflare.com'},{origin:'https://other.vercel.app'},
    {'x-forwarded-proto':'http'},{cookie:'session=invalid'}])
    assert.equal((await send(url,msg,changes)).status,403)
  assert.equal((await send(url,msg)).status,200)
  assert.equal((await send(url,msg)).status,403)
  const res=await relay(input('status'),quick,send)
  assert.equal(res.status,200)
  assert.deepEqual(await res.json(),{ok:true})
})

test('a stale, redirected or rate-limited tunnel receives no user data',async()=>{
  for(const status of [204,301,429,502]){
    const attempts=[]
    const response=await relay(input('images','POST',randomBytes(100),{
      'x-raster-name':'private.tif','content-type':'application/octet-stream'}),quick,async(url,init)=>{
      attempts.push([url.pathname,init.method,init.body,init.redirect,init.headers.get('x-raster-name'),
        init.headers.get('authorization'),init.headers.get('cookie')])
      return new Response(null,{status,headers:{'x-sq-proof':key()}})
    })
    assert.deepEqual(attempts,[['/api/bridge-proof','GET',undefined,'manual',null,null,null]])
    assert.equal(response.status,status===429?429:503)
  }
})

test('a previous proof cannot authorize a later query',async t=>{
  const send=await attach(t,null,gateway(quick,localToken,assert.fail))
  let saved
  const upstream=async(url,init)=>{
    if(saved) return saved
    saved=await send(url,init)
    return new Response(null,{status:503})
  }
  for(let i=0;i<2;i++)
    assert.equal((await relay(input('plans','POST','{}'),quick,upstream)).status,503)
  assert.equal(saved.status,204)
})

if (process.env.SQ_FIXTURE_PORT) test('real isolated FastAPI TIFF upload, job, preview and report',async t=>{
  const {readFileSync}=await import('node:fs')
  const api='http://127.0.0.1:'+Number(process.env.SQ_FIXTURE_PORT)
  const fixture={cloudflare:quick,ngrok:env,devtunnel:dev}[process.env.SQ_FIXTURE_TUNNEL]
  const send=await attach(t,null,gateway(fixture,localToken,async(url,opts)=>{
    // The test server has a fresh port. Preserve the same-origin contract on both hops.
    const target=new URL(url)
    assert.equal(target.origin,'http://127.0.0.1:8000')
    assert.equal(opts.headers.get('origin'),target.origin)
    const testUrl=api+target.pathname+target.search
    if(target.pathname==='/api/images' && opts.method==='POST'){
      const rejected=await fetch(testUrl,opts)
      assert.equal(rejected.status,403)
      assert.equal((await rejected.json()).error.code,'CROSS_ORIGIN_DENIED')
    }
    opts.headers.set('origin',api)
    return fetch(testUrl,opts)
  }))
  const upstream=fixture===dev?microsoftEdge(send):send
  const call=(...args)=>relay(input(...args),fixture,upstream)
  const json=async(route,body)=> {
    const r=await call(route,'POST',JSON.stringify(body),{'content-type':'application/json'})
    assert.ok(r.ok,route+' '+r.status)
    return r.json()
  }
  const data=Buffer.concat([readFileSync(process.env.SQ_FIXTURE_PATH),Buffer.alloc(chunk)])
  const ident=key().slice(0,32)
  const piece=offset=>call('images','POST',data.subarray(offset,offset+chunk),{
    'content-type':'application/octet-stream','x-raster-extension':'.tif','x-raster-name':'sample.tif',
    'x-sq-part':ident+':'+offset+':'+data.length})
  assert.equal((await piece(0)).status,202)
  const second=await piece(chunk)
  assert.equal(second.status,201)
  const asset=await second.json()
  assert.equal(asset.sha256,createHash('sha256').update(data).digest('hex'))
  const id=asset.image_id
  const download=await call('images/'+id+'/download')
  assert.equal(download.status,200)
  assert.deepEqual(Buffer.from(await download.arrayBuffer()),data)
  assert.equal((await call('images/'+id+'/preview')).headers.get('content-type'),'image/png')
  const plan=await json('plans',{image_ids:[id],question:'Inspect metadata'})
  assert.equal(plan.status,'ready')
  const analysis=(await json('plans/'+plan.plan_id+'/submit')).analysis_id
  const path='analyses/'+analysis
  assert.equal((await call(path+'/run','POST')).status,202)
  let completed=false
  for (let i=0;i<300;i++) {
    const r=await call(path+'/run')
    if(r.status!==202){
      assert.equal(r.status,200)
      assert.equal((await r.json()).steps[0].job.lifecycle,'completed')
      completed=true
      break
    }
    await new Promise(resolve=>setTimeout(resolve,100))
  }
  assert.ok(completed,'polling must reach a completed trace')
  const report=await call(path+'/report')
  assert.equal(report.status,200)
  assert.match(report.headers.get('content-disposition'),/attachment/)
  const record=await report.json()
  assert.equal(record.analysis_id,analysis)
  assert.equal(record.steps[0].job.lifecycle,'completed')
})
