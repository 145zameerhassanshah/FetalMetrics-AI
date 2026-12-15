export const API_BASE = "";
export class ApiError extends Error {constructor(message:string,public readonly status:number){super(message);this.name='ApiError'}}
const messages:Record<number,string>={400:'Check the submitted information.',401:'Please check your credentials or sign in again.',403:'You do not have permission for this action.',404:'Record not found.',409:'The record cannot be updated in its current state.',413:'The selected file is too large.',415:'Unsupported file format.',422:'Check the required information.',429:'Too many requests. Try again later.',500:'The request could not be completed.',503:'Service temporarily unavailable.'};
export async function request<T>(path:string,options:RequestInit={}):Promise<T>{
 const headers=new Headers(options.headers);headers.set('Accept','application/json');if(options.body instanceof FormData)headers.delete('Content-Type');let response:Response;
 try{response=await fetch(`${API_BASE}${path}`,{...options,headers,cache:'no-store',credentials:'same-origin'})}catch(e){if(e instanceof Error&&e.name==='AbortError')throw e;throw new ApiError('Unable to connect to the server. Please try again.',0)}
 if(!response.ok){const data=await response.json().catch(()=>null);const detail=typeof data?.detail==='string'?data.detail:'';const safe=response.status>=400&&response.status<500&&detail.length>0&&detail.length<=300&&!/[\r\n<>]/.test(detail);throw new ApiError(safe?detail:messages[response.status]||'Unable to complete the request.',response.status)}
 if(response.status===204)return undefined as T;
 try{return await response.json() as T}catch{throw new ApiError('Unexpected server response.',response.status)}
}
