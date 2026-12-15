import Link from "next/link";
export function Footer(){return <footer className="fm-product-footer"><span>© {new Date().getFullYear()} FetalMetrics AI</span><Link href="/dashboard/about">Help & information</Link></footer>}
