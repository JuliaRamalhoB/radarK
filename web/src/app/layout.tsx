import type { Metadata } from "next";
import { IBM_Plex_Mono, IBM_Plex_Sans, Young_Serif } from "next/font/google";
import "./globals.css";

const youngSerif = Young_Serif({
  variable: "--font-young-serif",
  subsets: ["latin"],
  weight: "400",
});

const plexSans = IBM_Plex_Sans({
  variable: "--font-plex-sans",
  subsets: ["latin"],
  weight: ["400", "500", "600"],
});

const plexMono = IBM_Plex_Mono({
  variable: "--font-plex-mono",
  subsets: ["latin"],
  weight: ["400", "500"],
});

export const metadata: Metadata = {
  title: "RadarK",
  description: "Estágios e hackathons que encaixam em você.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html
      lang="pt-BR"
      className={`${youngSerif.variable} ${plexSans.variable} ${plexMono.variable}`}
    >
      <body className="min-h-screen">{children}</body>
    </html>
  );
}
