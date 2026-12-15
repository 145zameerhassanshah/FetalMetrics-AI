"use client";
import {useState,type FormEvent} from 'react';
import {useRouter} from 'next/navigation';
import {Eye,EyeOff} from 'lucide-react';
import {authService} from './auth.service';
export function LoginForm(){
 const [email,setEmail]=useState('');const [password,setPassword]=useState('');const [show,setShow]=useState(false);const [busy,setBusy]=useState(false);const [error,setError]=useState('');const router=useRouter();
 async function submit(e:FormEvent<HTMLFormElement>){e.preventDefault();if(busy)return;setBusy(true);setError('');try{await authService.login(email,password);router.replace('/dashboard');}catch(e){setError(e instanceof Error?e.message:'Unable to sign in');}finally{setBusy(false)}}
 return <form className="fm-auth-form" onSubmit={submit}><label htmlFor="email">Email address</label><input id="email" type="email" autoComplete="username" required maxLength={254} value={email} placeholder="name@organization.com" onChange={e=>setEmail(e.target.value)}/><label htmlFor="password">Password</label><div className="fm-account-password"><input id="password" type={show?'text':'password'} autoComplete="current-password" required maxLength={256} value={password} onChange={e=>setPassword(e.target.value)}/><button type="button" aria-label={show?'Hide password':'Show password'} aria-pressed={show} onClick={()=>setShow(!show)}>{show?<EyeOff size={19}/>:<Eye size={19}/>}</button></div>{error&&<p role="alert" className="fm-auth-error">{error}</p>}<button type="submit" className="fm-auth-button" disabled={busy}>{busy?'Signing in…':'Sign in'}</button></form>;
}
