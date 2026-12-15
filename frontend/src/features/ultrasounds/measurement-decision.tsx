import type { Review } from './review.service';
import { formatHC } from './examination.utils';
export function MeasurementDecision({review,ai}:{review:Review|null|undefined;ai:number|null|undefined}) {
  const independentlyMeasured=review?.review_status==='corrected'?review.clinician_hc_mm:null;
  const delta=typeof ai==='number'&&typeof independentlyMeasured==='number'&&Number.isFinite(ai)&&Number.isFinite(independentlyMeasured)?Math.abs(ai-independentlyMeasured):null;
  return <div className="fm-measurement-decision">
    <dl><dt>AI measurement</dt><dd>{formatHC(ai)}</dd>
    <dt>Recorded measurement</dt><dd>{review?.review_status==='rejected'?'Rejected':review?formatHC(review.clinician_hc_mm):'Not recorded'}</dd>
    <dt>Decision</dt><dd>{!review?'No clinician decision':review.review_status==='confirmed'?'AI value accepted':review.review_status==='corrected'?'Independent value recorded':'Measurement rejected'}</dd>
    {delta!==null&&<><dt>Difference from independent value</dt><dd>{delta.toFixed(1)} mm</dd></>}
    </dl>
    {review?.review_status==='confirmed'&&<small>Acceptance records the AI value; it does not establish a separately measured error.</small>}
  </div>;
}
