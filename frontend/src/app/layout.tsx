import type { Metadata } from "next";
import type { ReactNode } from "react";

import "./globals.css";

import { ToastContainer } from "@/components/ui/ToastContainer";

export const metadata: Metadata = {
  title: "FetalMetrics AI",
  description: "AI-assisted fetal ultrasound measurement and management system.",
  applicationName: "FetalMetrics AI",
};

export default function RootLayout({
  children,
}: {
  children: ReactNode;
}) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full flex flex-col">

        {children}

        {/* Global Toast Notifications */}
        <ToastContainer />

      </body>
    </html>
  );
}
