// Real API/browser checks using an isolated store and disposable synthetic imagery.
// No model answers are mocked. This harness has no approved AI models.
import {chromium,expect} from '@playwright/test';
import {spawn} from 'node:child_process';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import net from 'node:net';
const repo=resolve('../..'),root=resolve(repo,'.cache','analysis-ux-'+Date.now());
const listener=net.createServer();await new Promise(r=>listener.listen(0,'127.0.0.1',r));const port=listener.address().port;await new Promise(r=>listener.close(r));
const server=spawn(resolve(repo,'.venv/Scripts/python.exe'),[resolve(repo,'tests/browser_server.py'),root,String(port)],{cwd:repo,windowsHide:true,stdio:['ignore','pipe','pipe']});
let logs='',browser,page;server.stderr.on('data',d=>logs+=d);const evidence={modules:[],checks:[],pageErrors:[]};
try{
 const base=`http://127.0.0.1:${port}`;
 for(let i=0;i<160;i++){try{if((await fetch(base)).ok)break}catch{}if(server.exitCode!==null)throw new Error(logs);await new Promise(r=>setTimeout(r,500));}
 browser=await chromium.launch({channel:'msedge',headless:true});page=await browser.newPage({viewport:{width:1440,height:1000}});page.on('pageerror',e=>evidence.pageErrors.push(e.message));
 await page.goto(base+'/#launch='+readFileSync(resolve(root,'launch.txt'),'utf8'));
 await expect(page.getByText('Authenticated local workspace',{exact:false})).toBeVisible({timeout:60000});
 const h={'X-SatQuery-Request':'1','Origin':base},fixture=readFileSync(resolve(root,'synthetic.tif'));
 async function upload(name){await expect(page.getByLabel('Upload TIFF',{exact:true})).toBeEnabled({timeout:60000});const response=page.waitForResponse(r=>r.url().endsWith('/api/images')&&r.request().method()==='POST');await page.getByLabel('Upload TIFF',{exact:true}).setInputFiles({name,mimeType:'image/tiff',buffer:fixture});const r=await response;expect(r.status()).toBe(201);const a=await r.json();await expect(page.locator('[data-image-id="'+a.image_id+'"]')).toBeVisible({timeout:30000});return a;}
 async function menu(a,action){const card=page.locator('[data-image-id="'+a.image_id+'"]');await card.locator('summary').click();await card.getByRole('button',{name:action,exact:true}).click();}
 await page.goto(base+'/images/');
 const kept=await upload('kept-software-fixture.tif'),disposable=await upload('delete-software-fixture.tif');
 await menu(disposable,'Delete Image');await expect(page.getByRole('dialog')).toContainText('Historical analysis results are never deleted');await page.getByRole('button',{name:'Cancel',exact:true}).click();expect((await page.request.get(base+'/api/images/'+disposable.image_id,{headers:h})).status()).toBe(200);evidence.checks.push('cancel preserves source');
 await menu(disposable,'Delete Image');const deletion=page.waitForResponse(r=>r.request().method()==='DELETE');await page.getByRole('dialog').getByRole('button',{name:'Delete Image',exact:true}).click();expect((await deletion).status()).toBe(200);await expect(page.locator('[data-image-id="'+disposable.image_id+'"]')).toHaveCount(0);expect((await page.request.delete(base+'/api/images/'+disposable.image_id,{headers:h})).status()).toBe(200);expect((await page.request.get(base+'/api/images/'+kept.image_id,{headers:h})).status()).toBe(200);evidence.checks.push('delete, refreshed list, idempotency, unrelated upload preserved');
 // Actual source disappearance (not merely React state): the private harness root is known.
 const {existsSync}=await import('node:fs');expect(existsSync(resolve(root,'users/browser_test/inputs',disposable.image_id))).toBe(false);
 await menu(kept,'View Image');await expect(page.getByAltText('kept-software-fixture.tif preview')).toBeVisible({timeout:60000});await page.getByRole('button',{name:'Close dialog'}).click();
 await menu(kept,'Delete Image');const protectedResponse=page.waitForResponse(r=>r.request().method()==='DELETE');await page.getByRole('dialog').getByRole('button',{name:'Delete Image',exact:true}).click();expect((await protectedResponse).status()).toBe(409);await expect(page.getByRole('dialog').getByRole('alert')).toContainText('referenced');await page.getByRole('button',{name:'Cancel',exact:true}).click();evidence.checks.push('preview reference blocks deletion');
 await menu(kept,'Use in Analysis');await page.getByRole('dialog').getByRole('link',{name:'Optical Analysis',exact:true}).click();await expect(page.getByAltText('Satellite image preview')).toBeVisible({timeout:60000});await expect(page.locator('.analysis-preview img')).toHaveCount(1);evidence.checks.push('library → optical selection persists');
 await page.getByRole('button',{name:'Remove selection',exact:true}).click();await expect(page.locator('.analysis-preview img')).toHaveCount(0);await page.getByRole('button',{name:'Choose Existing Image',exact:true}).click();await page.getByRole('dialog').getByRole('button',{name:/kept-software-fixture/}).click();await expect(page.getByAltText('Satellite image preview')).toBeVisible({timeout:60000});
 for(const [route,slots,action] of [['optical',['Satellite image'],'Analyze Image'],['change-detection',['BEFORE image','AFTER image'],'Analyze Changes'],['sar',['SAR image'],'Analyze SAR Image'],['fusion',['Optical image','SAR image'],'Analyze Fusion'],['change-vqa',['BEFORE image','AFTER image'],'Analyze Changes']]){
  await page.goto(base+'/analysis/'+route+'/');await expect(page.getByLabel('Select analysis model')).toHaveValue(route);await expect(page.locator('.image-slot')).toHaveCount(slots.length);
  for(const slot of slots)await expect(page.getByLabel('Upload '+slot,{exact:true})).toBeVisible();
  await expect(page.getByRole('button',{name:action,exact:true})).toBeDisabled();await expect(page.getByText('AI model unavailable',{exact:true})).toBeVisible();
  if(route==='change-detection')await expect(page.locator('.analysis-question textarea')).toHaveCount(0);
  else await page.getByLabel('Analysis request',{exact:true}).fill('Inspect this satellite input');
  await expect(page.getByRole('button',{name:action,exact:true})).toBeDisabled();
  await expect(page.getByRole('button',{name:'Review workflow',exact:true})).toHaveCount(0);await expect(page.locator('.analysis-advanced')).not.toHaveAttribute('open');
  // Preserve non-AI tools in every module, even when the specialist is unavailable.
  await page.locator('.image-slot').first().getByRole('button',{name:'Choose Existing Image',exact:true}).click();await page.getByRole('dialog').getByRole('button',{name:/kept-software-fixture/}).click();await expect(page.locator('.analysis-preview img')).toHaveCount(1,{timeout:60000});
  if(route==='sar')await expect(page.locator('.focused-analysis .error[role=alert]')).toContainText('modality');
  // Replace the selected first image with the module's appropriate synthetic modality,
  // and fill required pairs in order. These are software fixtures, not sensor evaluation.
  for(const [i,slot] of slots.entries()){
   const region=page.getByRole('region',{name:slot,exact:true});
   if(await region.getByRole('button',{name:'Remove selection',exact:true}).count())await region.getByRole('button',{name:'Remove selection',exact:true}).click();
   const file=slot==='SAR image'?'sar.tif':i===1?'after.tif':'before.tif';
   await expect(page.getByLabel('Upload '+slot,{exact:true})).toBeEnabled({timeout:60000});await page.getByLabel('Upload '+slot,{exact:true}).setInputFiles(resolve(root,file));
   await expect(page.getByAltText(slot+' preview',{exact:true})).toBeVisible({timeout:60000});
  }
  await expect(page.locator('.analysis-preview img')).toHaveCount(slots.length);await expect(page.locator('.focused-analysis>.error')).toHaveCount(0);
  await expect(page.getByRole('button',{name:action,exact:true})).toBeDisabled();
  await page.locator('.analysis-advanced>summary').click();const run=page.waitForResponse(r=>r.url().endsWith('/run')&&r.request().method()==='POST',{timeout:60000});if(route==='optical'){
   const before=(await(await page.request.get(base+'/api/analyses',{headers:h})).json()).total;
   let dropped=false;await page.route('**/api/plans/*/submit',async request=>{if(dropped){await request.continue();return}dropped=true;await request.fetch();await request.abort('connectionreset')});
   await page.getByRole('button',{name:'Run inspect',exact:true}).evaluate(button=>{button.click();button.click()});
   await expect(page.getByRole('button',{name:'Resume / refresh existing analysis'})).toBeVisible({timeout:30000});
   await expect(page.getByRole('button',{name:'Run inspect',exact:true})).toBeDisabled();
   await page.getByRole('button',{name:'Resume / refresh existing analysis'}).click();
   await expect.poll(async()=>(await(await page.request.get(base+'/api/analyses',{headers:h})).json()).total).toBe(before+1);
   await page.unroute('**/api/plans/*/submit');evidence.checks.push('double-click guard and lost-submit-response recovery reuse one analysis');
  }else await page.getByRole('button',{name:'Run inspect',exact:true}).click();const trace=await(await run).json();expect(trace.steps[0].result.success).toBe(true);expect(trace.steps[0].result.prediction).toBe(null);await expect(page.getByText('Step 1: completed',{exact:true})).toBeVisible();await expect(page.getByRole('region',{name:'Analysis result'})).toContainText('Scientific processing completed');
  await page.locator('.analysis-advanced>summary').click();
  for(const width of [1440,390,320]){await page.setViewportSize({width,height:950});expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);await page.evaluate(()=>window.scrollTo(0,0));await page.screenshot({path:resolve(root,route+'-'+width+'.png'),fullPage:true});}
  await page.setViewportSize({width:1440,height:1000});evidence.modules.push({route,slots,aiDisabled:true,metadataTool:'completed',widths:[1440,390,320]});
 }
 expect(evidence.pageErrors).toEqual([]);evidence.status='PASS';writeFileSync(resolve(root,'evidence.json'),JSON.stringify(evidence,null,2));console.log(JSON.stringify({status:'PASS',modules:evidence.modules.length,checks:evidence.checks,evidence:root}));
}catch(e){if(page){await page.screenshot({path:resolve(root,'failure.png'),fullPage:true}).catch(()=>{});writeFileSync(resolve(root,'failure-dom.txt'),await page.locator('body').innerText().catch(()=>''))}writeFileSync(resolve(root,'failure.txt'),String(e)+'\n'+logs);throw e}
finally{if(browser)await browser.close();server.kill();}
