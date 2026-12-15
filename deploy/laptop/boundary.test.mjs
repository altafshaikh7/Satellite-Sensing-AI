import { test } from 'node:test'
import assert from 'node:assert/strict'
import { randomBytes } from 'node:crypto'
import { request } from 'node:http'
import { once } from 'node:events'
import { gateway } from './gateway.mjs'
import { laptopConfig, sign } from '../../apps/web/lib/laptop.mjs'

const random = () => randomBytes(32).toString('hex')
const env = {SATQUERY_LAPTOP:'https://example.ngrok-free.dev', SATQUERY_SITE:'https://example.vercel.app',
  SATQUERY_CLIENT_HASHES:random(), SATQUERY_BRIDGE:random()}

async function start(t, api) {
  const server = gateway(env,random(),api)
  server.listen(0,'127.0.0.1')
  await once(server,'listening')
  t.after(()=>{server.close();server.closeAllConnections()})
  assert.equal(server.address().address,'127.0.0.1')
  const url = new URL('/api/status',env.SATQUERY_LAPTOP)
  return {server,call:()=>new Promise((resolve,reject)=>{
    const headers = new Headers({host:url.host,'x-forwarded-proto':'https'})
    sign(laptopConfig(env),'GET',url.href,headers,Buffer.alloc(0))
    const req = request({host:'127.0.0.1',port:server.address().port,path:url.pathname,
      headers:Object.fromEntries(headers)}, res=>{
      const blocks=[]
      res.on('data',b=>blocks.push(b))
      res.on('end',()=>resolve([res.statusCode,Buffer.concat(blocks)]))
    })
    req.on('error',reject)
    req.end()
  })}
}

test('signed traffic is bounded, expires after two hours and shuts down',async t=>{
  t.mock.timers.enable({apis:['Date'],now:Date.now()})
  let calls=0
  const {call,server}=await start(t,async()=>{calls++;return Response.json({})})
  for(let i=0;i<240;i++) assert.equal((await call())[0],200)
  assert.equal((await call())[0],429)
  t.mock.timers.tick(61000)
  assert.equal((await call())[0],200)
  t.mock.timers.tick(7200000)
  assert.equal((await call())[0],403)
  assert.equal(calls,241)
  server.close()
  assert.equal(server.listening,false)
})

test('loopback outage is sanitized and large downloads stream intact',async t=>{
  const data=randomBytes(5*1024*1024)
  let offline=true
  const {call}=await start(t,async()=>{
    if(offline)throw Error('confidential diagnostic')
    return new Response(data,{headers:{'content-type':'image/tiff'}})
  })
  const [status,body]=await call()
  assert.equal(status,502)
  assert.equal(body.includes('confidential'),false)
  offline=false
  assert.deepEqual((await call())[1],data)
})
