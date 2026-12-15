import Link from 'next/link';
import { Activity } from 'lucide-react';

export function PublicHeader(){
  return <header className="fm-public-header"><div className="fm-public-wrap fm-public-nav">
    <Link href="/" className="fm-public-brand"><span><Activity size={23}/></span>FetalMetrics<span className="fm-public-ai">AI</span></Link>
    <nav aria-label="Public navigation"><Link href="/#workflow">How it works</Link><Link href="/#capabilities">Features</Link></nav>
    <Link className="fm-public-button fm-public-outline" href="/login">Sign in</Link>
  </div></header>;
}
