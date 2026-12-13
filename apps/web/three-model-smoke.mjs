// Real local launcher, authenticated browser, real trained adapters. No mock answers.
// Usage: node three-model-smoke.mjs BEFORE_TIFF AFTER_TIFF
import {chromium,expect} from '@playwright/test';
import {spawn,spawnSync} from 'node:child_process';
import {readFileSync,writeFileSync,mkdirSync,existsSync} from 'node:fs';
import {resolve} from 'node:path';
import {createHash} from 'node:crypto';
import net from 'node:net';
const repo=resolve('../..'),before=resolve(process.argv[2]||''),after=resolve(process.argv[3]||'');
// Optional suffix: cpu|cuda SAR_A SAR_B LARGE_BEFORE LARGE_AFTER
const fusionDir=process.env.SATQUERY_FUSION_TESTS;
const four=process.argv.length===9,device=four?process.argv[4]:'cpu';
if(!['cpu','cuda'].includes(device))throw new Error('Unknown device');
if(![4,5,9].includes(process.argv.length)||!existsSync(before)||!existsSync(after))throw new Error('Supply genuine aligned optical RGB512 BEFORE and AFTER TIFFs.');
const tag=Date.now();
const root=resolve(repo,'.cache',(fusionDir?'fusion-'+device+'-':four?'four-model-'+device+'-':'three-model-')+Date.now());mkdirSync(root);
writeFileSync(resolve(root,'sitecustomize.py'),`import os,webbrowser\nfrom pathlib import Path\np=os.environ.get('SATQUERY_TEST_LAUNCH_CAPTURE')\nif p:\n def capture(url):\n  Path(p).write_text(url,encoding='utf-8')\n  return True\n webbrowser.open=capture\n`);
const listener=net.createServer();await new Promise(r=>listener.listen(0,'127.0.0.1',r));const port=listener.address().port;await new Promise(r=>listener.close(r));
const server=spawn('powershell.exe',['-NoProfile','-File',resolve(repo,'scripts/start-local.ps1'),'-Port',String(port),'-Device',device],{cwd:repo,windowsHide:true,env:{...process.env,PYTHONPATH:root,SATQUERY_TEST_LAUNCH_CAPTURE:resolve(root,'launch-url.txt')},stdio:['ignore','pipe','pipe']});
let logs='',browser,page;server.stderr.on('data',d=>logs+=d);
const evidence={scope:fusionDir?'Synthetic encoded Fusion fixtures; no semantic claim':'Actual launcher; genuine source imagery; no reference accuracy claim',runs:[],uploads:[],artifacts:[],routes:[],pageErrors:[],httpErrors:[]};
const save=()=>writeFileSync(resolve(root,'evidence.json'),JSON.stringify(evidence,null,2));
try{
 for(let i=0;i<180&&!existsSync(resolve(root,'launch-url.txt'));i++){if(server.exitCode!==null)throw new Error(logs);await new Promise(r=>setTimeout(r,500));}
 browser=await chromium.launch({channel:'msedge',headless:true});page=await browser.newPage({viewport:{width:1440,height:1000}});
 page.on('pageerror',e=>evidence.pageErrors.push(e.message));page.on('response',r=>{if(r.status()>=400)evidence.httpErrors.push({path:new URL(r.url()).pathname,status:r.status()})});
 await page.goto(readFileSync(resolve(root,'launch-url.txt'),'utf8'));await expect(page.getByText('Authenticated local workspace',{exact:false})).toBeVisible({timeout:60000});
 const base=`http://127.0.0.1:${port}`,headers={'X-SatQuery-Request':'1'};
 const assets=async()=>await(await page.request.get(base+'/api/images',{headers})).json();
 async function upload(path,label){
  const old=await assets();const sha=createHash('sha256').update(readFileSync(path)).digest('hex');
  await expect(page.getByLabel(label,{exact:true})).toBeEnabled({timeout:60000});
  const event=page.waitForResponse(r=>r.url().endsWith('/api/images')&&r.request().method()==='POST',{timeout:90000});
  await page.getByLabel(label,{exact:true}).setInputFiles({name:tag+(four&&[process.argv[7],process.argv[8]].some(p=>path===resolve(p))?'-large':'')+'-'+path.split(/[\\/]/).pop(),mimeType:'image/tiff',buffer:readFileSync(path)});if((await event).status()!==201)throw new Error('Upload failed');
  await expect(page.getByAltText(label.replace('Upload ','')+' preview',{exact:true})).toBeVisible({timeout:60000});
  const item=(await assets()).find(a=>a.sha256===sha&&!old.some(b=>b.image_id===a.image_id));if(!item)throw new Error('Uploaded image not persisted');
  evidence.uploads.push({image_id:item.image_id,sha256:sha,already_present_before_run:old.some(a=>a.sha256===sha),metadata:item.file_metadata});save();return item.image_id;
 }
 async function run(module,question,model,expectedIds){
  if(question)await page.getByLabel('Your question',{exact:true}).fill(question);
  else await expect(page.getByLabel('Your question',{exact:true})).toHaveCount(0);
  const event=page.waitForResponse(r=>r.url().endsWith('/run')&&r.request().method()==='POST',{timeout:360000});
  const start=Date.now();await page.getByRole('button',{name:module==='fusion'?'Analyze Fusion':module==='optical'?'Analyze Image':module==='sar'?'Analyze SAR Image':'Analyze Changes',exact:true}).click();if(module==='fusion')await expect(page.getByText('Analyzing…',{exact:true})).toBeVisible();
  const response=await event;
  if(!response.ok())throw new Error('Analysis HTTP '+response.status());const trace=await response.json(),result=trace.steps[0]?.result,prediction=result?.prediction;
  evidence.runs.push({module,question,seconds:(Date.now()-start)/1000,trace});save();
  if(!result?.success||prediction?.provenance.execution_environment.device!==device||prediction?.provenance.model_id!==model||JSON.stringify(prediction.prediction.evidence_image_ids)!==JSON.stringify(expectedIds))throw new Error('Wrong model/input or failed real inference: '+JSON.stringify(result));
  if(question&&prediction.question!==question)throw new Error('Question did not round-trip');
  if(device==='cuda'&&!(Number(prediction.provenance.execution_environment.peak_cuda_allocated_bytes)>0))throw new Error('No CUDA allocation observed');
  if(module==='change-detection'){
   await expect(page.getByTestId('change-result')).toBeVisible();await expect(page.getByAltText('CD-V1 change overlay on AFTER image')).toBeVisible();
   for(let i=0;i<3;i++){const r=await page.request.get(`${base}/api/analyses/${trace.analysis_id}/artifacts/0/${i}`,{headers});if(!r.ok())throw new Error('Artifact download failed');const b=await r.body();const hash=createHash('sha256').update(b).digest('hex');if(hash!==result.outputs[i].sha256)throw new Error('Artifact hash mismatch');writeFileSync(resolve(root,`${trace.analysis_id}-${i}.${i?'png':'tif'}`),b);evidence.artifacts.push({analysis:trace.analysis_id,index:i,sha256:hash,type:r.headers()['content-type']});}
   await page.getByLabel('Prediction view').selectOption('mask');await expect(page.getByAltText('CD-V1 predicted change mask')).toBeVisible();
  }else await expect(page.locator('.model-answer').first()).toHaveText(prediction.prediction.answer);
  await page.screenshot({path:resolve(root,`${evidence.runs.length}-${module}.png`),fullPage:true});save();
  return trace;
 }
 async function checkOrdering(first,second){
  const data={task:'change_detection',image_ids:[second,first]};
  const denied=await page.request.post(base+'/api/plans',{headers,data});
  if(denied.status()!==403)throw new Error('Missing Origin was not refused');
  const response=await page.request.post(base+'/api/plans',{headers:{...headers,Origin:base},data});
  if(!response.ok())throw new Error('Plan request failed '+response.status());
  const reversed=await response.json();
  if(reversed.status!=='blocked'||reversed.steps[0]?.error?.code!=='PAIR_INCOMPATIBLE')throw new Error('Reversed dates were not rejected by the pair validator');
  evidence.reversedDateRefusal=reversed;save();
 }
 const replay=!four&&process.argv[4];
 if(fusionDir){
  const fixture=name=>resolve(fusionDir,'tiff_validation',name);
  const prior=JSON.parse(readFileSync(resolve(fusionDir,'LOCAL_'+device.toUpperCase()+'_INFERENCE_REPORT.json'),'utf8'));
  await page.goto(base+'/analysis/optical/');
  await page.getByLabel('Select analysis model').selectOption('fusion');
  const first=await upload(fixture('synthetic_optical.tif'),'Upload Optical image');
  const second=await upload(fixture('synthetic_sar_vv_vh.tif'),'Upload SAR image');
  const confirm=page.getByLabel(/I confirm encoded/);
  await confirm.check();
  let instance;
  for(const row of [...prior.results,{task:'official_caption',question:'Describe the mapped land cover in this scene.'}]){
   await page.getByLabel('Query type').selectOption(row.task);
   const trace=await run('fusion',row.question,'satquery-fusion-v1',[first,second]);
   const pred=trace.steps[0].result.prediction,env=pred.provenance.execution_environment;
   if(row.prediction!==undefined)expect(pred.prediction.answer).toBe(row.prediction);
   expect(env.task).toBe(row.task);
   if(instance){expect(env.instance).toBe(instance);expect(env.reused).toBe('True')}
   instance=env.instance;
  }
  const last=evidence.runs.at(-1).trace;
  const download=page.waitForEvent('download');
  await page.getByRole('button',{name:'Download report',exact:true}).first().click();
  const report=await download;
  expect(readFileSync(await report.path(),'utf8')).toContain(last.analysis_id);
  for(const width of [390,768,1440]){
   await page.setViewportSize({width,height:1000});
   if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw new Error('Overflow '+width);
   await page.evaluate(()=>window.scrollTo(0,0));
   await page.screenshot({path:resolve(root,'fusion-'+width+'.png'),fullPage:true});
  }
  await page.getByRole('button',{name:'Remove selection'}).last().click();
  await upload(fixture('shifted_sar.tif'),'Upload SAR image');
  await confirm.check();
  await page.getByRole('button',{name:'Analyze Fusion'}).click();
  await expect(page.locator('.analysis-question [role=alert]')).toContainText(/grid/i,{timeout:60000});
  const history=await(await page.request.get(base+'/api/analyses',{headers})).json();
  for(const {trace} of evidence.runs)expect(history.items.some(a=>a.analysis_id===trace.analysis_id)).toBeTruthy();
  await page.goto(base+'/results/detail/?id='+last.analysis_id);
  await expect(page.locator('.model-answer').first()).toHaveText(last.steps[0].result.prediction.prediction.answer,{timeout:60000});
  evidence.historyAndReports=true;
  if(device==='cuda'){
   // Switch away from the persistent engine. One genuine private example per prior specialist.
   await page.goto(base+'/analysis/optical/');
   const optical=await upload(before,'Upload Satellite image');
   await run('optical','Is there vegetation in the image?','satquery_optical_v4',[optical]);
   await page.goto(base+'/analysis/change-vqa/?image='+optical);
   await expect(page.getByAltText('BEFORE image preview')).toBeVisible({timeout:90000});
   const later=await upload(after,'Upload AFTER image');
   await run('change-vqa','Have the areas of buildings changed in the first image?','satquery_cdvqa_v1',[optical,later]);
   await page.goto(base+'/analysis/change-detection/?image='+optical);
   await expect(page.getByAltText('BEFORE image preview')).toBeVisible({timeout:90000});
   await page.getByRole('button',{name:'Choose Existing Image',exact:true}).click();
   const filename=tag+'-'+after.split(/[\\/]/).pop();
   await page.getByRole('searchbox').fill(filename);
   await page.getByRole('dialog').getByRole('button').filter({has:page.locator('strong').filter({hasText:filename})}).click();
   await run('change-detection',null,'satquery-cd-v1',[optical,later]);
   await page.goto(base+'/analysis/sar/');
   const radar=await upload(resolve(process.argv[5]),'Upload SAR image');
   await run('sar','What is the primary scene category in this SAR image?','satquery-sar-v1',[radar]);
  }
 }else if(replay){
  const prior=JSON.parse(readFileSync(resolve(replay),'utf8'));
  const record=prior.runs.find(r=>r.module==='change-detection'&&r.trace.steps[0].result.success);
  const id=record.trace.analysis_id;
  await checkOrdering(...record.trace.steps[0].result.prediction.prediction.evidence_image_ids);
  await page.goto(base+'/results/detail/?id='+id);
  for(const width of [1440,768,390]){
   await page.setViewportSize({width,height:960});
   await page.reload();
   const panel=page.getByTestId('change-result');
   await expect(panel).toContainText(record.trace.steps[0].result.validation.statistics.changed_percentage.toFixed(2)+'%',{timeout:60000});
   await expect(panel.getByRole('img')).toHaveJSProperty('naturalWidth',512,{timeout:30000});
   await panel.getByLabel('Prediction view').selectOption('mask');
   await expect(panel.getByAltText('CD-V1 predicted change mask')).toHaveJSProperty('naturalWidth',512);
   if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw new Error('History overflow '+width);
   await page.screenshot({path:resolve(root,'history-'+width+'.png'),fullPage:true});
  }
  const denied=await (await browser.newContext()).request.get(base+'/api/analyses/'+id+'/artifacts/0/0',{headers});
  if(denied.status()!==401)throw new Error('Unauthenticated artifact was not rejected');
  evidence.historyReplay={id,widths:[1440,768,390],anonymousStatus:denied.status()};
 }else{
 await page.goto(base+'/analysis/optical/');const first=await upload(before,'Upload Satellite image');await run('optical','Is there vegetation in the image?','satquery_optical_v4',[first]);
 await page.goto(base+'/analysis/change-vqa/?image='+first);await expect(page.getByAltText('BEFORE image preview')).toBeVisible({timeout:60000});const second=await upload(after,'Upload AFTER image');await run('change-vqa','Have the areas of buildings changed in the first image?','satquery_cdvqa_v1',[first,second]);
 async function selectAfter(){await page.getByRole('button',{name:'Choose Existing Image',exact:true}).click();const filename=tag+'-'+after.split(/[\\/]/).pop();await page.getByRole('searchbox').fill(filename);const candidates=page.getByRole('dialog').getByRole('button').filter({has:page.locator('strong').filter({hasText:filename})});await expect(candidates).toHaveCount(1);await candidates.click();await expect(page.getByAltText('AFTER image preview')).toBeVisible({timeout:60000});}
 await page.goto(base+'/analysis/change-detection/?image='+first);await expect(page.getByAltText('BEFORE image preview')).toBeVisible({timeout:60000});await selectAfter();await run('change-detection',null,'satquery-cd-v1',[first,second]);
 async function sar(path){
  await page.goto(base+'/analysis/sar/');
  const id=await upload(resolve(path),'Upload SAR image');
  const trace=await run('sar','What is the primary scene category in this SAR image?','satquery-sar-v1',[id]);
  await page.goto(base+'/results/detail/?id='+trace.analysis_id);
  await expect(page.locator('.model-answer').first()).toHaveText(trace.steps[0].result.prediction.prediction.answer,{timeout:60000});
  return id;
 }
 if(four)await sar(process.argv[5]);

 await page.goto(base+'/analysis/optical/?image='+second);await expect(page.getByAltText('Satellite image preview')).toBeVisible({timeout:60000});await run('optical','Are there buildings in the image?','satquery_optical_v4',[second]);
 if(four){
  await sar(process.argv[6]);
  await page.goto(base+'/analysis/change-detection/');
  const left=await upload(resolve(process.argv[7]),'Upload BEFORE image');
  const right=await upload(resolve(process.argv[8]),'Upload AFTER image');
  const tiled=await run('change-detection',null,'satquery-cd-v1',[left,right]);
  const stats=tiled.steps[0].result.validation.statistics;
  const meta=evidence.uploads.at(-1).metadata;
  if(stats.width!==meta.width||stats.height!==meta.height||stats.width*stats.height===512**2)throw new Error('Expected tiled output on original grid');
  await page.goto(base+'/results/detail/?id='+tiled.analysis_id);
  await expect(page.getByTestId('change-result').getByRole('img')).toHaveJSProperty('naturalWidth',meta.width,{timeout:60000});
  const anonymous=await browser.newContext();
  const denied=await anonymous.request.get(base+'/api/analyses/'+tiled.analysis_id+'/artifacts/0/0',{headers});
  if(denied.status()!==401)throw new Error('Anonymous artifact access was not denied');
  await anonymous.close();
  evidence.tiledHistory={width:meta.width,anonymousStatus:denied.status()};save();
 }else{
 await page.goto(base+'/analysis/change-detection/?image='+first);await expect(page.getByAltText('BEFORE image preview')).toBeVisible({timeout:60000});await selectAfter();await run('change-detection',null,'satquery-cd-v1',[first,second]);
 }
 await page.goto(base+'/analysis/change-vqa/?image='+first);await expect(page.getByAltText('BEFORE image preview')).toBeVisible({timeout:60000});await selectAfter();await run('change-vqa','What type of change is the largest?','satquery_cdvqa_v1',[first,second]);
 await page.goto(base+'/analysis/optical/?image='+first);await expect(page.getByAltText('Satellite image preview')).toBeVisible({timeout:60000});
 for(const question of ['Describe this satellite image.','What country is this image in and what is its area?'])await run('optical',question,'satquery_optical_v4',[first]);
 if(four){
  const patch=evidence.uploads.find(a=>a.metadata.modality==='sar');
  await page.goto(base+'/analysis/sar/?image='+patch.image_id);
  await expect(page.getByAltText('SAR image preview')).toBeVisible({timeout:60000});
  for(const question of ['Is this a forest?','What country is this scene in?'])
   await run('sar',question,'satquery-sar-v1',[patch.image_id]);
 }
 const history=await(await page.request.get(base+'/api/analyses',{headers})).json();
 for(const {trace} of evidence.runs){
  if(!history.items.some(h=>h.analysis_id===trace.analysis_id))throw new Error('Missing history entry');
  const report=await page.request.get(base+'/api/analyses/'+trace.analysis_id+'/report',{headers});
  if(!report.ok()||!(await report.text()).includes(trace.analysis_id))throw new Error('Missing JSON report');
 }
 evidence.historyAndReports=true;save();
 await checkOrdering(first,second);
 for(const route of ['/','/models/','/analysis/optical/','/analysis/change-vqa/','/analysis/change-detection/','/analysis/sar/','/analysis/fusion/','/results/','/reports/','/images/','/workspace/','/evaluation/','/help/']){const r=await page.goto(base+route);if(!r.ok())throw new Error('Route failed '+route);await expect(page.locator('main')).toBeVisible();evidence.routes.push(route);}
 await page.goto(base+'/analysis/change-detection/?image='+first);await expect(page.getByAltText('BEFORE image preview')).toBeVisible({timeout:60000});await selectAfter();
 for(const width of [390,768,1440]){await page.setViewportSize({width,height:1000});if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw new Error('Horizontal overflow '+width);}
 }
 if(evidence.pageErrors.length||evidence.httpErrors.length)throw new Error('Browser errors recorded');evidence.status='PASS';save();console.log(JSON.stringify({status:'PASS',realJobs:evidence.runs.length,evidence:root}));
}catch(error){evidence.status='FAIL';evidence.failure=String(error);save();if(page)await page.screenshot({path:resolve(root,'failure.png'),fullPage:true}).catch(()=>{});throw error}
finally{if(browser)await browser.close();if(server.exitCode===null)spawnSync('taskkill.exe',['/PID',String(server.pid),'/T','/F'],{windowsHide:true,stdio:'ignore'});}
