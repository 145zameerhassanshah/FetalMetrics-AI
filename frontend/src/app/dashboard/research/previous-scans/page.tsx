"use client";
import {useSession} from '@/features/auth/session-gate';
import UltrasoundWorkspace from '@/features/ultrasounds/ultrasound-workspace';
export default function PreviousScans(){const user=useSession();if(process.env.NEXT_PUBLIC_RESEARCH_MODE!=='true'||!['admin','researcher'].includes(user?.role??''))return <section className="fm-pm-card">Research access restricted.</section>;return <UltrasoundWorkspace/>}
