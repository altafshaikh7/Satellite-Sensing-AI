// Node 24. Run from repository root with sharp and gifenc installed in a scratch directory.
const sharp=require('sharp'),{GIFEncoder,quantize,applyPalette}=require('gifenc'),fs=require('fs')
const root='docs/readme/'
for(const d of ['animations','diagrams'])fs.mkdirSync(root+d,{recursive:true})
const flows={
'end-to-end-workflow':['From image to evidence','Choose TIFFs • enter a question or select a tool','Web client → authenticated FastAPI upload','Validate image metadata, grid and valid pixels','Prepare bands • match task and input roles','Route the request • check approved inventory','*','Run on CPU or CUDA • validate the output','Review answer, caption or mask with the inputs','Download JSON and available raster artifacts'],
'optical-v4-workflow':['Optical V4','One optical TIFF • RGB display bands','Check channel order, range and valid pixels','Image processor → visual tokens','Combine image with a question or caption prompt','SmolVLM 256M • trained Q/V LoRA','Greedy decoding → answer beside the preview'],
'cdvqa-v1-workflow':['Change VQA','Earlier optical frame + later optical frame','Check pair compatibility and chronology','Encode BEFORE then AFTER in the prompt','Bind the question to both images','SmolVLM 256M • temporal LoRA','Inspect the generated answer against both dates'],
'cd-v1-workflow':['Change detection','Aligned RGB pair • valid overlap','Extract corresponding 512 px windows','Shared encoder • one pass per date','Compare features at corresponding scales','U-Net decoder → change logits','Average overlapping logits • sigmoid • threshold','Masked GeoTIFF • overlay • pixel counts'],
'sar-v1-workflow':['Radar interpretation','Sentinel-style VV then VH • 64 × 64 dB','Validate float32 channels and polarization','Floor treatment • VV, VH and difference','Training percentile scaling → image encoder','Question tokens + SmolVLM 500M LoRA','Generated scene response • check against evidence'],
'fusion-v1-workflow':['Optical + radar','Paired 120 px RGB and encoded radar patches','Check encoding and alignment declaration','Read optical first, then VV/VH display composite','Encode both images and the task prompt','Isolated SmolVLM 500M • paired LoRA','Experimental answer and execution record'],
'model-routing':['Specialist selection','Validate count, roles and modality','Match request clauses to supported intents','Check pair constraints • abstain on conflict','Choose compatible steps from the registry','*','Run approved steps in order','Combine traces and available output artifacts'],
'model-training-pipeline':['Offline training lifecycle','Collect imagery and references • check rights','Validate joins, preprocessing and split assignments','Initialize VLM adapters or Siamese network','Optimize on training examples • save checkpoints','Select on development data • evaluate separately','Export weights, preprocessing and identity','Verify hashes and approval → test local inference'],
'geospatial-processing':['Raster preparation','Read TIFF headers under input limits','Identify CRS, transform and band semantics','Combine NoData and valid pixel masks','Check common grid or request explicit alignment','Build display preview separately from science bands','Compute index or prepare model-specific tensor','Record valid support, grid and output provenance'],
'deployment-workflow':['Temporary route • offline','Owner browser → Vercel static frontend','Relay verifies origin and owner digest','Challenge proof + signed HTTPS request','Cloudflare Quick Tunnel • public DNS blocked','Loopback gateway • MAC, replay and expiry checks','Private FastAPI → local GPU or CPU','Return authorized results through the relay'],
'system-architecture':['System architecture','Presentation   /   Next.js static pages + React','API   /   authentication, upload and planning','Geospatial   /   Rasterio, PROJ and NumPy','Registry   /   task contracts and verified weights','*','Execution   /   worker limits and model switching','Persistence   /   SQLite state + signed files','Delivery   /   previews, results and JSON'],
'frontend-architecture':['Browser architecture','App Router • static export of 19 pages','Layout + shell → shared session provider','Feature pages • Workspace and specialists','Upload and preview • image registry identifiers','Typed API calls • pending, error and result states','History views → report and artifact downloads'],
'backend-architecture':['FastAPI request lifecycle','Authenticate and select the operator store','Validate a query or explicit operation','Plan against stored images and model contracts','Submit → persist analysis state','Run monitored steps • retain errors and receipts','Verify results → authorized retrieval'],
'database-architecture':['Logical storage links','Operator root • isolated storage and signing key','SQLite records • name, payload and MAC','Image references → staged files + metadata','Plan references → selected image IDs and tasks','Analysis references → plan and step results','Output manifests → files and downloadable report'],
'security-architecture':['Trust boundaries','Browser session or operator bearer','Optional remote relay • exact origin and HMAC','Loopback API • authentication and scoped store','Validate input, file integrity and job limits','Only approved model artifacts may execute','Owner-scoped report and artifact retrieval'],
'deployment-architecture':['Deployment boundaries','Proposed public edge • Vercel Hobby','Server-side relay • no model files','Temporary HTTPS origin • currently unavailable','Laptop gateway on loopback • 2 hour limit','Local API • private database and image store','One active neural execution • CPU or CUDA']}
const colors=['#56dcfc','#94aafa','#f2be66','#6feed0','#e5a0fc'],names=['Optical V4','CDVQA V1','CD-V1','SAR-V1','Fusion V1']
const txt=(x,y,t,size=24,c='#eef7ff',align='middle')=>'<text x="'+x+'" y="'+y+'" text-anchor="'+align+'" font-family="Arial, sans-serif" font-weight="bold" font-size="'+size+'" fill="'+c+'">'+t+'</text>'
const box=(x,y,w,h,c,stroke=c)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="10" fill="'+c+'" stroke="'+stroke+'" stroke-width="2"/>'
function svg(key,progress=-1){
 const [title,...rows]=flows[key],h=128+rows.length*80
 let s=box(1,1,958,h-2,'#071729')+txt(44,44,'SATQUERY    /    '+(key.includes('architecture')?'DESIGN':'WORKFLOW'),16,'#69dfea','start')+txt(44,86,title,36,'#fff','start')
 rows.forEach((row,i)=>{
 const y=111+i*80,active=Math.floor(progress)===i
 if(i)s+='<path d="M480 '+(y-24)+'v18m-6 -6 6 6 6 -6" fill="none" stroke="#8cabc6" stroke-width="3"/>'
 if(row==='*')names.forEach((n,j)=>{let x=34+j*180;s+=box(x,y,170,56,active?'#184468':'#122b46',colors[j])+txt(x+85,y+36,n,22,colors[j])})
 else s+=box(36,y,888,56,active?'#154565':'#102941',active?'#67e9fc':'#254867')+txt(78,y+36,('0'+(i+1)).slice(-2),19,'#6ddbf7')+txt(502,y+36,row,24)
 if(active)s+=box(39,y+51,Math.max(3,880*(progress-i)),4,'#64e4fa')
 })
 return '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="'+h+'" viewBox="0 0 960 '+h+'">'+s+'</svg>'
}
async function run(){
for(let [key,flow] of Object.entries(flows)){
 fs.writeFileSync(root+'diagrams/'+key+'.svg',svg(key))
 if(key.includes('architecture'))continue
 const gif=GIFEncoder()
 for(let i=0;i<(flow.length-1)*8;i++){
 const {data,info}=await sharp(Buffer.from(svg(key,i/8))).ensureAlpha().raw().toBuffer({resolveWithObject:true})
 const pal=quantize(data,64)
 gif.writeFrame(applyPalette(data,pal),info.width,info.height,{palette:pal,delay:110})
 }
 gif.finish();fs.writeFileSync(root+'animations/'+key+'.gif',gif.bytes());console.log(key)
}
let s=box(1,1,958,440,'#071729')+txt(48,59,'Fusion V1   /   Same 512 questions',34,'white','start')+txt(48,98,'Correct answers by input condition   •   native VQA subset',21,'#88caed','start')
;['Optical + SAR','Optical alone','SAR alone','Question only'].forEach((n,i)=>{let y=140+i*65,v=[247,234,249,189][i];s+=txt(48,y+23,n,22,'#fff','start')+box(245,y,512,28,'#183450')+box(245,y,v,28,colors[i])+txt(790,y+22,v+' / 512',22,'#fff','start')})
fs.writeFileSync(root+'diagrams/model-benchmarks.svg','<svg xmlns="http://www.w3.org/2000/svg" width="960" height="442">'+s+'</svg>')
}
run()
