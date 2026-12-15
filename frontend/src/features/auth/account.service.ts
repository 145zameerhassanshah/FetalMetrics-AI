import { request } from '@/services/api-client';
export type WorkspaceRegistration={organization_name:string;full_name:string;email:string;password:string;setup_key:string};
export const accountService={
 setupStatus:()=>request<{available:boolean}>('/api/v1/auth/setup-status'),
 register:(payload:WorkspaceRegistration)=>request<{status:string}>('/api/v1/auth/register',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)}),
 reset:(code:string,password:string)=>request<{status:string}>('/api/v1/auth/reset-password',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code,password})}),
};
