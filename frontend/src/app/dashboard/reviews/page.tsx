"use client";
import {useEffect,useState} from 'react';
import Link from 'next/link';
import {request} from '@/services/api-client';
import {useSession} from '@/features/auth/session-gate';
import {formatExaminationDate,getAnalysisStatusLabel} from '@/features/ultrasounds/examination.utils';
import type {AnalysisStatus} from '@/features/ultrasounds/examination.types';
type Item={scan_id:string;study_code:string;patient_code:string;full_name:string;baby:string;examination_date:string;image_id:string;original_filename:string;analysis_status:AnalysisStatus};
export default function ReviewQueue(){
 const user=useSession(),allowed=user?.role==='admin'||user?.role==='clinician';
 const [data,setData]=useState<{items:Item[];total:number}|null>(null),[offset,setOffset]=useState(0),[revision,setRevision]=useState(0),[failed,setFailed]=useState(false);
 useEffect(()=>{if(!allowed)return;let current=true;setData(null);setFailed(false);request<{items:Item[];total:number}>(`/api/v1/workflow/queue?offset=${offset}&limit=20`).then(d=>{if(current)setData(d)}).catch(()=>{if(current)setFailed(true)});return()=>{current=false}},[allowed,offset,revision]);
 if(!allowed)return <p>Access restricted.</p>;
 return <div className="fm-pm"><header className="fm-pm-heading"><div><h1>Review Queue</h1><p className="fm-pm-description">Saved images awaiting an independent measurement decision.</p></div><button className="fm-pm-secondary" onClick={()=>setRevision(x=>x+1)}>Refresh</button></header><section className="fm-pm-card">{failed?<p role="alert">Unable to load the queue. Select Refresh to retry.</p>:!data?<p role="status">Loading reviews…</p>:<><p>{data.total} images awaiting review</p>{data.items.length===0?<div className="fm-pm-empty">No images on this page require review.</div>:<div className="fm-pm-table-wrap"><table className="fm-pm-table"><thead><tr><th>Patient</th><th>Scan / Image</th><th>Date</th><th>Measurement status</th><th>Action</th></tr></thead><tbody>{data.items.map(i=><tr key={i.image_id}><td>{i.full_name}<br/><small>{i.patient_code} · {i.baby}</small></td><td>{i.study_code}<br/><small>{i.original_filename}</small></td><td>{formatExaminationDate(i.examination_date)}</td><td>{getAnalysisStatusLabel(i.analysis_status)}</td><td><Link className="fm-pm-secondary" href={`/dashboard/ultrasounds?scanId=${encodeURIComponent(i.scan_id)}&imageId=${encodeURIComponent(i.image_id)}`}>Open scan</Link></td></tr>)}</tbody></table></div>}<div className="fm-pm-actions"><button className="fm-pm-secondary" disabled={!offset} onClick={()=>setOffset(x=>Math.max(0,x-20))}>Previous</button><button className="fm-pm-secondary" disabled={offset+20>=data.total} onClick={()=>setOffset(x=>x+20)}>Next</button></div></>}</section></div>;
}
