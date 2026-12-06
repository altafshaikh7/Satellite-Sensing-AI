/** Only display the server's structured public explanation, never arbitrary HTML. */
export function requestError(body:unknown,status:number):string {
 const value=body as {error?:{code?:unknown;message?:unknown};detail?:unknown}|null;
 if(typeof value?.error?.code==='string')return value.error.code+(typeof value.error.message==='string'?' — '+value.error.message:'');
 if(typeof value?.detail==='string')return value.detail;
 if(status===401)return 'Session expired. Relaunch scripts/start-local.ps1 to reconnect.';
 return `Request failed (${status})`;
}
