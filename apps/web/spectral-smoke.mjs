import {createHash} from 'node:crypto';
import {chromium,expect} from '@playwright/test';
import {spawn} from 'node:child_process';
import {readFileSync,existsSync} from 'node:fs';
import {resolve} from 'node:path';
import net from 'node:net';
const repo=resolve('../..'),root=resolve(repo,'.cache','browser-'+Date.now());
const listener=net.createServer();await new Promise(r=>listener.listen(0,'127.0.0.1',r));const port=listener.address().port;await new Promise(r=>listener.close(r));
const server=spawn(resolve(repo,'.venv/Scripts/python.exe'),[resolve(repo,'tests/browser_server.py'),root,String(port)],{cwd:repo,windowsHide:true,stdio:['ignore','pipe','pipe']});
let logs='';server.stderr.on('data',data=>{logs+=data.toString()});
let browser;
try{
 const base=`http://127.0.0.1:${port}`;
 for(let i=0;i<80;i++){try{if((await fetch(base)).ok)break}catch{}if(server.exitCode!==null)throw new Error(logs);await new Promise(r=>setTimeout(r,250));}

 browser=await chromium.launch({channel:'msedge',headless:true});
 const page=await browser.newPage({viewport:{width:1440,height:1000}});const errors=[];page.on('pageerror',e=>errors.push(e.message));
 const launch=readFileSync(resolve(root,'launch.txt'),'utf8');
 await page.goto(base+'/#launch='+launch);
 await expect(page.getByText('Authenticated local workspace',{exact:false})).toBeVisible({timeout:60000});
 if(new URL(page.url()).hash)throw new Error('Launch fragment was not removed');
 if(await page.locator('input[type=password]').count())throw new Error('Homepage contains login form');
 await expect(page.getByRole('link',{name:/^Select /})).toHaveCount(5);
 await expect(page.getByText('No analyses yet. Upload a satellite image to get started.')).toBeVisible();
 const cookie=(await page.context().cookies()).find(c=>c.name==='satquery_local_session');
 if(!cookie?.httpOnly||cookie.sameSite!=='Strict')throw new Error('Local cookie policy incorrect');
 await page.screenshot({path:resolve(root,'reference-home-desktop.png'),fullPage:true});
 await page.reload();await expect(page.getByText('Authenticated local workspace',{exact:false})).toBeVisible({timeout:60000});
 await page.goto(base+'/workspace/');await expect(page.getByRole('heading',{name:'Ask the image. Inspect the evidence.'})).toBeVisible();
 await expect(page.getByLabel('Upload TIFF')).toBeEnabled();
 const folder=resolve(process.argv[2]);
 page.setDefaultTimeout(120000);
 const files=['S2B_43QCA_20210213_0_L2A','S2B_43QCA_20210223_0_L2A'];
 async function add(index){
  const file=files[index]+'.tif';
  const upload=page.waitForResponse(r=>r.url().endsWith('/api/images')&&r.request().method()==='POST');
  await page.getByLabel('Upload TIFF').setInputFiles(resolve(folder,file));
  const res=await upload;
  if(res.status()!==201)throw Error('Upload '+res.status()+' '+await res.text());
  const asset=page.locator('button.asset').filter({hasText:file});
  await expect(asset).toHaveCount(1,{timeout:60000});
  await asset.click();
 }
 async function measure(question,op){
  await page.locator('#question').fill(question);
  await page.getByText('Review workflow',{exact:true}).click();
  const finished=page.waitForResponse(r=>r.url().endsWith('/run')&&r.request().method()==='POST');
  await page.getByText('Run approved plan',{exact:true}).click();
  expect((await finished).status()).toBe(200);
  const preview=page.getByAltText(op.replaceAll('_',' ').toUpperCase()+' spatial preview');
  await expect(preview).toBeVisible({timeout:120000});
  await expect.poll(()=>preview.evaluate(el=>el.naturalWidth)).toBe(128);
  const slider=page.getByRole('slider',{name:/Index opacity/});
  await slider.fill('65');
  await expect(preview).toHaveCSS('opacity','0.65');
  const reference=JSON.parse(readFileSync(resolve(folder,'measurements',op+'.json'),'utf8'));
  async function download(label){
   const event=page.waitForEvent('download');
   await page.getByRole('button',{name:label}).click();
   return readFileSync(await (await event).path());
  }
  const report=JSON.parse(await download('Export JSON'));
  const result=report.steps[0].result;
  expect(result.success).toBe(true);
  expect(result.validation.operation).toBe(op);
  for(const field of ['mean','valid_pixels','excluded_pixels','above_pixels','above_percent','dates','histogram_counts'])
   expect(result.validation[field]).toEqual(reference[field]);
  const raster=await download(/Download raster/);
  expect(createHash('sha256').update(raster).digest('hex')).toBe(result.outputs[0].sha256);
  expect(result.outputs[0].sha256).toBe(reference.sha256);
  await page.screenshot({path:resolve(root,op+'.png'),fullPage:true});
  console.log('Verified',op,reference.valid_pixels,reference.mean,root);
 }
 await add(0);
 await measure('Percentage of valid pixels with NDVI above 0.4?', 'ndvi');
 await add(1);
 await measure('Compare vegetation conditions between two compatible dates.', 'delta_ndvi');
 expect(errors).toEqual([]);
}finally{if(browser)await browser.close();server.kill();await new Promise(r=>server.exitCode!==null?r():server.once('exit',r));}
