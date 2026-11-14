'use client';
import {useEffect,useState} from 'react';
import {useSession} from './session';
export function PageHeader({title,description}:{title:string;description:string}){return <section className="page-heading"><div className="eyebrow">SATQUERY / EARTH OBSERVATION</div><h1>{title}</h1><p>{description}</p></section>}
export function JsonDetails({value,label='Technical record'}:{value:unknown;label?:string}){return <details><summary>{label}</summary><pre>{JSON.stringify(value,null,2)}</pre></details>}
export function Empty({children}:{children:React.ReactNode}){return <div className="empty">{children}</div>}
export function useResource<T>(path:string){const {api,connected}=useSession(),[data,setData]=useState<T|null>(null),[error,setError]=useState(''),[version,setVersion]=useState(0);useEffect(()=>{setData(null);setError('');if(!connected)return;const c=new AbortController();api(path,{signal:c.signal}).then(r=>r.json()).then(v=>{if(!c.signal.aborted)setData(v)}).catch(e=>{if(!c.signal.aborted)setError(e.message)});return()=>c.abort()},[api,connected,path,version]);return {data,error,reload:()=>setVersion(v=>v+1)}}
export function ResourceState({error,loading}:{error:string;loading:boolean}){const {connected}=useSession();return error?<div role="alert" className="error">{error}</div>:!connected?<Empty>Connect your local session above to retrieve authorized data.</Empty>:loading?<p role="status">Loading workspace records…</p>:null}
