import Link from 'next/link';
import { LoginForm } from '@/features/auth/login-form';
import { AuthLayout } from '@/features/auth/AuthLayout';
export default function LoginPage(){return <AuthLayout title="Welcome back" description="Sign in to your FetalMetrics workspace."><LoginForm/><div className="fm-account-links"><Link href="/forgot-password">Forgot password?</Link><Link href="/register">Set up a new workspace</Link></div></AuthLayout>}
