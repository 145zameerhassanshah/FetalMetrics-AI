"use client";
import { useEffect, useRef, useState } from "react";
import { UploadCloud, LoaderCircle, History, ScanLine, Plus, RefreshCw, FileText } from "lucide-react";
import { studiesApi, type Study, type SavedAnalysis } from "./ultrasound.service";
import { printReport } from "./print-report";
import { toast } from "@/services/toast";

const dateLabel = (value: string) => new Date(value).toLocaleString();
const detail = (e: unknown) => e instanceof Error ? e.message : "Please try again.";
const validHC = (a: SavedAnalysis) => typeof a.hc_mm === "number" && Number.isFinite(a.hc_mm) && a.hc_mm > 0;

export default function UltrasoundWorkspace() {
  const [records, setRecords] = useState<Study[]>([]);
  const [selected, setSelected] = useState("");
  const [history, setHistory] = useState<SavedAnalysis[]>([]);
  const [active, setActive] = useState<SavedAnalysis | null>(null);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(false);
  const lock = useRef(false);
  const input = useRef<HTMLInputElement>(null);
  async function refresh() {
    setLoading(true); setLoadError(false);
    try { setRecords((await studiesApi.list()).studies); }
    catch(e) { setLoadError(true); toast.error("Unable to load scans", detail(e)); }
    finally { setLoading(false); }
  }
  useEffect(() => { void refresh(); }, []);
  async function openRecord(id: string, analysisId?: string) {
    const data = await studiesApi.detail(id);
    setSelected(id); setHistory(data.analyses);
    setActive(data.analyses.find(a => a.id === analysisId) || data.analyses[0] || null);
  }
  async function chooseRecord(id: string) {
    if (lock.current) return;
    lock.current = true; setBusy(true);
    try { if (id) await openRecord(id); else { setSelected(""); setActive(null); setHistory([]); } }
    catch(e) { toast.error("Unable to open scan", detail(e)); }
    finally { lock.current = false; setBusy(false); }
  }
  async function upload(file?: File) {
    if (!file || lock.current) return;
    if (!file.size || file.size > 10 * 1024 * 1024 || !["image/png", "image/jpeg"].includes(file.type)) {
      toast.error("Unsupported file", "Choose a PNG, JPEG or DICOM image up to 10 MB."); return;
    }
    lock.current = true; setBusy(true);
    try {
      const result = await studiesApi.analyzeAutomatic(file, selected || undefined);
      setSelected(result.study_id);
      if (result.hc_mm == null) toast.warning("Measurement unavailable", "A valid head outline could not be detected. Review the image.");
      else toast.success("Analysis saved", "The measurement is ready for review.");
      try { await openRecord(result.study_id, result.analysis_id); await refresh(); }
      catch(e) { setActive(null); setHistory([]); toast.error("Scan saved, but could not reload", detail(e)); }
    } catch(e) { toast.error("Unable to analyze image", detail(e)); }
    finally { lock.current = false; setBusy(false); }
  }
  const measured = history.filter(validHC).slice().reverse();
  const earlier = active ? measured.filter(a => a.id !== active.id && Date.parse(a.created_at) < Date.parse(active.created_at)) : [];
  const previous = earlier[earlier.length - 1];
  const maximum = Math.max(1, ...measured.map(a => a.hc_mm!));
  const record = records.find(r => r.id === selected);
  return <div className="fm-studies fm-auto-workspace">
    <header className="fm-auto-heading"><div><h1 className="fm-page-title">Ultrasound scans</h1><p className="fm-page-description">Upload an image, review measurements and access saved scans.</p></div><button className="fm-primary-button" disabled={busy} onClick={() => void chooseRecord("")}><Plus size={18}/> New scan</button></header>
    <p className="fm-auto-disclaimer">Evaluation only · Use de-identified images. Measurements are not validated for clinical decisions.</p>
    <div className="fm-auto-grid">
      <section className="fm-card fm-auto-panel"><h2 className="fm-section-title"><UploadCloud size={20}/> Upload ultrasound</h2>
        <label className="fm-auto-label">Scan record (optional)<select value={selected} disabled={busy || loading} onChange={e => void chooseRecord(e.target.value)}><option value="">Create automatically</option>{records.map(r => <option key={r.id} value={r.id}>{r.study_code}</option>)}{selected && !record && <option value={selected}>Current scan</option>}</select></label>
        <input type="file" hidden ref={input} accept="image/png,image/jpeg" onChange={e => {void upload(e.target.files?.[0]); e.target.value="";}} />
        <button type="button" className="fm-upload-zone fm-auto-upload" disabled={busy || loading} onClick={() => input.current?.click()} onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault(); if (!loading) void upload(e.dataTransfer.files[0]);}}>{busy ? <LoaderCircle className="fm-spin" size={32}/> : <UploadCloud size={32}/>}<strong>{busy ? "Processing scan…" : "Choose ultrasound image"}</strong><span>PNG, JPEG or DICOM · up to 10 MB</span><span>Analysis starts automatically</span></button>
        <p className="fm-field-help">Use an original supported image with a verifiable measurement scale.</p>
      </section>
      <section className="fm-card fm-auto-panel"><div className="fm-auto-heading"><h2 className="fm-section-title"><History size={20}/> Scan records</h2><button className="fm-icon-button" aria-label="Refresh records" disabled={busy || loading} onClick={()=>void refresh()}><RefreshCw size={17}/></button></div>{loading ? <p>Loading scans…</p> : loadError ? <p>Could not load records. Use refresh to retry.</p> : records.length === 0 ? <p>No scans saved yet.</p> : <div className="fm-study-list fm-auto-records">{records.map(r=><button key={r.id} className="fm-study-item" data-selected={selected===r.id} disabled={busy} onClick={()=>void chooseRecord(r.id)}><span className="fm-study-item-main"><strong>{r.study_code}</strong><small>{r.analysis_count ?? 0} analyses · {dateLabel(r.created_at)}</small></span></button>)}</div>}</section>
    </div>
    {active && <section id="fm-legacy-measurement-report" className="fm-card fm-auto-panel"><div className="fm-auto-heading"><div><h2 className="fm-section-title"><ScanLine size={20}/> Measurement results</h2><p className="fm-page-description">{record?.study_code || "Scan record"} · {dateLabel(active.created_at)}</p></div><button className="fm-primary-button" onClick={()=>void printReport("fm-legacy-measurement-report", "FetalMetrics AI - Research measurement")}><FileText size={17}/> Print / Save PDF</button></div>
      <div className="fm-auto-images"><figure><figcaption>Original image</figcaption><img src={studiesApi.originalUrl(active.study_id,active.id)} alt="Original uploaded ultrasound"/></figure><figure><figcaption>AI measurement overlay</figcaption>{validHC(active) ? <img src={studiesApi.overlayUrl(active.study_id,active.id)} alt="AI-generated head circumference outline"/> : <p>No valid outline available.</p>}</figure></div>
      <div className="fm-auto-metrics"><div><small>Head circumference (HC)</small><strong>{validHC(active) ? `${active.hc_mm!.toFixed(1)} mm` : "Unavailable"}</strong></div><div><small>Previous saved measurement in this record</small><strong>{previous ? `${previous.hc_mm!.toFixed(1)} mm` : "Not available"}</strong></div><div><small>Review status</small><strong>Review required</strong></div></div>
      <p className="fm-auto-disclaimer">AI estimate only. Image-specific reliability has not been established. Not a diagnosis or clinical report.</p>
      <h3 className="fm-section-title">Saved measurement comparison</h3>{measured.length ? <div className="fm-auto-bars">{measured.map(a=><div key={a.id}><span>{dateLabel(a.created_at)}</span><div className="fm-auto-track"><i style={{width:`${a.hc_mm!/maximum*100}%`}}/></div><strong>{a.hc_mm!.toFixed(1)} mm</strong></div>)}</div> : <p>No measurable scans.</p>}<p className="fm-field-help">Recorded values only; not a fetal growth chart. A record does not establish patient identity.</p>
      <h3 className="fm-section-title">Analysis history</h3><div className="fm-study-list">{history.map(a=><button className="fm-study-item" data-selected={a.id===active.id} key={a.id} onClick={()=>setActive(a)} disabled={busy}><span>{dateLabel(a.created_at)}</span><strong>{validHC(a)?`${a.hc_mm!.toFixed(1)} mm`:"Unavailable"}</strong></button>)}</div>
    </section>}
  </div>;
}
