'use client';
import {useState} from 'react';
import {JsonDetails} from './ui';
type BandStats={band:number;name:string|null;valid_pixels:number;invalid_pixels:number;valid_percent:number;min:number|null;max:number|null;mean:number|null;population_std:number|null;histogram_counts:number[];histogram_edges:number[]};
export function ScientificSummary({value}:{value:Record<string,unknown>}){if(value.operation==='statistics'&&Array.isArray(value.bands)){return <><p>Raw stored samples · scale/offset not applied. Histograms describe pixel values, not land-cover classes.</p>{(value.bands as BandStats[]).map(b=><section key={b.band}><h3>Band {b.band} · {b.name||'Unnamed'}</h3><dl className="metric-grid">{[['Valid pixels',b.valid_pixels],['Excluded pixels',b.invalid_pixels],['Mean',b.mean],['Population deviation',b.population_std],['Minimum',b.min],['Maximum',b.max]].map(([k,v])=><div key={String(k)}><dt>{k}</dt><dd>{v===null?'Unavailable':typeof v==='number'?v.toLocaleString(undefined,{maximumFractionDigits:5}):v}</dd></div>)}</dl><div className="histogram" role="img" aria-label={`16-bin raw-sample histogram for band ${b.band}; exact counts in table below`}>{b.histogram_counts.map((count,i)=><div key={i} style={{height:`${100*count/Math.max(1,...b.histogram_counts)}%`}} title={`${b.histogram_edges[i]} to ${b.histogram_edges[i+1]}: ${count}`}/>)}</div><details><summary>Histogram values</summary><div className="table-scroll"><table><thead><tr><th>Lower edge</th><th>Upper edge</th><th>Count</th></tr></thead><tbody>{b.histogram_counts.map((count,i)=><tr key={i}><td>{b.histogram_edges[i]}</td><td>{b.histogram_edges[i+1]}</td><td>{count}</td></tr>)}</tbody></table></div></details></section>)}</>}
if(value.kind==='deterministic_spectral')return <SpectralResult value={value}/>;
if(['ndvi','ndwi'].includes(String(value.operation)))return <><h3>{String(value.operation).toUpperCase()} · reflectance index</h3><p>{String(value.formula)}</p><dl className="metric-grid">{['mean','min','max','valid_pixels','excluded_pixels'].map(k=><div key={k}><dt>{k.replaceAll('_',' ')}</dt><dd>{value[k]===null?'Unavailable':String(value[k])}</dd></div>)}</dl><p>An index summary is not a vegetation/water classification, area estimate or model prediction.</p><JsonDetails value={value} label="Calibration, exclusions and assumptions"/></>;
return <pre>{JSON.stringify(value,null,2)}</pre>}

function SpectralResult({value}:{value:Record<string,unknown>}) {
 const [opacity,setOpacity]=useState(100);
 const {background_png, png_base64, ...record}=value;
 const name=String(value.operation).replaceAll('_',' ').toUpperCase();
 const edges=value.histogram_edges as number[];
 const fmt=(v:unknown):string=>Array.isArray(v)?v.map(fmt).join(' / '):typeof v==='number'?v.toLocaleString(undefined,{maximumFractionDigits:5}):'Unavailable';
 return <>
  <h3>{name} · deterministic spectral measurement</h3>
  <p>{String(value.formula)}</p>
  <figure style={{margin:0,maxWidth:420}}>
   <div style={{position:'relative'}}>
    {typeof background_png==='string'&&<img alt="First-date true color" style={{position:'absolute',width:'100%',inset:0}} src={'data:image/png;base64,'+background_png}/>}
    <img alt={name+' spatial preview'} style={{position:'relative',display:'block',width:'100%',opacity:opacity/100}} src={'data:image/png;base64,'+String(png_base64)}/>
   </div>
   <figcaption>{String(value.legend)} Preview sampled on the input grid.</figcaption>
   {typeof background_png==='string'&&<label>Index opacity over first-date RGB ({opacity}%)
    <input type="range" min={0} max={100} value={opacity} onChange={e=>setOpacity(Number(e.target.value))}/>
   </label>}
  </figure>
  <dl className="metric-grid">{['valid_pixels','excluded_pixels','min','mean','max',...(value.threshold==null?[]:['threshold','above_pixels','above_percent'])].map(k=>
   <div key={k}><dt>{k.replaceAll('_',' ')}</dt><dd>{fmt(value[k])}</dd></div>)}</dl>
  {(value.histogram_counts as number[][]).map((counts,c)=><section key={c}>
   <h4>Channel {c+1} · valid pixels</h4>
   <div className="histogram" role="img" aria-label="Histogram, counts in details">{counts.map((count,i)=>
    <div key={i} style={{height:100*count/Math.max(...counts,1)+'%'}} title={edges[i]+' to '+edges[i+1]+': '+count}/>)}</div>
   <details><summary>Histogram values</summary>
    {counts.map((count,i)=><p key={i}>{edges[i]} to {edges[i+1]} · {count}</p>)}
    Outside range · {(value.outside_histogram as number[])[c]}
   </details>
  </section>)}
  {(value.limitations as string[]).map(note=><p key={note}>{note}</p>)}
  <JsonDetails value={record} label="Calibration, exclusions and assumptions"/>
 </>
}
