"use client";
import {useState} from 'react';
import {request} from '@/services/api-client';
import {toast} from '@/services/toast';
import {examinationApi} from './examination.service';
import type {ExaminationAnalysisResponse,ExaminationImage} from './examination.types';

type Point={x:number;y:number};
export function RulerCalibration({scanId,image,onComplete}:{scanId:string;image:ExaminationImage;onComplete:(result:ExaminationImage)=>Promise<void>}) {
 const [points,setPoints]=useState<Point[]>([]),[distance,setDistance]=useState(''),[device,setDevice]=useState(false),[axes,setAxes]=useState(false),[saving,setSaving]=useState(false),[failed,setFailed]=useState(false);
 const length=points.length===2?Math.hypot(points[1].x-points[0].x,points[1].y-points[0].y):0;
 const valid=!failed&&length>=10&&Number.isFinite(Number(distance))&&Number(distance)>0&&device&&axes;
 async function analyze(){
   if(!valid||saving)return;
   setSaving(true);
   try{
     const r=await request<ExaminationAnalysisResponse>(`/api/v1/examinations/${encodeURIComponent(scanId)}/images/${encodeURIComponent(image.id)}/ruler-analysis`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({start:points[0],end:points[1],distance_mm:Number(distance),original_ruler_confirmed:true,equal_axes_confirmed:true,image_revision:image.updated_at})});
     await onComplete(r.image);
   }catch(e){toast.error('Unable to use the ruler',e instanceof Error?e.message:'Refresh and try again.');}finally{setSaving(false);}
 }
 return <details className="fm-ruler-calibration"><summary>Use the ultrasound device ruler</summary>
 <p>Only use a known physical distance shown by the ultrasound device in the same image region as the fetal head. Do not estimate a ruler distance from head size.</p>
 <p>Select two marks on the device ruler, then enter the distance between them in millimetres.</p>
 {failed?<p role="alert">Original image could not be loaded.</p>:<svg className="fm-ruler-image" viewBox={`0 0 ${image.image_width} ${image.image_height}`} aria-label="Select two original device ruler marks" onClick={e=>{if(saving||points.length===2)return;const matrix=e.currentTarget.getScreenCTM();if(!matrix)return;const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(matrix.inverse());if(p.x>=0&&p.x<image.image_width&&p.y>=0&&p.y<image.image_height)setPoints(old=>[...old,{x:p.x,y:p.y}])}}><image href={examinationApi.originalUrl(scanId,image.id)} width={image.image_width} height={image.image_height} onError={()=>setFailed(true)}/>{points.length===2&&<line x1={points[0].x} y1={points[0].y} x2={points[1].x} y2={points[1].y} stroke="#2dd4bf" strokeWidth="2"/>}{points.map((p,i)=><circle key={i} cx={p.x} cy={p.y} r="4" fill="#facc15"/>)}</svg>}
 <p role="status">{points.length}/2 ruler marks selected</p><button type="button" className="fm-pm-secondary" disabled={saving} onClick={()=>setPoints([])}>Reset ruler</button>
 <label>Known ruler distance (mm)<input type="number" min="0.01" step="any" value={distance} disabled={saving} onChange={e=>setDistance(e.target.value)}/></label>
 <label className="fm-review-confirm"><input type="checkbox" checked={device} disabled={saving} onChange={e=>setDevice(e.target.checked)}/>The marks represent a verified device distance in the same region as the head.</label>
 <label className="fm-review-confirm"><input type="checkbox" checked={axes} disabled={saving} onChange={e=>setAxes(e.target.checked)}/>The export is not stretched and the physical scale is equal in both image axes.</label>
 <button type="button" className="fm-primary-button" disabled={!valid||saving} onClick={()=>void analyze()}>{saving?'Measuring…':'Calculate head circumference'}</button>
 <small>Operator-confirmed scale. If either condition cannot be confirmed, use a calibrated export or an independent device measurement instead.</small></details>;
}
