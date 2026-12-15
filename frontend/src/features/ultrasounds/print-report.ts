"use client";
import { toast } from "@/services/toast";

// Print a self-contained copy, outside the dashboard's layout and theme.
// No patient information is sent to an external service.
let printing = false;
const css = `
@page { size: A4 portrait; margin: 12mm; }
* { box-sizing: border-box; }
body { margin: 0; color: #17283b; background: white; font: 10pt/1.4 Arial, sans-serif; overflow-wrap: anywhere; }
h1,h2,h3,p,figure,dl { margin: 0 0 7px; }
h1 { font-size: 21pt; } h2 { font-size: 15pt; } h3 { font-size: 11pt; }
header { border-bottom: 2px solid #176e70; padding-bottom: 8px; margin-bottom: 10px; }
.fm-notice,.fm-auto-disclaimer { border: 1px solid #a5b8c5; padding: 8px; margin: 8px 0; font-weight: bold; }
.fm-pm-details-grid,.fm-auto-metrics { display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: 5px 15px; margin: 10px 0; }
.fm-pm-detail small,.fm-auto-metrics small { display:block; color:#42566a; }
.fm-pm-detail strong,.fm-auto-metrics strong { display:block; }
.fm-review-record { border-top: 1px solid #a5b8c5; padding: 9px 0; }
.fm-report-scan-pair,.fm-auto-images { display:grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: 10px; margin: 8px 0; break-inside: avoid; }
figure { break-inside: avoid; text-align:center; min-width:0; }
img { display:block; max-width:100%; width:auto; max-height:65mm; object-fit:contain; margin:0 auto; }
figcaption { font-size:9pt; color:#42566a; margin-top:4px; }
.fm-measurement-decision,.fm-quality-panel { border:1px solid #c9d4dc; padding:7px; margin:7px 0; break-inside:avoid; }
dl { display:grid; grid-template-columns: 1fr 1fr; gap:3px 10px; }
dd { margin:0; font-weight:bold; } dt { color:#42566a; }
ul { margin:5px 0; padding-left:20px; } small { font-size:9pt; }
.fm-report-footer { border-top:1px solid #a5b8c5; margin-top:10px; padding-top:7px; font-size:9pt; }
button,input,select,textarea,.fm-report-no-print,.fm-study-list,svg { display:none!important; }
summary { font-weight:bold; } h1,h2,h3 { break-after:avoid; }
`;

export async function printReport(id: string, title: string): Promise<void> {
  if (printing) return;
  const source = document.getElementById(id);
  if (!source) { toast.error("Report not available", "Open a report and try again."); return; }
  printing = true;
  let frame: HTMLIFrameElement | undefined;
  let cleaned = false;
  const cleanup = () => { if (cleaned) return; cleaned = true; frame?.remove(); printing = false; };
  try {
    frame = document.createElement("iframe");
    frame.title = "Printable research report";
    frame.setAttribute("aria-hidden", "true");
    Object.assign(frame.style, {position:"fixed", left:"-10000px", top:"0", width:"794px", height:"1123px", border:"0"});
    document.body.appendChild(frame);
    const doc = frame.contentDocument, win = frame.contentWindow;
    if (!doc || !win) throw new Error("Print document unavailable.");
    doc.open();
    doc.write("<!doctype html><html lang='en'><head><meta charset='utf-8'></head><body></body></html>");
    doc.close();
    doc.title = title;
    const style = doc.createElement("style"); style.textContent = css; doc.head.appendChild(style);
    const clone = source.cloneNode(true) as HTMLElement;
    clone.querySelectorAll("button,input,select,textarea,script,iframe,.fm-report-no-print").forEach(el => el.remove());
    clone.querySelectorAll("details").forEach(el => { el.open = true; });
    // Resolve relative authenticated image URLs against the original document.
    clone.querySelectorAll("img").forEach(img => { img.src = new URL(img.getAttribute("src") || "", document.baseURI).href; img.loading = "eager"; });
    doc.body.appendChild(doc.importNode(clone, true));
    const images = Array.from(doc.images);
    await Promise.all(images.map(img => new Promise<void>((resolve,reject) => {
      const timer = window.setTimeout(() => reject(new Error("Report image loading timed out. Retry after the scan loads.")), 15000);
      const done = () => { window.clearTimeout(timer); img.removeEventListener("load", done); img.removeEventListener("error", fail); if (img.naturalWidth > 0) resolve(); else reject(new Error("A report image could not be loaded.")); };
      const fail = () => { window.clearTimeout(timer); reject(new Error("A report image could not be loaded.")); };
      if (img.complete) done(); else { img.addEventListener("load", done, {once:true}); img.addEventListener("error", fail, {once:true}); }
    })));
    await doc.fonts.ready;
    win.addEventListener("afterprint", cleanup, {once:true});
    win.focus(); win.print();
    // Some browsers omit afterprint; keep the frame during the print dialog.
    window.setTimeout(cleanup, 300000);
  } catch (error) {
    cleanup(); toast.error("Unable to print report", error instanceof Error ? error.message : "Please retry.");
  }
}
