import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "THOR SOLUTIONS — Intelligent Governance & Grievance Platform",
    short_name: "THOR SOLUTIONS",
    description:
      "Intelligent Governance. Empowered Citizens. Multilingual voice-first civic grievance platform with offline government contact directory.",
    start_url: "/citizen/home",
    display: "standalone",
    background_color: "#07111F",
    theme_color: "#07111F",
    icons: [
      {
        src: "/icon.svg",
        sizes: "any",
        type: "image/svg+xml",
        purpose: "any",
      },
    ],
  };
}
