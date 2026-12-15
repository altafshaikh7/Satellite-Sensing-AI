'use client';
import {createContext,useContext,useState,useRef,useCallback,useEffect} from 'react';
import {requestError} from '../lib/errors';
import type {Asset,Capability} from '../lib/types';
type Session={token:string;setToken:(s:string)=>void;connected:boolean;busy:boolean;error:string;assets:Asset[];capabilities:Capability[];api:(path:string,init?:RequestInit)=>Promise<Response>;action:(fn:()=>Promise<void>)=>Promise<void>;refresh:()=>Promise<void>;acceptUpload:(asset:Asset)=>void;connect:()=>Promise<void>;disconnect:()=>Promise<void>;epoch:number;uploadLimit:number|null;localSession:boolean;starting:boolean};
const Context=createContext<Session|null>(null);
export function SessionProvider({children}:{children:React.ReactNode}){
 const [token,updateToken]=useState(''),[connected,setConnected]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState(''),[localSession,setLocal]=useState(false),[starting,setStarting]=useState(true),[uploadLimit,setLimit]=useState<number|null>(null);
 const [assets,setAssets]=useState<Asset[]>([]),[capabilities,setCapabilities]=useState<Capability[]>([]),[epoch,setEpoch]=useState(0);
 const pending=useRef(0),generation=useRef(0),started=useRef(false),controllers=useRef(new Set<AbortController>());
 const api=useCallback(async(path:string,init:RequestInit={})=>{const c=new AbortController(),g=generation.current;controllers.current.add(c);const abort=()=>c.abort();init.signal?.addEventListener('abort',abort,{once:true});if(init.signal?.aborted)c.abort();try{let response=await fetch('/api'+path,{...init,credentials:'same-origin',signal:c.signal,headers:{'X-SatQuery-Request':'1',...(token?{Authorization:'Bearer '+token}:{}),...init.headers}});
  if(response.status===202 && /^\/analyses\/[0-9a-f]{32}\/run$/.test(path)){
   // A queued cloud request may outlive its HTTP connection. Never replay POST.
   const until=Date.now()+15*60*1000;
   while(response.status===202){
    if(Date.now()>=until)throw new Error('Processing continues. Check analysis history before retrying.');
    await new Promise(resolve=>setTimeout(resolve,2000));
    response=await fetch('/api'+path,{signal:c.signal,credentials:'same-origin',cache:'no-store',headers:{'X-SatQuery-Request':'1',...(token?{Authorization:'Bearer '+token}:{})}});
   }
  }
  if(g!==generation.current)throw new DOMException('Session changed','AbortError');if(!response.ok){const body=await response.json().catch(()=>({}));if(response.status===401){setConnected(false);setAssets([]);setCapabilities([]);setLimit(null);setEpoch(e=>e+1);}throw new Error(requestError(body,response.status))}return response}finally{controllers.current.delete(c);init.signal?.removeEventListener('abort',abort)}},[token]);
 const clear=()=>{generation.current++;controllers.current.forEach(c=>c.abort());setConnected(false);setLocal(false);setAssets([]);setCapabilities([]);setLimit(null);setError('');setEpoch(e=>e+1)};
 const setToken=(value:string)=>{if(pending.current)return;clear();updateToken(value)};
 const action=async(fn:()=>Promise<void>)=>{pending.current++;setBusy(true);setError('');try{await fn()}catch(e){if(!(e instanceof DOMException&&e.name==='AbortError'))setError(e instanceof Error?e.message:'Request failed')}finally{pending.current--;setBusy(pending.current>0)}};
 // A 201 already carries the authenticated manifest. Avoid re-reading the entire
 // library and re-hashing all five model bundles on every individual upload.
 const sessionGeneration=generation.current;
 const acceptUpload=(asset:Asset)=>{
  if(sessionGeneration!==generation.current)throw new DOMException('Session changed','AbortError');
  if(!asset?.image_id||!asset.file_metadata||!asset.sha256)throw new Error('Incomplete upload response');
  setAssets(previous=>[asset,...previous.filter(item=>item.image_id!==asset.image_id)]);
 };
 const refresh=useCallback(async()=>{const g=generation.current;const [a,c]=await Promise.all([api('/images'),api('/capabilities')]);const [av,cv]=await Promise.all([a.json(),c.json()]);if(!Array.isArray(av)||!Array.isArray(cv))throw new Error('Unexpected server response');if(g===generation.current){setAssets(av);setCapabilities(cv)}},[api]);
 const connect=async()=>{const g=generation.current;const status=await(await api('/status')).json();if(!Number.isSafeInteger(status.upload_limit_bytes)||status.upload_limit_bytes<=0)throw new Error('Upload policy unavailable');await refresh();if(g===generation.current){setLimit(status.upload_limit_bytes);setConnected(true);setLocal(!token)}};
 const disconnect=async()=>{if(localSession)await api('/session/logout',{method:'POST'});clear();updateToken('')};
 useEffect(()=>{if(started.current)return;started.current=true;
  // A relay has no launcher cookie. Only an explicit operator login can authenticate.
  if(process.env.NEXT_PUBLIC_SATQUERY_RELAY==='1'){setStarting(false);return}
  const g=generation.current;const ticket=new URLSearchParams(window.location.hash.slice(1)).get('launch');if(ticket)history.replaceState(null,'',window.location.pathname+window.location.search);(async()=>{try{if(ticket){const r=await fetch('/api/session/bootstrap',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-SatQuery-Request':'1'},body:JSON.stringify({ticket})});if(!r.ok)throw new Error('Local launch expired or unavailable. Relaunch using scripts/start-local.ps1.')}await connect()}catch(e){if(ticket&&g===generation.current)setError(e instanceof Error?e.message:'Local launch failed')}finally{setStarting(false)}})()},[]);
 useEffect(()=>()=>{controllers.current.forEach(c=>c.abort())},[]);
 return <Context.Provider value={{token,setToken,connected,busy,error,assets,capabilities,api,action,refresh,acceptUpload,connect,disconnect,epoch,uploadLimit,localSession,starting}}>{children}</Context.Provider>;
}
export function useSession(){const value=useContext(Context);if(!value)throw new Error('Session provider missing');return value}
export async function download(response:Response,name:string){const url=URL.createObjectURL(await response.blob());const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
