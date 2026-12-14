export type Band={index:number;description:string|null;dtype:string;nodata:number|null;scale:number;offset:number;tags:Record<string,string>};
export type Asset={image_id:string;display_name?:string;sha256:string;file_bytes:number;staged_at:string;original_filename_untrusted:string;file_metadata:{width:number;height:number;count:number;modality:string|null;crs:string|null;resolution:number[];transform:number[];bounds:number[];acquisition_date:string|null;bands:Band[];tags:Record<string,string>}};
export type Capability={model_id:string;version:string;tasks:string[];available:boolean;artifacts:string;reasons:string[]};
export type History={analysis_id:string;created_at:number;image_ids:string[];tasks:string[];states:string[]};
export type HistoryPage={items:History[];total:number;offset:number;limit:number};
export type Plan={plan_id:string;status:string;error:string|null;steps:{task:string;job?:{inference?:{model_id:string;model_version:string}};error:{code:string;message:string}|null}[]};
export type Result={assessments?:(string|null)[];analysis_id:string;plan:Plan;steps:{job:{lifecycle:string;attempts:string[]};result:{success:boolean;validation:Record<string,unknown>;prediction:Record<string,unknown>|null;error:{code:string;message:string}|null;outputs:{sha256:string;file_bytes:number}[]}|null}[]};
export const date=(value:string|number)=>new Date(typeof value==='number'?value*1000:value).toLocaleString();
export const bytes=(value:number)=>`${(value/1024/1024).toFixed(2)} MiB`;
