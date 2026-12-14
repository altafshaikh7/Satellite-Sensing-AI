'use client';
import {useState,useRef,useEffect} from 'react';
import Link from 'next/link';
import {useSession} from './session';
import {Icon} from './icon';
import {requestError} from '../lib/errors';
import type {Asset} from '../lib/types';
export function FileDropzone({guide=false,label='Upload TIFF',onUploaded,disabled=false}:{disabled?:boolean;guide?:boolean;label?:string;onUploaded?:(asset:Asset)=>void}){const s=useSession(),[progress,setProgress]=useState<number|null>(null),[uploaded,setUploaded]=useState(''),xhr=useRef<XMLHttpRequest|null>(null);useEffect(()=>()=>xhr.current?.abort(),[]);
 function upload(file:File){s.action(async()=>{if(!/\.tiff?$/i.test(file.name))throw new Error('Only TIFF/GeoTIFF uploads are supported.');if(!s.uploadLimit)throw new Error('Connect to load the server upload policy.');if(file.size>s.uploadLimit)throw new Error(`Upload limit: ${(s.uploadLimit/1024**2).toFixed(0)} MiB`);setProgress(0);setUploaded('');try{const chunk=process.env.NEXT_PUBLIC_SATQUERY_RELAY==='1'?3*1024**2:file.size;
 if(!file.size)throw new Error('Empty upload.');
 const transfer=file.size>chunk?crypto.randomUUID().replaceAll('-',''):'';
 function send(start:number):Promise<Asset>{
  return new Promise((resolve,reject)=>{
   const x=new XMLHttpRequest();xhr.current=x;
   x.open('POST','/api/images');x.timeout=125000;
   if(s.token)x.setRequestHeader('Authorization','Bearer '+s.token);
   x.setRequestHeader('X-SatQuery-Request','1');
   x.setRequestHeader('Content-Type','application/octet-stream');
   x.setRequestHeader('X-Raster-Name',encodeURIComponent(file.name));
   x.setRequestHeader('X-Raster-Extension',file.name.toLowerCase().endsWith('.tiff')?'.tiff':'.tif');
   if(transfer)x.setRequestHeader('X-SQ-Part',transfer+':'+start+':'+file.size);
   x.upload.onprogress=e=>{if(e.lengthComputable)setProgress(Math.round((start+e.loaded)/file.size*100))};
   x.onload=()=>{
    if(x.status===202 && transfer && start+chunk<file.size){resolve(send(start+chunk));return}
    if(x.status===201 && start+chunk>=file.size){
     try{resolve(JSON.parse(x.responseText))}catch{reject(new Error('Invalid upload response'))}
     return
    }
    let body;try{body=JSON.parse(x.responseText)}catch{}
    if(x.status===401)void s.api('/status').catch(()=>{});
    reject(new Error(requestError(body,x.status)))
   };
   x.onerror=()=>reject(new Error('Upload connection failed'));
   x.ontimeout=()=>reject(new Error('Upload timed out'));
   x.onabort=()=>reject(new DOMException('Upload cancelled','AbortError'));
   x.send(transfer?file.slice(start,start+chunk):file)
  })
 }
 const asset=await send(0);s.acceptUpload(asset);setUploaded(file.name);onUploaded?.(asset)}finally{setProgress(null);xhr.current=null}})}
 return <div className={'upload '+(guide?'guided-upload':'')} onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();if(!disabled&&s.connected&&!s.busy&&e.dataTransfer.files[0])upload(e.dataTransfer.files[0])}}><Icon name="upload"/><strong>Upload Satellite Image (TIFF / GeoTIFF)</strong><small>Drag & drop or choose a file{s.uploadLimit?` · up to ${(s.uploadLimit/1024**2).toFixed(0)} MiB`:''}</small><input aria-label={label} type="file" accept=".tif,.tiff" disabled={disabled||!s.connected||s.busy} onChange={e=>{if(e.target.files?.[0])upload(e.target.files[0]);e.target.value=''}}/>{progress!==null&&<><progress aria-label="Upload bytes transferred" value={progress} max={100}/><small>{progress}% transferred{progress===100?' · validating raster…':''}</small><button className="secondary" onClick={()=>xhr.current?.abort()}>Cancel upload</button></>}{uploaded&&<p role="status">{uploaded} uploaded. {!onUploaded&&<Link href="/workspace">Set parameters →</Link>}</p>}</div>
}
