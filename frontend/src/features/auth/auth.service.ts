import { request } from "@/services/api-client";
import type { SessionUser } from "./auth.types";
export const authService = {
 me:()=>request<SessionUser>("/api/v1/auth/me"),
 login:(email:string,password:string)=>request<SessionUser>("/api/v1/auth/login",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email,password})}),
 logout:()=>request<{status:string}>("/api/v1/auth/logout",{method:"POST"}),
};
