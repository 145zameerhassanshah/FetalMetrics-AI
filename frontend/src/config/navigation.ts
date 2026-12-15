import {LayoutDashboard,UsersRound,ScanLine,FlaskConical,FileText,Settings,ClipboardCheck,Info,ShieldCheck,Bell,Users,Database,MessageCircle,History,SlidersHorizontal} from "lucide-react";
export const navigation=[
 {label:'Dashboard',href:'/dashboard',icon:LayoutDashboard,available:true},
 {label:'Patients',href:'/dashboard/patients',icon:UsersRound,available:true},
 {label:'Scans',href:'/dashboard/ultrasounds',icon:ScanLine,available:true},
 {label:'Review Queue',href:'/dashboard/reviews',icon:ClipboardCheck,available:true},
 {label:'Reports',href:'/dashboard/reports',icon:FileText,available:true},
 {label:'Workspace Assistant',href:'/dashboard/assistant',icon:MessageCircle,available:true},
 {label:'Notifications',href:'/dashboard/notifications',icon:Bell,available:true},
 {label:'User Management',href:'/dashboard/staff',icon:Users,available:true},
 {label:'Roles & Permissions',href:'/dashboard/access',icon:ShieldCheck,available:true},
 {label:'Backup & Restore',href:'/dashboard/backups',icon:Database,available:true},
 {label:'Activity History',href:'/dashboard/activity',icon:History,available:true},
 {label:'Preferences',href:'/dashboard/preferences',icon:SlidersHorizontal,available:true},
 {label:'Settings',href:'/dashboard/settings',icon:Settings,available:true},
 {label:'Help',href:'/dashboard/about',icon:Info,available:true},
 {label:'AI Research',href:'/dashboard/research',icon:FlaskConical,available:process.env.NEXT_PUBLIC_RESEARCH_MODE==='true'},
];
