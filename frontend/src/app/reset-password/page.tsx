import { AuthLayout } from '@/features/auth/AuthLayout';
import { ResetPasswordForm } from '@/features/auth/ResetPasswordForm';
export default function ResetPassword(){return <AuthLayout title="Choose a new password" description="Your previous sessions will be signed out after recovery."><ResetPasswordForm/></AuthLayout>}
