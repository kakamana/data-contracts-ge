import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Data Contracts + GE",
  description: "Contract enforcement, drift quantification, and SLA dashboard for five source tables.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
