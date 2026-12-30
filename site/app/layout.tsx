import type { Metadata } from "next";
import "./globals.css";
import { SiteShell } from "@/components/site-shell";

export const metadata: Metadata = {
  metadataBase: new URL("https://meiguode.vercel.app"),
  title: {
    default: "Meiguode — Environmental Research & Computational Practice",
    template: "%s — Meiguode",
  },
  description:
    "An interdisciplinary portfolio spanning environmental science, geospatial analysis, research, data science and computational modelling.",
  openGraph: {
    title: "Meiguode — Environmental Research & Computational Practice",
    description: "Research, spatial intelligence and computational problem-solving.",
    type: "website",
  },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <SiteShell>{children}</SiteShell>
      </body>
    </html>
  );
}