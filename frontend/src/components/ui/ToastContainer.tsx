"use client";

import { Toaster } from "sonner";

export function ToastContainer() {
  return (
    <Toaster
      position="top-right"
      richColors
      closeButton
      duration={4000}
      visibleToasts={4}
      theme="light"
      offset={{ top: 100, right: 24 }}
      mobileOffset={{ top: 80, right: 12 }}
    />
  );
}