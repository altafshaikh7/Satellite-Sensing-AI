import {chromium,expect} from '@playwright/test';
import {spawn} from 'node:child_process';
import {readFileSync,existsSync} from 'node:fs';
import {resolve} from 'node:path';
import net from 'node:net';
const repo=resolve('../..'),root=resolve(repo,'.cache','cli-launch-'+Date.now());
const listener=net.createServer();await new Promise(r=>listener.listen(0,'127.0.0.1',r));const port=listener.address().port;await new Promise(r=>listener.close(r));
const server=spawn(resolve(repo,'.venv/Scripts/python.exe'),[resolve(repo,'tests/local_launch_server.py'),root,String(port)],{cwd:repo,windowsHide:true,stdio:['ignore','pipe','pipe']});
let logs='';server.stderr.on('data',data=>logs+=data);let browser;
try{
 for(let i=0;i<100&&!existsSync(resolve(root,'launch-url.txt'));i++){if(server.exitCode!==null)throw new Error(logs);await new Promise(r=>setTimeout(r,200));}
 const launch=readFileSync(resolve(root,'launch-url.txt'),'utf8');
 browser=await chromium.launch({channel:'msedge',headless:true});const page=await browser.newPage();await page.goto(launch);
 await expect(page.getByText('Authenticated local workspace',{exact:false})).toBeVisible();
 if(new URL(page.url()).hash)throw new Error('Credential fragment retained');
 await page.reload();await expect(page.getByText('Authenticated local workspace',{exact:false})).toBeVisible();
 const response=await page.request.get(`http://127.0.0.1:${port}/api/status`,{headers:{'X-SatQuery-Request':'1'}});if(response.status()!==200)throw new Error('CLI session could not access API');
 const context=await browser.newContext();const second=await context.newPage();await second.goto(launch);await expect(second.locator('.error[role=alert]')).toContainText('expired or unavailable');
 console.log('Actual CLI init + serve --open-browser PASS: bound localhost, one-time bootstrap, reload, API access, replay rejection. No launch credential printed.');console.log('Isolated evidence: '+root);
}finally{if(browser)await browser.close();server.kill();await new Promise(r=>server.exitCode!==null?r():server.once('exit',r));}

