import { request } from "@/services/api-client";
export type DashboardPatient = {id:string;patient_code:string;full_name:string;status:string;created_at:number};
export type DashboardActivity = {date:string;total:number};
export type RecentScan = {id:string;study_code:string;full_name:string;patient_code:string;baby:string;examination_date:string;image_count:number};
export type DashboardOverview = {total_patients:number;active_patients:number;active_pregnancies:number;total_scans:number;today_scans:number;pending_reviews:number;saved_reports:number;recent_scans:RecentScan[];activity:DashboardActivity[];recent_patients:DashboardPatient[]};
export const dashboardApi={overview:(days=7)=>request<DashboardOverview>(`/api/v1/dashboard/overview?days=${days}`)};
