// Actual PowerShell launcher + preserved operator config, not a development server.
// Adds explicitly named verification uploads/jobs; never deletes user records.
import {chromium,expect} from '@playwright/test';
import {spawn,spawnSync} from 'node:child_process';
import {readFileSync,writeFileSync,mkdirSync,existsSync,readdirSync} from 'node:fs';
import {resolve} from 'node:path';
import net from 'node:net';
const repo=resolve('../..'),root=resolve(repo,'.cache','actual-launch-'+Date.now());mkdirSync(root);
// Capture only the browser-open side effect of the genuine launcher. No app/session
// implementation is replaced; its one-time cookie bootstrap remains fully exercised.
writeFileSync(resolve(root,'sitecustomize.py'),`import os,webbrowser\nfrom pathlib import Path\np=os.environ.get('SATQUERY_TEST_LAUNCH_CAPTURE')\nif p:\n def capture(url):\n  Path(p).write_text(url,encoding='utf-8')\n  return True\n webbrowser.open=capture\n`);
const listener=net.createServer();await new Promise(r=>listener.listen(0,'127.0.0.1',r));const port=listener.address().port;await new Promise(r=>listener.close(r));
const server=spawn('powershell.exe',['-NoProfile','-File',resolve(repo,'scripts/start-local.ps1'),'-Port',String(port)],{cwd:repo,windowsHide:true,env:{...process.env,PYTHONPATH:root,SATQUERY_TEST_LAUNCH_CAPTURE:resolve(root,'launch-url.txt')},stdio:['ignore','pipe','pipe']});
let logs='',browser,page;server.stderr.on('data',d=>logs+=d);const evidence={routes:[],runs:[],networkFailures:[],pageErrors:[],consoleErrors:[],scope:'Actual launcher/operator session; real GeoTIFF and real optical weights'};
try{
 for(let i=0;i<180&&!existsSync(resolve(root,'launch-url.txt'));i++){if(server.exitCode!==null)throw new Error(logs);await new Promise(r=>setTimeout(r,500));}
 browser=await chromium.launch({channel:'msedge',headless:true});page=await browser.newPage({viewport:{width:1440,height:1000}});
 let expectedFailure=false;
 page.on('framenavigated',f=>{if(f===page.mainFrame())logs+='\nNAV '+new URL(f.url()).pathname});
 page.on('pageerror',e=>evidence.pageErrors.push(e.message));
 page.on('console',m=>{if(m.type()==='error'&&!expectedFailure)evidence.consoleErrors.push(m.text())});
 page.on('response',r=>{if(r.status()>=400&&!expectedFailure)evidence.networkFailures.push({path:new URL(r.url()).pathname,status:r.status()})});
 const base=`http://127.0.0.1:${port}`;await page.goto(readFileSync(resolve(root,'launch-url.txt'),'utf8'));
 await expect(page.getByText('Authenticated local workspace',{exact:false})).toBeVisible({timeout:60000});
 const routes=[];function walk(dir,parts=[]){for(const e of readdirSync(dir,{withFileTypes:true})){if(e.isDirectory())walk(resolve(dir,e.name),[...parts,e.name]);else if(e.name==='page.tsx')routes.push('/'+parts.join('/')+(parts.length?'/':''));}}walk(resolve('app'));
 for(const route of routes){await page.goto(base+route);await expect(page.locator('h1')).toHaveCount(1);await page.getByRole('navigation',{name:'Main navigation'}).getByRole('link',{name:'Home',exact:true}).click();await expect(page).toHaveURL(base+'/');evidence.routes.push(route);}
 if(routes.length!==19)throw new Error('Unexpected application route count');
 const favicon=await page.request.get(base+'/favicon.ico');if(favicon.status()!==200||!favicon.headers()['content-type'].startsWith('image/'))throw new Error('Favicon failed');
 await page.goto(base+'/analysis/optical/');await expect(page.getByLabel('Upload Satellite image',{exact:true})).toBeEnabled({timeout:60000});
 const original=resolve(process.env.USERPROFILE,'Downloads','RGB.byte.tif'),crop=resolve(repo,'.cache/optical-valid-20261120/RGB.valid-crop.tif');
 async function upload(file){
  const headers={'X-SatQuery-Request':'1'};
  const previous=await(await page.request.get(base+'/api/images',{headers})).json();
  const event=page.waitForEvent('filechooser');await page.getByLabel('Upload Satellite image',{exact:true}).click();const chooser=await event;
  const response=page.waitForResponse(r=>r.url().endsWith('/api/images')&&r.request().method()==='POST');
  await chooser.setFiles(file);const r=await response;if(r.status()!==201)throw new Error('Upload HTTP '+r.status());
  await expect(page.getByAltText('Satellite image preview',{exact:true})).toBeVisible({timeout:60000});
  const assets=await(await page.request.get(base+'/api/images',{headers})).json();
  const added=assets.filter(a=>!previous.some(p=>p.image_id===a.image_id));
  if(added.length!==1||added[0].file_bytes!==readFileSync(file).length)throw new Error('Upload did not persist exactly one matching asset');
  return added[0];
 }
 async function ask(question,success){await page.getByLabel('Your question').fill(question);await expect(page.getByTestId('model-answer')).toHaveCount(0);const event=page.waitForResponse(r=>r.url().endsWith('/run')&&r.request().method()==='POST',{timeout:310000});await page.getByRole('button',{name:'Analyze Image',exact:true}).click();const trace=await(await event).json();evidence.runs.push(trace);writeFileSync(resolve(root,'evidence.json'),JSON.stringify(evidence,null,2));if(trace.steps[0].result.success!==success)throw new Error(JSON.stringify(trace));return trace;}

 const first=await upload(original);evidence.originalUpload=first;
 const rejected=await ask('Is there vegetation in the image?',false);
 if(rejected.steps[0].result.error.code!=='INPUT_NODATA')throw new Error('Expected explicit NoData refusal');
 await expect(page.locator('.analysis-question [role=alert]')).toContainText('NoData');
 await page.evaluate(()=>window.scrollTo(0,0));await page.screenshot({path:resolve(root,'nodata-explanation.png'),fullPage:true});
 await page.getByRole('button',{name:'Remove selection',exact:true}).click();const valid=await upload(crop);evidence.validUpload=valid;
 for(const question of ['Is there vegetation in the image?','Are there buildings in the image?']){
  const trace=await ask(question,true),p=trace.steps[0].result.prediction;
  if(p.provenance.model_id!=='satquery_optical_v4'||p.provenance.execution_environment.checkpoint!=='checkpoint_04437'||p.prediction.evidence_image_ids[0]!==valid.image_id)throw new Error('Model/input mismatch');
  await expect(page.locator('.model-answer')).toHaveText(p.prediction.answer);
 }
 await page.evaluate(()=>window.scrollTo(0,0));await page.screenshot({path:resolve(root,'optical-geotiff-result.png'),fullPage:true});
 await page.getByRole('button',{name:'Remove selection',exact:true}).click();
 expectedFailure=true;
 const bad=resolve(root,'broken.tif');writeFileSync(bad,'Not a TIFF');const failed=page.waitForResponse(r=>r.url().endsWith('/api/images')&&r.request().method()==='POST');await page.getByLabel('Upload Satellite image',{exact:true}).setInputFiles(bad);const badResponse=await failed;
 if(badResponse.status()!==409)throw new Error('Corrupt raster must reject');
 await expect(page.locator('.error[role=alert]')).toContainText('CORRUPT_RASTER');await expect(page.locator('.error[role=alert]')).toContainText('not a readable TIFF');
 evidence.corruptUpload={status:badResponse.status(),message:await page.locator('.error[role=alert]').innerText()};
 await page.context().clearCookies();const expired=page.waitForResponse(r=>r.url().endsWith('/api/images')&&r.request().method()==='POST');await page.getByLabel('Upload Satellite image',{exact:true}).setInputFiles(crop);if((await expired).status()!==401)throw new Error('Expired session must reject');
 await expect(page.locator('.error[role=alert]')).toContainText('Authentication required');await expect(page.getByLabel('Upload Satellite image',{exact:true})).toBeDisabled();
 if(evidence.networkFailures.length||evidence.pageErrors.length||evidence.consoleErrors.length)throw new Error(JSON.stringify({network:evidence.networkFailures,page:evidence.pageErrors,console:evidence.consoleErrors}));
 evidence.status='PASS';writeFileSync(resolve(root,'evidence.json'),JSON.stringify(evidence,null,2));console.log(JSON.stringify({status:'PASS',routes:routes.length,realOpticalJobs:2,NoDataRefusal:true,uploadErrors:true,evidence:root}));
}catch(e){if(page){await page.screenshot({path:resolve(root,'failure.png'),fullPage:true}).catch(()=>{});writeFileSync(resolve(root,'failure-dom.txt'),await page.locator('body').innerText().catch(()=>''))}writeFileSync(resolve(root,'evidence.json'),JSON.stringify(evidence,null,2));writeFileSync(resolve(root,'failure.txt'),String(e)+'\n'+logs);throw e}
finally{if(browser)await browser.close();if(server.exitCode===null)spawnSync('taskkill.exe',['/PID',String(server.pid),'/T','/F'],{windowsHide:true,stdio:'ignore'});}
