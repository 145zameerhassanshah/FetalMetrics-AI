import type { TechnicalQuality, ReferenceErrorBand } from './examination.types';
export function MeasurementQuality({quality,band,hc}:{quality?:TechnicalQuality|null;band?:ReferenceErrorBand|null;hc?:number|null}) {
  const repeat=quality?.reflection_check;
  const bound=band?.absolute_error_bound_mm;
  const range=typeof hc==='number'&&typeof bound==='number'&&Number.isFinite(hc)&&Number.isFinite(bound)?`${Math.max(0,hc-bound).toFixed(1)}–${(hc+bound).toFixed(1)} mm`:null;
  return <div className="fm-quality-panel">
    <h3>Measurement checks</h3><p>These checks do not establish correctness. A stable result can still be substantially wrong.</p>
    <dl>
      {quality?.dual_check&&<><dt>Automatic measurement screening</dt><dd>{quality.dual_check.status==='withheld'?'Independent measurement required':'Cross-check passed; verify independently'}</dd><dt>Model measurement difference</dt><dd>{quality.dual_check.difference_mm==null?'Unavailable':`${quality.dual_check.difference_mm.toFixed(1)} mm`}</dd></>}
      <dt>Head outline</dt><dd>{!quality?'Not assessed':quality.status==='no_flags'?'No outline-shape flags; accuracy unverified':'Inspect outline'}</dd>
      <dt>Repeat measurement difference</dt><dd>{repeat?.status==='measured'&&repeat.difference_mm!=null?`${repeat.difference_mm.toFixed(1)} mm`:repeat?'Repeat measurement unavailable':'Not assessed'}</dd>
      <dt>Reference error band</dt><dd>{bound!=null?`±${bound.toFixed(1)} mm`:'Not established for this scan'}</dd>
      {range&&<><dt>Population reference range</dt><dd>{range}</dd></>}
    </dl>
    {!!quality?.flags.length&&<ul>{quality.flags.map(flag=><li key={flag}>{flag}</li>)}</ul>}
    <details><summary>How to interpret these checks</summary>
      <p>Repeat difference compares the measurement with a horizontally reflected image. Agreement does not prove accuracy.</p>
      {band?<p>Population reference from {band.successful_groups} successful calibration groups, nominal 95% coverage; {band.failed_cases}/{band.calibration_cases} failed scans. Not a patient-specific error guarantee.</p>:<p>No applicable reference band is available. It cannot be transferred to arbitrary ultrasound images.</p>}
      <p>The correct anatomical plane and measured boundary must be checked independently.</p>
    </details>
  </div>;
}
