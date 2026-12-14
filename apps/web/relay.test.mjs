import test from 'node:test'
import assert from 'node:assert/strict'
import { randomBytes, createHash } from 'node:crypto'
import { relay } from './api/relay.mjs'

const secret = () => randomBytes(32).toString('hex')
const user = secret()
const site = 'https://frontend.example'
const env = {SATQUERY_SITE:site,SATQUERY_SPACE:'https://example.hf.space',SATQUERY_BRIDGE:secret(),
  SATQUERY_HF_TOKEN:secret(),SATQUERY_CLIENT_HASHES:createHash('sha256').update(user).digest('hex')}
const headers = {Authorization:'Bearer '+user,'X-SatQuery-Request':'1',Origin:site}
const req = (path, init={}) => new Request(site+'/api/'+path,{headers,...init})
test('reject unauthorized, cross-origin, ambiguous path, oversize, missing settings', async()=>{
  const denied = ()=>{throw Error('unexpected request')}
  for(const [request,expected] of [
    [req('images',{headers:{...headers,Authorization:'Bearer '+secret()}}),401],
    [req('images',{headers:{...headers,Origin:'https://other.example'}}),403],
    [req('relay?route=images%2F..%2Fsecret'),404],
    [req('session/bootstrap'),404],
    [req('images',{method:'POST',body:new Uint8Array(3145729)}),413]
  ]) assert.equal((await relay(request,env,denied)).status,expected)
  assert.equal((await relay(req('images'),{},denied)).status,503)
})
test('only server credentials and bounded upload metadata reach the private host',async()=>{
  const bytes=randomBytes(3000)
  const res=await relay(req('relay?route=images',{method:'POST',headers:{...headers,
    'X-Raster-Extension':'.tif','X-SQ-Part':'chunk','X-SQ-Owner':'spoof',Cookie:'untrusted=1'},body:bytes}),
    env,async(url,init)=>{
      assert.equal(url.href,env.SATQUERY_SPACE+'/api/images')
      assert.equal(init.headers.get('authorization'),null)
      assert.equal(init.headers.get('x-hf-authorization'),'Bearer '+env.SATQUERY_HF_TOKEN)
      assert.equal(init.headers.get('x-sq-owner'),env.SATQUERY_CLIENT_HASHES)
      assert.equal(init.headers.get('x-sq-part'),'chunk')
      assert.equal(init.headers.get('cookie'),null)
      assert.equal(init.redirect,'manual')
      assert.deepEqual(Buffer.from(init.body),bytes)
      return Response.json({ok:true},{status:202,headers:{'Set-Cookie':'foo=1'}})
    })
  assert.equal(res.status,202)
  assert.equal(res.headers.get('set-cookie'),null)
})
test('stream files intact and sanitize upstream failures',async()=>{
  const data=randomBytes(5*1024*1024)
  const r=await relay(req('images/abc/download'),env,()=>new Response(data,{headers:{'content-type':'image/tiff'}}))
  assert.deepEqual(Buffer.from(await r.arrayBuffer()),data)
  for(const status of [429,302,503,403]){
    const error=await relay(req('status'),env,()=>new Response('private',{status}))
    assert.equal(error.status,status===429?429:503)
    assert.ok(!(await error.text()).includes('private'))
  }
  const timeout=await relay(req('analyses/abc/run'),env,()=>{throw new DOMException('timeout','TimeoutError')})
  assert.equal(timeout.status,504)
})
