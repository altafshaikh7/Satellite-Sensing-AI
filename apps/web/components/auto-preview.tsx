'use client';
import {useEffect,useState} from 'react';
import {useSession} from './session';
export function AutoPreview({id,label}:{id:string;label:string}){
 const {api}=useSession(),[url,setUrl]=useState(''),[error,setError]=useState(''),[attempt,setAttempt]=useState(0);
 useEffect(()=>{const controller=new AbortController();let object='';setUrl('');setError('');
 api('/images/'+id+'/preview',{signal:controller.signal}).then(r=>r.blob()).then(blob=>{if(!controller.signal.aborted){object=URL.createObjectURL(blob);setUrl(object)}}).catch(e=>{if(!controller.signal.aborted)setError(e.message)});
 return()=>{controller.abort();if(object)URL.revokeObjectURL(object)};
 },[id,api,attempt]);
 return <div className="analysis-preview">{url?<img alt={label+' preview'} src={url}/>:error?<div role="alert"><p>Preview could not be generated. {error}</p><button className="secondary" onClick={()=>setAttempt(v=>v+1)}>Retry preview</button></div>:<p role="status">Preparing preview…</p>}</div>;
}
