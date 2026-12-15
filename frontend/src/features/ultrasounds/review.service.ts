import {request} from '@/services/api-client';
export type ReviewStatus='confirmed'|'corrected'|'rejected';
export type Review={id:string;image_id:string;reviewer_name:string;review_status:ReviewStatus;ai_hc_mm:number|null;clinician_hc_mm:number|null;notes:string;created_at:number;image_revision:number};
export type ReviewResponse={latest:Review|null;reviews:Review[]};
export type ReviewInput={review_status:ReviewStatus;clinician_hc_mm:number|null;notes:string;independently_verified:true;image_revision:number};
const url=(e:string,i:string)=>`/api/v1/reviews/${encodeURIComponent(e)}/${encodeURIComponent(i)}`;
export const reviewApi={list:(e:string,i:string)=>request<ReviewResponse>(url(e,i)),save:(e:string,i:string,body:ReviewInput)=>request<ReviewResponse>(url(e,i),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})};
