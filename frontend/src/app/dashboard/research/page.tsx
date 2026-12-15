"use client";
import Link from "next/link";
import {useSession} from "@/features/auth/session-gate";
import { useEffect, useState } from "react";
import { request } from "@/services/api-client";
type Experiment = {code:string; model_name:string; metrics:{cases:number;mean_dice:number|null;hc_mae_mm:number|null;hc_p95_ae_mm:number|null;failures:number}};
export default function ResearchPage(){
 const user=useSession(); const allowed=process.env.NEXT_PUBLIC_RESEARCH_MODE==="true"&&["admin","researcher"].includes(user?.role??"");
 const [rows,setRows]=useState<Experiment[]>([]); const [error,setError]=useState(""); const [loading,setLoading]=useState(true);
 useEffect(()=>{if(!allowed)return;let active=true; request<{experiments:Experiment[]}>("/api/v1/research/experiments").then(d=>{if(active)setRows(d.experiments)}).catch(e=>{if(active)setError(String(e.message))}).finally(()=>{if(active)setLoading(false)});return()=>{active=false}},[allowed]);
 if(!allowed)return <section className="fm-pm-card">Research access restricted.</section>;
 return <section> <Link className="fm-pm-secondary" href="/dashboard/research/previous-scans">Previous Scans</Link><h1>AI research</h1><p>Development results only — not clinical validation.</p>{loading?<p>Loading results…</p>:error?<p role="alert">{error}</p>:<div className="fm-table-wrap"><table className="fm-results-table"><thead><tr><th>Model</th><th>Cases</th><th>Dice</th><th>HC MAE</th><th>P95 error</th><th>Failures</th></tr></thead><tbody>{rows.map(r=><tr key={r.code}><td>{r.code} · {r.model_name}</td><td>{r.metrics.cases}</td><td>{r.metrics.mean_dice==null?"—":(r.metrics.mean_dice*100).toFixed(2)+"%"}</td><td>{r.metrics.hc_mae_mm?.toFixed(2)??"—"} mm</td><td>{r.metrics.hc_p95_ae_mm?.toFixed(2)??"—"} mm</td><td>{r.metrics.failures}</td></tr>)}</tbody></table>{!rows.length&&<p>No imported experiments.</p>}</div>}</section>
}
