// Plain HTTP is confined to loopback. Emulate only the tunnel's TLS termination.
import { request } from 'node:http'
import { once } from 'node:events'
import { createHash, randomBytes } from 'node:crypto'
import test from 'node:test'
import assert from 'node:assert/strict'
import { relay } from '../../apps/web/api/relay.mjs'
import { chunk, sign, laptopConfig } from '../../apps/web/lib/laptop.mjs'
import { gateway } from './gateway.mjs'

const key = ()=>randomBytes(32).toString('hex')
const token=key(), localToken=process.env.SQ_FIXTURE_TOKEN || key()
const site='https://example.vercel.app', domain='test.ngrok-free.app'
const env={SATQUERY_LAPTOP:'https://'+domain,SATQUERY_SITE:site,SATQUERY_BRIDGE:key(),
  SATQUERY_CLIENT_HASHES:createHash('sha256').update(token).digest('hex')}
const headers={origin:site,authorization:'Bearer '+token,'x-satquery-request':'1'}
const input=(route,method='GET',body,extra={})=>new Request(site+'/api/'+route,{
  method,headers:{...headers,...extra},body})

async function attach(t, backend) {
  const server=gateway(env,localToken,backend)
  server.listen(0,'127.0.0.1')
  await once(server,'listening')
  t.after(()=>{server.close();server.closeAllConnections()})
  return (url,init,changes={})=>new Promise((resolve,reject)=>{
    const h={...Object.fromEntries(init.headers),host:domain,'x-forwarded-proto':'https',...changes}
    assert.equal(h.authorization,undefined)
    assert.equal(h.cookie,undefined)
    assert.equal(h['x-sq-bridge'],undefined)
    assert.equal(h['x-hf-authorization'],undefined)
    const req=request({hostname:'127.0.0.1',port:server.address().port,method:init.method,
      headers:h,path:url.pathname+url.search},res=>{
      const parts=[]
      res.on('data',part=>parts.push(part))
      res.on('end',()=>resolve(new Response(Buffer.concat(parts),{status:res.statusCode,headers:res.headers})))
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
    ['relay?route=images&route=status',{},400]])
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

if (process.env.SQ_FIXTURE_PORT) test('real isolated FastAPI TIFF upload, job, preview and report',async t=>{
  const {readFileSync}=await import('node:fs')
  const api='http://127.0.0.1:'+Number(process.env.SQ_FIXTURE_PORT)
  const send=await attach(t,async(url,opts)=>{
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
  })
  const call=(...args)=>relay(input(...args),env,send)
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
  assert.equal((await call('images/'+id+'/preview')).headers.get('content-type'),'image/png')
  const plan=await json('plans',{image_ids:[id],question:'Inspect metadata'})
  assert.equal(plan.status,'ready')
  const analysis=(await json('plans/'+plan.plan_id+'/submit')).analysis_id
  const path='analyses/'+analysis
  assert.equal((await call(path+'/run','POST')).status,202)
  for (let i=0;i<300;i++) {
    const r=await call(path+'/run')
    if(r.status!==202){
      assert.equal(r.status,200)
      assert.equal((await r.json()).steps[0].job.lifecycle,'completed')
      break
    }
    await new Promise(resolve=>setTimeout(resolve,100))
  }
  const report=await call(path+'/report')
  assert.equal(report.status,200)
  assert.match(report.headers.get('content-disposition'),/attachment/)
  const record=await report.json()
  assert.equal(record.analysis_id,analysis)
  assert.equal(record.steps[0].job.lifecycle,'completed')
})
