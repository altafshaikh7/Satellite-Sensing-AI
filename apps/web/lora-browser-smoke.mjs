// Explicit real-weight end-to-end checks. Synthetic temporal images are technical fixtures.
import {chromium,expect} from '@playwright/test';
import {spawn} from 'node:child_process';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import net from 'node:net';
const repo=resolve('../..'),root=resolve(repo,'.cache','lora-browser-'+Date.now());
const listener=net.createServer();await new Promise(r=>listener.listen(0,'127.0.0.1',r));const port=listener.address().port;await new Promise(r=>listener.close(r));
const server=spawn(resolve(repo,'.venv/Scripts/python.exe'),[resolve(repo,'tests/lora_browser_server.py'),root,String(port)],{cwd:repo,windowsHide:true,stdio:['ignore','pipe','pipe']});
let logs='',browser;server.stderr.on('data',d=>logs+=d.toString());
const report={scope:'Real weights and browser; synthetic temporal fixtures, not genuine-pair scientific validation',runs:[],pageErrors:[]};
try{
 const base=`http://127.0.0.1:${port}`;
 let ready=false;for(let i=0;i<240;i++){try{if((await fetch(base)).ok){ready=true;break}}catch{}if(server.exitCode!==null)throw new Error(logs);await new Promise(r=>setTimeout(r,500));}
 if(!ready)throw new Error('Model harness startup timed out');
 browser=await chromium.launch({channel:'msedge',headless:true});const page=await browser.newPage({viewport:{width:1440,height:1000}});
 page.on('pageerror',e=>report.pageErrors.push(e.message));
 await page.goto(base+'/#launch='+readFileSync(resolve(root,'launch.txt'),'utf8'));
 await expect(page.getByText('Authenticated local workspace',{exact:false})).toBeVisible({timeout:60000});
 async function upload(name,label){await expect(page.getByLabel(label,{exact:true})).toBeEnabled({timeout:60000});await page.getByLabel(label,{exact:true}).setInputFiles(resolve(root,name));await expect(page.getByAltText(label.replace('Upload ','')+' preview',{exact:true})).toBeVisible({timeout:60000});}
 async function ask(question,model,task){
  await page.getByLabel('Your question').fill(question);
  await expect(page.getByTestId('model-answer')).toHaveCount(0);
  const response=page.waitForResponse(r=>r.url().endsWith('/run')&&r.request().method()==='POST',{timeout:310000});
  await page.getByRole('button',{name:task==='vqa'?'Analyze Image':'Analyze Changes',exact:true}).click();const trace=await(await response).json();
  const prediction=trace.steps[0].result?.prediction;
  if(!trace.steps[0].result?.success||prediction?.provenance.model_id!==model||prediction?.prediction.task!==task)throw new Error(JSON.stringify(trace));
  await expect(page.locator('.model-answer')).toHaveText(prediction.prediction.answer,{timeout:10000});
  await expect(page.getByTestId('model-answer')).toContainText(question);
  report.runs.push(trace);writeFileSync(resolve(root,'evidence.json'),JSON.stringify(report,null,2));
  return trace;
 }
 await page.goto(base+'/analysis/optical/');await upload('optical-smoke.tif','Upload Satellite image');
 await ask('Is there vegetation in the image?','satquery_optical_v4','vqa');
 await page.evaluate(()=>window.scrollTo(0,0));await page.screenshot({path:resolve(root,'optical-result.png'),fullPage:true});
 await ask('Describe this satellite image.','satquery_optical_v4','vqa');await expect(page.getByAltText('Satellite image preview',{exact:true})).toHaveCount(1);
 await page.goto(base+'/analysis/change-vqa/');await upload('synthetic-0.tif','Upload BEFORE image');await upload('synthetic-1.tif','Upload AFTER image');
 await ask('Have the areas of buildings changed in the first image?','satquery_cdvqa_v1','change_vqa');
 await page.evaluate(()=>window.scrollTo(0,0));await page.screenshot({path:resolve(root,'cdvqa-technical-result.png'),fullPage:true});
 await ask('What type of change is the largest?','satquery_cdvqa_v1','change_vqa');await expect(page.locator('.analysis-preview img')).toHaveCount(2);
 await page.setViewportSize({width:390,height:844});
 if(await page.evaluate(()=>document.documentElement.scrollWidth>window.innerWidth+1))throw new Error('Mobile inference result overflows');
 await page.evaluate(()=>window.scrollTo(0,0));await page.screenshot({path:resolve(root,'mobile-result.png'),fullPage:true});
 if(report.pageErrors.length)throw new Error(JSON.stringify(report.pageErrors));
 report.status='PASS';writeFileSync(resolve(root,'evidence.json'),JSON.stringify(report,null,2));console.log(JSON.stringify({status:'PASS',realInferenceJobs:report.runs.length,pageErrors:0,evidence:root}));
}catch(error){writeFileSync(resolve(root,'failure.txt'),String(error)+'\n'+logs);throw error}
finally{if(browser)await browser.close();server.kill();}
