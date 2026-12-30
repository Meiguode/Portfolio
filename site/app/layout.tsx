import type { Metadata } from "next";
import "./globals.css";
import { SiteShell } from "@/components/site-shell";

export const metadata: Metadata = {
  title: {
    default: "Dollars Kenthouky — Environmental Science & Research",
    template: "%s — Dollars Kenthouky",
  },
  description:
    "Dollars Kenthouky is an environmental researcher working across soil carbon, biogeochemistry, geospatial analysis and computational methods.",
  openGraph: {
    title: "Dollars Kenthouky — Environmental Science & Research",
    description: "Environmental research, spatial analysis and computational practice.",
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