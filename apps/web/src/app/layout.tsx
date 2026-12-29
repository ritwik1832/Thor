import type { Metadata, Viewport } from "next";
import { Inter, Noto_Sans_Telugu, Space_Grotesk } from "next/font/google";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

const spaceGrotesk = Space_Grotesk({
  subsets: ["latin"],
  variable: "--font-space-grotesk",
  display: "swap",
});

const notoTelugu = Noto_Sans_Telugu({
  subsets: ["telugu"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-telugu",
  display: "swap",
});

export const metadata: Metadata = {
  title: "PRAJAVOICE 360 — Voice-First Civic & Health Intelligence | Team Thor",
  description:
    "Multilingual (Telugu & English) voice-first urban-rural governance and community health intelligence platform foundation by Team Thor.",
};

export const viewport: Viewport = {
  themeColor: "#040916",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`${inter.variable} ${spaceGrotesk.variable} ${notoTelugu.variable}`}
    >
      <body className="min-h-screen bg-[#040916] text-slate-100 antialiased selection:bg-sky-400/30 selection:text-sky-100">
        {children}
      </body>
    </html>
  );
}
