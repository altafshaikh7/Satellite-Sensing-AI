'use client';
import {useEffect,useState} from 'react';
import {useSession,download} from './session';
import type {Result} from '../lib/types';

export function ChangeResult({trace,index=0}:{trace:Result;index?:number}){
 const s=useSession(),result=trace.steps[index]?.result;
 const [images,setImages]=useState<string[]>([]),[error,setError]=useState(''),[view,setView]=useState('overlay'),[zoom,setZoom]=useState(1);
 const grid=(result?.prediction?.provenance as {preprocessing?:{crs:string;resolution:number[];acquisition_date:string}[]})?.preprocessing;
 const stats=result?.validation.statistics as {changed_pixels:number;unchanged_pixels:number;valid_pixels:number;invalid_pixels:number;changed_percentage:number;width:number;height:number;threshold:number}|undefined;
 useEffect(()=>{const abort=new AbortController(),urls:string[]=[];setImages([]);setError('');
 (async()=>{try{for(const artifact of [1,2]){const response=await s.api(`/analyses/${trace.analysis_id}/artifacts/${index}/${artifact}`,{signal:abort.signal});const blob=await response.blob();if(abort.signal.aborted)return;urls.push(URL.createObjectURL(blob))}if(!abort.signal.aborted)setImages([...urls])}catch(e){if(!abort.signal.aborted)setError(e instanceof Error?e.message:'Prediction images unavailable.')}})();
 return()=>{abort.abort();urls.forEach(url=>URL.revokeObjectURL(url))};},[trace.analysis_id,index,s.api,s.epoch]);
 if(!stats)return null;
 return <div data-testid="change-result"><h3>CD-V1 predicted binary change</h3>
 <p>{(result?.prediction?.provenance as {execution_environment?:{device?:string}})?.execution_environment?.device} / Native {stats.width} × {stats.height} · threshold {stats.threshold} · {Number(result?.validation.inference_seconds).toFixed(3)} seconds inference</p>
 {grid?.length===2&&<details><summary>Acquisition dates and analysis grid</summary><p>{grid[0].acquisition_date} → {grid[1].acquisition_date}</p><p style={{overflowWrap:'anywhere'}}>{grid[0].crs} · {grid[0].resolution.join(' × ')} CRS units per pixel</p></details>}
 <dl><dt>Predicted changed</dt><dd>{stats.changed_pixels.toLocaleString()} pixels ({stats.changed_percentage.toFixed(2)}%)</dd><dt>Predicted unchanged</dt><dd>{stats.unchanged_pixels.toLocaleString()} pixels</dd><dt>Valid analyzed pixels</dt><dd>{stats.valid_pixels.toLocaleString()}</dd><dt>Excluded invalid pixels</dt><dd>{stats.invalid_pixels.toLocaleString()}</dd></dl>
 <div className="actions"><label>Prediction view<select value={view} onChange={e=>setView(e.target.value)}><option value="overlay">Overlay on AFTER image</option><option value="mask">Binary mask</option></select></label><label>Image zoom<input type="range" min="1" max="3" step="0.25" value={zoom} onChange={e=>setZoom(Number(e.target.value))}/></label></div>
 {error&&<p role="alert" className="error">{error}</p>}{!images.length&&!error&&<p role="status">Loading verified prediction artifacts…</p>}
 {images.length===2&&<div style={{overflow:'auto',maxHeight:600,background:'#ddd',maxWidth:'100%'}}><img src={images[view==='mask'?0:1]} alt={view==='mask'?'CD-V1 predicted change mask':'CD-V1 change overlay on AFTER image'} style={{display:'block',width:`${zoom*100}%`,maxWidth:'none',imageRendering:'pixelated'}}/></div>}
 <p>Orange: predicted change. Black in mask: predicted unchanged. Transparent: invalid/excluded. The overlay blends orange at 50% with the AFTER image.</p>
 <p className="notice">Research prediction, not ground truth. Changed percentage is not confidence or accuracy. No physical area is inferred. External geographic validation and SECOND permissions remain unresolved.</p>
 <div className="actions">{['Georeferenced mask TIFF','Binary mask PNG','Change overlay PNG'].map((label,i)=><button className="secondary" key={label} onClick={()=>s.action(async()=>download(await s.api(`/analyses/${trace.analysis_id}/artifacts/${index}/${i}`),['change-mask.tif','change-mask.png','change-overlay.png'][i]))}>Download {label}</button>)}</div>
 </div>;
}
