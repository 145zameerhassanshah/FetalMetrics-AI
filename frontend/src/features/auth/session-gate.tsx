"use client";
import {useEffect,useState,createContext,useContext,type ReactNode} from "react";
import {useRouter} from "next/navigation";
import {authService} from "./auth.service";
import type {SessionUser} from "./auth.types";
const SessionContext=createContext<SessionUser|null>(null);
export const useSession=()=>useContext(SessionContext);
export function SessionGate({children}:{children:ReactNode}){
 const router=useRouter();const [user,setUser]=useState<SessionUser|null>(null);const [error,setError]=useState("");
 useEffect(()=>{let active=true;const refresh=()=>authService.me().then(u=>{if(active)setUser(u)}).catch(e=>{if(active){setError(String(e.message));if(e.status===401){setUser(null);router.replace("/login")}}});void refresh();const timer=window.setInterval(refresh,15000);window.addEventListener('focus',refresh);return()=>{active=false;window.clearInterval(timer);window.removeEventListener('focus',refresh)}},[router]);
 if(!user)return <main className="fm-auth-center"><p role="status">{error||"Checking your account…"}</p></main>;
 return <SessionContext.Provider value={user}>{children}</SessionContext.Provider>;
}
