import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "HVACision AI — Preliminary Cooling-Load Intelligence",
    short_name: "HVACision",
    description:
      "Traceable single-room cooling-load analysis with grounded AI explanations and capacity guidance.",
    start_url: "/",
    display: "standalone",
    background_color: "#F6F8FC",
    theme_color: "#071C33",
    icons: [
      { src: "/brand/icon-192.png", sizes: "192x192", type: "image/png" },
      { src: "/brand/icon-512.png", sizes: "512x512", type: "image/png" },
    ],
  };
}
