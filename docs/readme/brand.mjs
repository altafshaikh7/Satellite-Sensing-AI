import * as lib from 'simple-icons'
import fs from 'node:fs'
let count=0
const groups=[
'Python/python TypeScript/typescript JavaScript/javascript React/react Next.js/nextdotjs Node.js/nodedotjs HTML5/html5 CSS/css',
'PyTorch/pytorch Hugging_Face/huggingface Transformers PEFT LoRA SmolVLM CUDA/nvidia Kaggle/kaggle',
'FastAPI/fastapi Pydantic/pydantic SQLite/sqlite NumPy/numpy Pillow Rasterio GDAL QGIS_ignore PROJ',
'Pytest/pytest Playwright Oxlint PowerShell Git/git GitHub/github Vercel/vercel Cloudflare/cloudflare']
const svg=(body,w,h)=>'<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'">'+body+'</svg>'
let full='',mobile=''
groups.forEach((group,i)=>{
let row='';group.replace(' QGIS_ignore','').split(' ').forEach((entry,j)=>{
let [label,slug]=entry.split('/'),icon=slug&&Object.values(lib).find(x=>x.slug===slug);if(icon)count++
let tile='<g transform="translate('+j*142+' 0)"><rect width="138" height="39" rx="7" fill="#112c47"/>'+(icon?'<path transform="translate(9 9) scale(.87)" fill="#6ce3fa" d="'+icon.path+'"/>':'')+'<text x="'+(icon?82:69)+'" y="25" fill="#fff" font-size="'+(label.length>10?14:16)+'" font-family="Arial,sans-serif" font-weight="bold" text-anchor="middle">'+label.replace('_',' ')+'</text></g>'
row+=tile;mobile+=tile.replace('translate('+j*142+' 0)','translate('+(j%4)*142+' '+(i*88+(j>=4?44:0))+')')
})
full+='<g transform="translate(0 '+i*44+')">'+row+'</g>'
})
fs.writeFileSync('docs/readme/diagrams/stack.svg',svg(full,1136,173))
fs.writeFileSync('docs/readme/diagrams/mobile-stack.svg',svg(mobile,568,349))
for (const name of ['react','fastapi','pytorch','huggingface','numpy','sqlite','pytest','vercel','git','kaggle']) {
 const icon=Object.values(lib).find(x=>x.slug===name)
 fs.writeFileSync('docs/readme/diagrams/'+name+'.svg', svg('<rect width="32" height="32" rx="6" fill="#112c47"/><path transform="translate(4 4)" fill="#6ce3fa" d="'+icon.path+'"/>',32,32))
}
console.log('icons',count)
let status=''
;['5 trained models','Local CPU + CUDA','Research prototype','Remote demo offline'].forEach((t,i)=>{status+='<rect x="'+i*204+'" width="197" height="36" rx="18" fill="'+(i>1?'#734312':'#075b56')+'"/><text x="'+(i*204+98)+'" y="24" fill="white" font-family="Arial" font-size="17" text-anchor="middle">'+t+'</text>'})
fs.writeFileSync('docs/readme/diagrams/status.svg',svg(status,816,36))
