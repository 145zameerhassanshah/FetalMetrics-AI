"use client";
import Link from "next/link";
import {usePathname} from "next/navigation";
import {Activity,ShieldCheck} from "lucide-react";
import {useSession} from "@/features/auth/session-gate";
import {can,routePermission} from '@/features/access/permissions';
import {usePreferences} from "@/features/preferences/workspace-preferences";
import {navigation} from "@/config/navigation";
export function Sidebar({open,onNavigate}:{open:boolean;onNavigate:()=>void}){
 const {t,language}=usePreferences();
 const pathname=usePathname(),user=useSession();
 const visible=navigation.filter(item=>{const permission=routePermission(item.href);return item.available&&(!permission||can(user,permission))});
 function active(href:string){return href==='/dashboard'?pathname===href:pathname===href||pathname.startsWith(href+'/')||(href==='/dashboard/research'&&pathname==='/dashboard/studies');}
 return <aside id="fm-sidebar" className="fm-sidebar" data-open={open} aria-label="Main navigation"><Link href="/dashboard" className="fm-brand" onClick={onNavigate}><span className="fm-brand-symbol"><Activity size={24}/></span><span className="fm-brand-info"><span className="fm-brand-title">FetalMetrics AI</span><span className="fm-brand-subtitle">{t("Ultrasound workspace")}</span></span></Link><nav className="fm-sidebar-navigation" aria-label="Application navigation" lang={language==="ur"?"ur":"en"} dir={language==="ur"?"rtl":"ltr"}><p className="fm-nav-label">{t("Workspace")}</p>{visible.map(item=>{const Icon=item.icon;return <Link key={item.href} href={item.href} className="fm-nav-link" data-active={active(item.href)} aria-current={active(item.href)?'page':undefined} onClick={onNavigate}><Icon size={19} aria-hidden="true"/><span>{t(item.label)}</span></Link>})}</nav><div className="fm-sidebar-status"><ShieldCheck size={16}/><span>{user?.organization_name||'Local workspace'}</span></div></aside>;
}
