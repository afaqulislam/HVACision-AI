import type { Metadata, Viewport } from "next";
import { Instrument_Serif, Plus_Jakarta_Sans } from "next/font/google";
import "./globals.css";

const jakarta = Plus_Jakarta_Sans({
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap",
  weight: ["400", "500", "600", "700", "800"],
});

const instrument = Instrument_Serif({
  subsets: ["latin"],
  variable: "--font-display",
  display: "swap",
  weight: "400",
  style: ["normal", "italic"],
});

const siteUrl = process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000";

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl),
  title: {
    default: "HVACision AI — Clarity before capacity",
    template: "%s | HVACision AI",
  },
  description:
    "Explainable, preliminary cooling-load analysis for a single room. Traceable engineering numbers, grounded AI explanations and capacity guidance you can verify.",
  keywords: [
    "HVAC load calculation",
    "cooling load estimate",
    "HVAC capacity guidance",
    "explainable HVAC AI",
    "SI units HVAC tool",
    "preliminary HVAC design",
  ],
  authors: [{ name: "HVACision AI" }],
  creator: "HVACision AI",
  applicationName: "HVACision AI",
  category: "technology",
  manifest: "/manifest.webmanifest",
  alternates: { canonical: "/" },
  openGraph: {
    type: "website",
    locale: "en_US",
    url: "/",
    siteName: "HVACision AI",
    title: "HVACision AI — Clarity before capacity",
    description:
      "A traceable cooling-load engine with grounded AI explanations. Preliminary decision support for engineers.",
    images: [
      {
        url: "/brand/og-image.png",
        width: 1200,
        height: 630,
        alt: "HVACision AI — preliminary cooling-load intelligence",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "HVACision AI — Clarity before capacity",
    description: "Traceable cooling loads. Grounded explanations. No invented numbers.",
    images: ["/brand/og-image.png"],
  },
  robots: { index: true, follow: true },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#181A1B",
  colorScheme: "light",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className={`${jakarta.variable} ${instrument.variable} font-sans antialiased`}>
        <div className="ambient" aria-hidden="true" />
        <div className="grain" aria-hidden="true" />
        {children}
      </body>
    </html>
  );
}
