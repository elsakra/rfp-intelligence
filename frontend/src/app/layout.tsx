import type { Metadata } from "next";
import { Geist } from "next/font/google";
import "./globals.css";

const geist = Geist({ subsets: ["latin"], variable: "--font-geist-sans" });

export const metadata: Metadata = {
  title: "RFP Intelligence — Private-Sector Procurement Opportunities",
  description:
    "Never miss a relevant procurement opportunity. AI-powered discovery and monitoring of private-sector RFPs, RFQs, and sourcing events.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={geist.variable}>
      <body className="font-sans antialiased">{children}</body>
    </html>
  );
}
