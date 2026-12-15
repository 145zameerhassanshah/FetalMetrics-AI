"use client";
import {useEffect,useRef,useState} from "react";
import {ImageIcon} from "lucide-react";
import {toast} from "@/services/toast";
export function ScanImage({src,title}:{src:string|null;title:string}) {
  const frame=useRef<HTMLDivElement>(null);
  const [expanded,setExpanded]=useState(false);
  useEffect(()=>{const changed=()=>setExpanded(document.fullscreenElement===frame.current);document.addEventListener("fullscreenchange",changed);return()=>document.removeEventListener("fullscreenchange",changed)},[]);
  async function toggleFullscreen(){try{if(document.fullscreenElement===frame.current)await document.exitFullscreen();else await frame.current?.requestFullscreen()}catch{setExpanded(false);toast.error("Fullscreen is unavailable")}}
  const drag=useRef<{x:number;y:number;left:number;top:number}|null>(null);
  const viewport=useRef<HTMLDivElement>(null);
  const [inverted,setInverted]=useState(false);
  const [failed,setFailed]=useState(false);
  const [zoom,setZoom]=useState(100);
  const [brightness,setBrightness]=useState(100);
  const [contrast,setContrast]=useState(100);
  useEffect(()=>{setFailed(false);setZoom(100);setBrightness(100);setContrast(100);setInverted(false)},[src]);
  return <div className="fm-exam-image-panel fm-focus-viewer" ref={frame}>
    <div className="fm-viewer-heading"><h3>{title}</h3>{src&&!failed&&<button type="button" className="fm-pm-secondary" onClick={()=>void toggleFullscreen()}>{expanded?"Exit fullscreen":"Fullscreen"}</button>}</div>
    {src&&!failed?<><div className="fm-scan-viewer" ref={viewport} tabIndex={0} style={{cursor:zoom>100?'grab':'default'}} onPointerDown={e=>{if(e.pointerType!=='mouse'||e.button!==0||zoom<=100)return;const el=e.currentTarget;drag.current={x:e.clientX,y:e.clientY,left:el.scrollLeft,top:el.scrollTop};el.setPointerCapture(e.pointerId);e.preventDefault()}} onPointerMove={e=>{const d=drag.current;if(d){e.currentTarget.scrollLeft=d.left+d.x-e.clientX;e.currentTarget.scrollTop=d.top+d.y-e.clientY}}} onPointerUp={()=>{drag.current=null}} onPointerCancel={()=>{drag.current=null}} onLostPointerCapture={()=>{drag.current=null}} aria-label={`${title}: scroll to inspect zoomed image`}><img draggable={false} src={src} alt={title} onError={()=>setFailed(true)} style={{width:`${zoom}%`,maxWidth:'none',height:'auto',filter:`brightness(${brightness}%) contrast(${contrast}%) invert(${inverted?100:0}%)`}}/></div><div className="fm-scan-controls"><label>Zoom <input type="range" min={100} max={250} step={10} value={zoom} onChange={e=>setZoom(Number(e.target.value))}/><span>{zoom}%</span></label><label>Brightness <input type="range" min={70} max={130} value={brightness} onChange={e=>setBrightness(Number(e.target.value))}/></label><label>Contrast <input type="range" min={70} max={130} value={contrast} onChange={e=>setContrast(Number(e.target.value))}/></label><div className="fm-viewer-actions"><button type="button" className="fm-pm-secondary" aria-pressed={inverted} onClick={()=>setInverted(v=>!v)}>Invert grayscale</button><button type="button" className="fm-pm-secondary" onClick={()=>{setZoom(100);setBrightness(100);setContrast(100);setInverted(false);viewport.current?.scrollTo(0,0)}}>Reset view</button></div></div><small>Display adjustments only; original image and measurement remain unchanged.</small></>:<div className="fm-exam-image-frame"><div className="fm-exam-image-empty"><ImageIcon size={38}/><span>{failed?'Image could not be loaded':'Image not available'}</span></div></div>}
  </div>;
}
