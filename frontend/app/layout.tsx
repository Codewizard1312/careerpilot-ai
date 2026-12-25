import type { Metadata } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import { AppProviders } from "@/components/providers";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  display: "swap",
});

const APP_URL = process.env.NEXT_PUBLIC_APP_URL || "https://careerpilot-ai-web-sepia.vercel.app";

export const metadata: Metadata = {
  metadataBase: new URL(APP_URL),
  title: "CareerPilot AI — Conversational Career Discovery & Semantic Job Search",
  description:
    "Intelligent conversational career agent powered by hybrid PostgreSQL FTS + pgvector RRF search, resume intelligence, and personalised recommendations.",
  openGraph: {
    title: "CareerPilot AI — Conversational Career Discovery & Semantic Job Search",
    description:
      "9-node LangGraph career agent, hybrid pgvector + FTS retrieval, PDF/DOCX resume intelligence, and 60-case evaluation suite.",
    url: APP_URL,
    siteName: "CareerPilot AI",
    type: "website",
    images: [
      {
        url: "/og-image.png",
        width: 1200,
        height: 630,
        alt: "CareerPilot AI — Conversational Career Discovery & Hybrid Semantic Job Search",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "CareerPilot AI — Conversational Career Discovery & Semantic Job Search",
    description:
      "9-node LangGraph career agent, hybrid pgvector + FTS retrieval, PDF/DOCX resume intelligence, and 60-case evaluation suite.",
    images: ["/og-image.png"],
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${inter.variable} ${jetbrainsMono.variable} dark`} suppressHydrationWarning>
      <body className="font-sans antialiased">
        <AppProviders>{children}</AppProviders>
      </body>
    </html>
  );
}
