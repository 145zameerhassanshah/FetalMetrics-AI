"use client";
import Link from 'next/link';
export default function DashboardError({reset}:{error:Error & {digest?:string};reset:()=>void}){return <section className="fm-pm-card"><div className="fm-pm-empty"><h2>Unable to load this page</h2><p>Try again or return to the dashboard.</p><button className="fm-primary-button" onClick={reset}>Try again</button><Link className="fm-pm-secondary" href="/dashboard">Dashboard</Link></div></section>}
