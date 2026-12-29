import type { Metadata, Viewport } from "next";
import { Inter, Noto_Sans_Telugu, Space_Grotesk } from "next/font/google";
import { Providers } from "@/app/providers";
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
  title: "THOR SOLUTIONS — Voice-First Intelligent Governance & Public Grievance Platform",
  description:
    "Intelligent Governance. Empowered Citizens. Multilingual (Telugu & English) voice-first urban-rural governance, public grievance management, and community health intelligence platform.",
  applicationName: "THOR SOLUTIONS",
};

export const viewport: Viewport = {
  themeColor: "#07111F",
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
      <body className="min-h-screen bg-[#07111F] text-[#F4F7FC] antialiased selection:bg-[#36C5F0]/30 selection:text-[#F4F7FC]">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
