export type Role='admin'|'manager'|'employee';
export type User={id:string;name:string;email:string;role:Role;active:boolean;organization_id:string};
export type Organization={id:string;name:string};
export type DocumentRow={id:string;name:string;size_bytes:number;visibility:string;status:string;error:string|null;processing_ms:number|null;owner_id:string;created_at:string};
export type Citation={id:string;document_id:string;document_name:string;locator:string;excerpt:string;similarity:number;number?:number;supporting_quotes?:string[]};
export type Passage=Pick<Citation,'id'|'document_id'|'document_name'|'locator'|'excerpt'>;
export type Message={id:string;role:string;content:string;citations:Citation[];feedback:boolean|null;created_at:string};
export type Conversation={id:string;title:string;created_at:string};
export type Dashboard={documents:Record<string,number>;users:number|null;questions:number};
export type Analytics={questions:number;successful_questions:number;failed_questions:number;success_rate:number|null;average_latency_ms:number|null;retrieval_ms:number|null;generation_ms:number|null;p50:number|null;p95:number|null;p99:number|null;processing_ms:number|null;api_requests:number;input_tokens:number;output_tokens:number;estimated_cost_usd:number|null;unpriced_requests:number;average_tokens_per_question:number|null;cost_by_user:{user_id:string;estimated_cost_usd:number|null;unpriced_requests:number}[];by_model:{model:string;requests:number;input_tokens:number;output_tokens:number;estimated_cost_usd:number|null}[]};
export class ApiError extends Error {constructor(message:string,public status:number){super(message)}}
export const getToken=()=>sessionStorage.getItem('knowledge_token');
export const setToken=(token:string|null)=>token?sessionStorage.setItem('knowledge_token',token):sessionStorage.removeItem('knowledge_token');
export async function api<T>(path:string,options:RequestInit={}):Promise<T>{
  const headers=new Headers(options.headers);const token=getToken();if(token)headers.set('Authorization',`Bearer ${token}`);
  if(options.body&&!(options.body instanceof FormData))headers.set('Content-Type','application/json');
  const response=await fetch(`/api${path}`,{...options,headers});
  if(!response.ok){let message=`Request failed (${response.status})`;try{const data=await response.json();if(typeof data.detail==='string')message=data.detail; if(data.errors?.length)message+=': '+data.errors.map((x:{message:string})=>x.message).join('; ')}catch{}; if(response.status===401&&token){setToken(null);window.dispatchEvent(new Event('session-expired'))}throw new ApiError(message,response.status)}
  return response.status===204?undefined as T:response.json();
}
export const json=(method:string,data:unknown):RequestInit=>({method,body:JSON.stringify(data)});
export async function downloadDocument(id:string,name:string){const response=await fetch(`/api/documents/${encodeURIComponent(id)}/download`,{headers:{Authorization:`Bearer ${getToken()??''}`}});if(!response.ok)throw new Error('Document unavailable or access denied');const url=URL.createObjectURL(await response.blob());const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
