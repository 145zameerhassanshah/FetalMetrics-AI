"use client";
import {useState} from 'react';
import type {ExaminationImage} from './examination.types';
import {examinationApi} from './examination.service';
// Axis endpoints in original image coordinates; independent user placement.
export function ManualHC({image,examinationId,onApply}:{image:ExaminationImage;examinationId:string;onApply:(v:number)=>void}){
 const [points,setPoints]=useState<{x:number;y:number}[]>([]);
 const [failed,setFailed]=useState(false);
 const scale=image.pixel_size_mm;
 if(!scale||!Number.isFinite(scale)||scale<=0||!image.calibration_source)return <p>Manual measurement unavailable: no supported physical scale.</p>;
 const distance=(a:number,b:number)=>Math.hypot(points[a].x-points[b].x,points[a].y-points[b].y);
 const a=points.length===4?distance(0,1)/2:0,b=points.length===4?distance(2,3)/2:0;
 const dot=points.length===4&&a&&b?Math.abs(((points[1].x-points[0].x)*(points[3].x-points[2].x)+(points[1].y-points[0].y)*(points[3].y-points[2].y))/(4*a*b)):1;
 const offset=points.length===4?Math.hypot((points[0].x+points[1].x-points[2].x-points[3].x)/2,(points[0].y+points[1].y-points[2].y-points[3].y)/2):Infinity;
 const valid=a>0&&b>0&&dot<0.2&&offset<Math.min(a,b)*0.15;
 const h=valid?((a-b)/(a+b))**2:0;
 const hc=valid?Math.PI*(a+b)*(1+3*h/(10+Math.sqrt(4-3*h)))*scale:0;
 return <div className="fm-manual-hc"><p>On the original scan, select both ends of the long head axis, then both ends of the perpendicular short axis. Use only an appropriate head plane.</p>{failed?<p role="alert">Original image could not be loaded.</p>:<svg viewBox={`0 0 ${image.image_width} ${image.image_height}`} onClick={e=>{if(points.length>=4)return;const m=e.currentTarget.getScreenCTM();if(!m)return;const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(m.inverse());if(p.x>=0&&p.y>=0&&p.x<=image.image_width&&p.y<=image.image_height)setPoints(old=>[...old,{x:p.x,y:p.y}])}} aria-label="Manual head axis measurement"><image href={examinationApi.originalUrl(examinationId,image.id)} width={image.image_width} height={image.image_height} onError={()=>setFailed(true)}/>{[0,2].map(i=>points[i+1]&&<line key={i} x1={points[i].x} y1={points[i].y} x2={points[i+1].x} y2={points[i+1].y} stroke="#5eead4" strokeWidth={2}/>)}{points.map((p,i)=><circle key={i} cx={p.x} cy={p.y} r={4} fill="#facc15"/>)}{valid&&<ellipse cx={(points[0].x+points[1].x)/2} cy={(points[0].y+points[1].y)/2} rx={a} ry={b} transform={`rotate(${Math.atan2(points[1].y-points[0].y,points[1].x-points[0].x)*180/Math.PI} ${(points[0].x+points[1].x)/2} ${(points[0].y+points[1].y)/2})`} fill="none" stroke="#5eead4" strokeWidth={2}/>}</svg>}<p role="status">{points.length<4?`${points.length}/4 points selected`:valid?`Independent ellipse HC: ${hc.toFixed(1)} mm`:'Axes must be perpendicular and share a center. Reset and try again.'}</p><div className="fm-pm-actions"><button type="button" className="fm-pm-secondary" onClick={()=>setPoints([])}>Reset points</button><button type="button" className="fm-primary-button" disabled={!valid||failed} onClick={()=>onApply(hc)}>Use measurement</button></div><small>Experimental manual ellipse tool. Verify independently before saving.</small></div>
}
