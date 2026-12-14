'use client';
import {useEffect,useRef,useState} from 'react';
import Link from 'next/link';
import {useSession,download} from '../components/session';
import {FileDropzone} from '../components/upload';
import {AutoPreview} from '../components/auto-preview';
import {Dialog} from '../components/dialog';
import {PageHeader,JsonDetails} from '../components/ui';
import {MetadataPanel} from './workspace';
import {ChangeResult} from '../components/change-result';
import {AnalysisResult} from '../components/results';
import type {Asset,Plan,Result} from '../lib/types';
import './analysis.css';

export const MODULES={
 optical:{title:'Optical Analysis',model:'Optical V4',modelId:'satquery_optical_v4',task:'vqa',slots:['Satellite image'],modalities:['optical'],action:'Analyze Image',prompt:'Is there vegetation in this satellite image?'},
 'change-vqa':{title:'Change VQA (CDVQA)',model:'CDVQA V1',modelId:'satquery_cdvqa_v1',task:'change_vqa',slots:['BEFORE image','AFTER image'],modalities:['optical','optical'],action:'Analyze Changes',prompt:'What changed between these two images?'},
 'change-detection':{title:'Change Detection',model:'CD-V1',modelId:'satquery-cd-v1',task:'change_detection',slots:['BEFORE image','AFTER image'],modalities:['optical','optical'],action:'Analyze Changes',prompt:'Describe the change analysis you need.'},
 sar:{title:'SAR Analysis',model:'SAR-V1',modelId:'satquery-sar-v1',task:'sar_interpretation',slots:['SAR image'],modalities:['sar'],action:'Analyze SAR Image',prompt:'What is the primary scene category in this SAR image?'},
 fusion:{title:'Optical–SAR Fusion',model:'Optical–SAR Fusion V1',modelId:'satquery-fusion-v1',task:'optical_sar',slots:['Optical image','SAR image'],modalities:['optical','sar'],action:'Analyze Fusion',prompt:'What would you like to learn from both sensors?'}
} as const;
type Module=keyof typeof MODULES;
const examples={
 binary:'Is forest present in this scene?',
 mcq:'Which land cover is most prominent? A. Forest B. Water C. Urban area D. Agricultural land',
 diagnostic:'Compare optical green intensity and encoded SAR VV intensity.',
 caption:'Describe the mapped land cover in this scene.',
 official_caption:'Describe the land cover using both images.'
};
const filename=(a:Asset)=>a.display_name||a.original_filename_untrusted;
function friendly(message:string){return message.replace(/^[A-Z_]+\s*[—:]\s*/,'')}

export default function Analysis({module}:{module:Module}){
 const config=MODULES[module],s=useSession(),segmentation=module==='change-detection';
 const [ids,setIds]=useState<string[]>(()=>config.slots.map(()=>'')),[question,setQuestion]=useState(''),[chooser,setChooser]=useState<number|null>(null),[search,setSearch]=useState('');
 const [plan,setPlan]=useState<Plan|null>(null),[trace,setTrace]=useState<Result|null>(null),[error,setError]=useState(''),[status,setStatus]=useState(''),[running,setRunning]=useState(false),[analysisId,setAnalysisId]=useState(''),[toolIndex,setToolIndex]=useState(0);
 const [recovery,setRecovery]=useState<{planId:string;analysisId?:string}|null>(null);
 const fusion=module==='fusion';
 const [task,setTask]=useState<keyof typeof examples>('binary'),[encoded,setEncoded]=useState(false),[aligned,setAligned]=useState(false);
 const frozen=running||!!recovery;
 const gate=useRef(false),mounted=useRef(true),requestVersion=useRef(0),initial=useRef(false);
 useEffect(()=>{mounted.current=true;return()=>{mounted.current=false;requestVersion.current++}},[]);
 useEffect(()=>{if(s.connected&&!initial.current){initial.current=true;const id=new URLSearchParams(window.location.search).get('image');if(id&&s.assets.some(a=>a.image_id===id)){const slot=module==='fusion'&&s.assets.find(a=>a.image_id===id)?.file_metadata.modality==='sar'?1:0;setIds(old=>old.map((v,i)=>i===slot?id:v))}}},[s.connected,s.assets]);
 useEffect(()=>{setIds(old=>old.map(id=>s.assets.some(a=>a.image_id===id)?id:''))},[s.assets]);
 const sources=ids.map(id=>s.assets.find(a=>a.image_id===id));
 const sar=module==='sar'?sources[0]?.file_metadata:undefined;
 const available=!!config.modelId&&s.capabilities.some(c=>c.available&&c.model_id===config.modelId&&c.tasks.includes(config.task));
 const mismatch=sources.some((a,i)=>a?.file_metadata.modality&&(config.modalities[i]==='sar'?a.file_metadata.modality!=='sar':a.file_metadata.modality==='sar'));
 const pair=ids.every(Boolean)&&new Set(ids).size===ids.length&&!mismatch;
 const plain=fusion&&pair&&sources.every(a=>a&&!a.file_metadata.crs);
 const valid=pair&&(!fusion||(encoded&&(!plain||aligned)));
 function reset(){requestVersion.current++;setTrace(null);setPlan(null);setError('');setStatus('');setAnalysisId('')}
 useEffect(()=>{reset();setRecovery(null);setRunning(false)},[s.epoch]);
 function choose(index:number,id:string){reset();setEncoded(false);setAligned(false);setIds(old=>old.map((v,i)=>i===index?id:v));setChooser(null)}
 useEffect(()=>{if(!analysisId||!running)return;const c=new AbortController(),version=requestVersion.current;
 const timer=setInterval(()=>{s.api('/analyses/'+analysisId,{signal:c.signal}).then(r=>r.json()).then(value=>{if(!c.signal.aborted&&mounted.current&&version===requestVersion.current)setStatus(value.steps.map((step:Result['steps'][number])=>step.job.lifecycle).join(', '))}).catch(()=>{})},1500);
 return()=>{clearInterval(timer);c.abort()};},[analysisId,running,s.api]);
 async function execute(operation?:string){
  if(gate.current||recovery||s.busy||(!operation&&(!available||!valid||(!segmentation&&!question.trim()))))return;
  gate.current=true;reset();const version=requestVersion.current;setRunning(true);setStatus('Checking inputs and model readiness…');
  try{
   const payload=operation?{operation,image_ids:operation==='align'?ids:[ids[toolIndex]],...(operation==='align'?{workflow:module==='fusion'?'optical_sar':'bitemporal'}:{})}:{task:config.task,image_ids:ids,question:segmentation?null:question,answer_kind:'free_text',...(fusion?{fusion_task:task,encoded_order_confirmed:encoded,prealigned:aligned}:{})};
   const p:Plan=await(await s.api(operation?'/operations/plan':'/plans',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)})).json();
   if(!mounted.current||version!==requestVersion.current)return;
   setPlan(p);
   if(p.status!=='ready')throw new Error(p.steps.find(step=>step.error)?.error?.message||p.error||'The selected inputs cannot be analyzed together.');
   if(!operation&&(p.steps.length!==1||p.steps[0].job?.inference?.model_id!==config.modelId))throw new Error('The approved plan selected a different model. Analysis was not submitted.');
   // User's Analyze click authorizes this bounded plan. Backend registration,
   // input hashes, capability checks and signed job admission remain unchanged.
   const recoverable={planId:p.plan_id};setRecovery(recoverable);
   await finish(recoverable,version);
  }catch(e){if(mounted.current&&version===requestVersion.current)setError(e instanceof Error?friendly(e.message):'Analysis could not be completed.');}
  finally{gate.current=false;if(mounted.current)setRunning(false)}
 }
 async function finish(pending:{planId:string;analysisId?:string},version:number){
  let identity=pending.analysisId;
  if(!identity){const submitted=await(await s.api('/plans/'+pending.planId+'/submit',{method:'POST'})).json();identity=submitted.analysis_id as string;setRecovery({...pending,analysisId:identity})}
  if(!mounted.current||version!==requestVersion.current)return;
  setAnalysisId(identity);setStatus('Queued for processing…');
  let result:Result=await(await s.api('/analyses/'+identity)).json();
  if(result.steps.some(step=>step.job.lifecycle==='active')){setStatus('Analysis is still running. Refresh this result to retrieve it.');return}
  if(result.steps.some(step=>step.job.lifecycle==='queued'))result=await(await s.api('/analyses/'+identity+'/run',{method:'POST'})).json();
  if(!mounted.current||version!==requestVersion.current)return;
  setTrace(result);const failure=result.steps.find(step=>step.result?.error);
  if(failure)setError(failure.result!.error!.message);
  setStatus(result.steps.map(step=>step.job.lifecycle).join(', '));
  if(result.steps.every(step=>!['queued','active'].includes(step.job.lifecycle)))setRecovery(null);
 }
 async function resume(){if(!recovery||gate.current)return;gate.current=true;setRunning(true);setError('');try{await finish(recovery,requestVersion.current)}catch(e){setError(e instanceof Error?friendly(e.message):'Result unavailable. Try again.')}finally{gate.current=false;if(mounted.current)setRunning(false)}}
 const prediction=trace?.steps[0]?.result?.prediction;
 const environment=(prediction?.provenance as {execution_environment?:Record<string,string>}|undefined)?.execution_environment;
 const answer=segmentation?undefined:prediction?.prediction as {answer?:string}|undefined;
 const displayQuestion=typeof prediction?.question==='string'?prediction.question:question;
 const existing=s.assets.filter(a=>!ids.includes(a.image_id)&&filename(a).toLowerCase().includes(search.toLowerCase()));
 return <div className="focused-analysis"><PageHeader title={config.title} description={segmentation?"Choose an aligned optical RGB pair and inspect predicted change.":"Choose your imagery, ask a question and inspect the result."}/>
 <div className="analysis-model-row"><label>Selected model<select aria-label="Select analysis model" value={module} disabled={frozen||s.busy} onChange={e=>window.location.assign('/analysis/'+e.target.value+'/')}>{Object.entries(MODULES).map(([id,v])=><option key={id} value={id}>{v.title}</option>)}</select></label><div><strong>{config.model}</strong><p>{available?'Available · local inference':s.starting?'Checking model readiness…':'AI model unavailable'}</p></div><Link href="/">All analysis models</Link></div>
 {!available&&<p className="notice">No approved AI specialist is available for this module. You can upload and inspect imagery, and use the scientific tools below. No AI answer will be generated.</p>}
 <div className={'analysis-images '+(ids.length===2?'paired':'')}>
 {config.slots.map((label,i)=><section className="panel image-slot" key={label} aria-label={label}><h2>{label}</h2>{sources[i]?<><div className="section-title"><strong className="file-label">{filename(sources[i]!)}</strong><button className="secondary" disabled={frozen||s.busy} onClick={()=>choose(i,'')}>Remove selection</button></div><AutoPreview key={ids[i]} id={ids[i]} label={label}/><small>{sources[i]!.file_metadata.width} × {sources[i]!.file_metadata.height} · {sources[i]!.file_metadata.acquisition_date||'Acquisition date unknown'}</small></>:<FileDropzone disabled={frozen} label={'Upload '+label} onUploaded={asset=>choose(i,asset.image_id)}/>}
 <div className="actions"><button className="secondary" disabled={!s.connected||frozen||s.busy} onClick={()=>{setSearch('');setChooser(i)}}>{sources[i]?'Replace with Existing Image':'Choose Existing Image'}</button>{sources[i]&&<details><summary>Upload replacement</summary><FileDropzone disabled={frozen} label={'Replace '+label} onUploaded={asset=>choose(i,asset.image_id)}/></details>}</div></section>)}
 </div>
 {mismatch&&<p role="alert" className="error">The selected image modality does not match its input slot. Choose the required optical or SAR image.</p>}
 {sar&&<p>File metadata: {sar.tags.PLATFORM||'Unknown sensor'} / {sar.tags.PRODUCT||'Unknown product'} / {sar.tags.RADIOMETRIC_UNIT||'Unknown unit'} / {sar.bands.slice(0,2).map(b=>b.description||b.tags.POLARIZATION||b.tags.BAND_NAME||'Unidentified band').join(', ')}</p>}
 {module==='sar'&&<p className="notice">SAR-V1 requires one 64 x 64 Sentinel-1 TIFF, float32 VV then VH in calibrated dB. Tags required: MODALITY=sar, PLATFORM=Sentinel-1, PRODUCT=EuroSAT-SAR or S1_GRD_LC, RADIOMETRIC_UNIT=dB. Preview is for inspection only. Ask about the scene category. Free-form answers may be unreliable. Do not use this model to identify coordinates, measure area or confirm water presence.</p>}
 {fusion&&available&&<section className="panel analysis-question">
 <p className="notice">Experimental research prototype. Use two encoded 120 × 120 uint8 TIFFs only. Raw data and NoData are unsupported. Matching grids do not establish physical registration. Fusion superiority and caption accuracy are unverified.</p>
 <label>Query type<select disabled={frozen} value={task} onChange={e=>{reset();setTask(e.target.value as keyof typeof examples);setQuestion('')}}>{Object.keys(examples).map(t=><option key={t} value={t}>{t.replace('_',' ')}</option>)}</select></label>
 <label><input type="checkbox" disabled={!pair||frozen} checked={encoded} onChange={e=>{reset();setEncoded(e.target.checked)}}/> I confirm encoded optical B04/B03/B02 and SAR VV/VH order. Optional SAR band 3 must be the floored mean.</label>
 {plain&&<label><input type="checkbox" disabled={frozen} checked={aligned} onChange={e=>{reset();setAligned(e.target.checked)}}/> I confirm these plain TIFFs are already aligned.</label>}
 <button className="secondary" disabled={frozen} onClick={()=>{reset();setQuestion(examples[task])}}>Use example question</button></section>}
 <section className="panel analysis-question"><h2>{segmentation?'Analyze aligned imagery':ids.length===1?'Ask a question about this image':'Ask about both images'}</h2>{!segmentation&&<><label htmlFor="analysis-question">{available?'Your question':'Analysis request'}</label><textarea id="analysis-question" value={question} placeholder={fusion?examples[task]:config.prompt} disabled={frozen||s.busy} maxLength={fusion?1500:4096} onChange={e=>{reset();setQuestion(e.target.value)}}/></>}{segmentation&&<p>Two native 512 to 896 pixels per axis, uint8 optical RGB images with matching grids and ordered acquisition dates are required. No question is needed.</p>}
 <div className="actions"><button className="primary-analyze" disabled={!s.connected||!available||!valid||(!segmentation&&!question.trim())||frozen||s.busy} onClick={()=>void execute()}>{running?'Analyzing…':config.action}</button>{frozen&&analysisId&&<button className="secondary" onClick={()=>{void s.api('/analyses/'+analysisId+'/cancel',{method:'POST'}).then(()=>setStatus('Cancellation requested; waiting for worker acknowledgement…')).catch(e=>setError(friendly(e.message)))}}>Cancel analysis</button>}</div>
 {recovery&&!running&&<button className="secondary" onClick={()=>void resume()}>Resume / refresh existing analysis</button>}{status&&<p role="status" aria-live="polite">{status}</p>}{error&&<div role="alert" className="error">{friendly(error)}</div>}
 </section>
 <section className="panel analysis-answer" aria-label="Analysis result"><h2>{answer?'AI answer':'Your result'}</h2>{segmentation&&trace&&prediction?<ChangeResult trace={trace}/>:answer?<div data-testid="model-answer"><p><strong>Your question:</strong> {displayQuestion}</p><p className="model-answer">{answer.answer}</p>{trace?.assessments?.[0]&&<p>Evidence review · {trace.assessments[0]}</p>}<p><strong>{config.model}</strong> · Answer for the {ids.length===1?'image':'ordered images'} above</p>{environment&&<p>{environment.checkpoint} / {environment.device} {environment.generation_seconds&&Number(environment.generation_seconds).toFixed(2)+' s generation'}</p>}{fusion&&environment&&<p>{environment.task} · {environment.alignment} · {Number(environment.processing_seconds).toFixed(2)} s processing {environment.fallback}</p>}<p className="notice">Research model output. {module==='change-vqa'?'False changes can occur even on identical images. ':''} Location, season, climate, area and change claims may be wrong; no calibrated confidence, verified masks or spatial annotations are produced.</p></div>:<p>{running?'Your result will appear here when processing finishes.':trace?.steps.some(step=>step.result?.success)?'Scientific processing completed. Open Advanced Details below to inspect the measured outputs and metadata.':!available?'AI analysis is unavailable. Scientific tools remain available in Advanced Details.':segmentation?'Select both images and click Analyze Changes to view the prediction.':'Select the required imagery and submit a question to view its answer here.'}</p>}{trace&&<button className="secondary" onClick={()=>s.action(async()=>download(await s.api('/analyses/'+trace.analysis_id+'/report'),'satquery-analysis.json'))}>Download report</button>}</section>
 <details className="panel analysis-advanced"><summary>Advanced Details & Scientific Tools</summary><p>Previews are display images, not calibrated measurements. Temporal inference requires ordered dates. Fusion needs encoded, co-registered inputs.</p>
 <div className="actions"><label>Tool input<select value={toolIndex} onChange={e=>setToolIndex(Number(e.target.value))}>{config.slots.map((slot,i)=><option key={slot} value={i}>{slot}</option>)}</select></label>{['inspect','statistics','ndvi','ndwi'].map(op=><button className="secondary" key={op} disabled={!ids[toolIndex]||frozen||s.busy} onClick={()=>void execute(op)}>Run {op}</button>)}{ids.length===2&&<button className="secondary" disabled={!pair||frozen||s.busy} onClick={()=>void execute('align')}>Align grids</button>}</div><p>NDVI/NDWI require identified bands and verified surface-reflectance calibration; incompatible data is rejected.</p><Link href="/workspace">Open expert workspace</Link>
 {sources.filter((a):a is Asset=>!!a).map(a=><MetadataPanel key={a.image_id} asset={a}/>)}{plan&&<JsonDetails label="Plan and validation details" value={plan}/>} {trace&&<AnalysisResult trace={trace} compactAnswer/>}</details>
 {chooser!==null&&<Dialog title={'Choose Existing Image — '+config.slots[chooser]} onClose={()=>setChooser(null)}><label>Search images<input autoFocus type="search" value={search} onChange={e=>setSearch(e.target.value)}/></label><div className="existing-image-list">{existing.map(a=><button className="secondary" key={a.image_id} onClick={()=>choose(chooser,a.image_id)}><strong>{filename(a)}</strong><span>{a.file_metadata.modality||'Unknown modality'} · {a.file_metadata.width} × {a.file_metadata.height}</span></button>)}{!existing.length&&<p>No other matching uploads. Upload a TIFF in this slot.</p>}</div></Dialog>}
 </div>;
}
