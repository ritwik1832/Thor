"use client";

import { useEffect, useRef, useState } from "react";
import type LType from "leaflet";
import "leaflet/dist/leaflet.css";
import type { ComplaintCluster, HeatmapCell } from "@/lib/api/community";
import { MapPin, ShieldAlert } from "lucide-react";

const CATEGORY_COLORS: Record<string, string> = {
  drainage: "#36C5F0",
  sewage: "#EF4444",
  stagnant_water: "#F59E0B",
  garbage: "#E6B85C",
  sanitation: "#10B981",
  drinking_water: "#60A5FA",
  road_damage: "#A78BFA",
  streetlight: "#FACC15",
  public_health: "#FB7185",
  general_civic: "#94A3B8",
};

interface CommunityMapProps {
  cells: HeatmapCell[];
  clusters: ComplaintCluster[];
  onSelectCluster?: (cluster: ComplaintCluster) => void;
  isSimulated: boolean;
}

export function CommunityMap({
  cells,
  clusters,
  onSelectCluster,
  isSimulated,
}: CommunityMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<LType.Map | null>(null);
  const layerGroupRef = useRef<LType.LayerGroup | null>(null);
  const [tileError, setTileError] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function init() {
      if (!containerRef.current || mapRef.current) return;
      const L = (await import("leaflet")).default;
      if (cancelled || !containerRef.current) return;

      const map = L.map(containerRef.current, {
        center: [16.5062, 80.648],
        zoom: 12,
        scrollWheelZoom: false,
      });

      const tileLayer = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors",
        maxZoom: 18,
      });
      tileLayer.on("tileerror", () => setTileError(true));
      tileLayer.addTo(map);

      layerGroupRef.current = L.layerGroup().addTo(map);
      mapRef.current = map;
    }
    void init();

    return () => {
      cancelled = true;
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
        layerGroupRef.current = null;
      }
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    async function drawOverlays() {
      const map = mapRef.current;
      const group = layerGroupRef.current;
      if (!map || !group) return;
      const L = (await import("leaflet")).default;
      if (cancelled) return;

      group.clearLayers();
      const bounds: Array<[number, number]> = [];

      // Privacy-aggregated heatmap cells (minimum 5 distinct reports)
      for (const cell of cells) {
        const color = CATEGORY_COLORS[cell.primary_category] ?? "#36C5F0";
        const circle = L.circle([cell.center_lat, cell.center_lng], {
          radius: Math.max(250, cell.radius_meters * 1.4),
          color,
          weight: cell.has_health_risk_signal ? 2 : 1,
          fillColor: color,
          fillOpacity: Math.min(0.62, 0.22 + cell.report_count * 0.04),
        });
        circle.bindPopup(
          `<div style="font-size:12px;line-height:1.4;">
            <strong>${cell.locality_label}</strong><br/>
            ${isSimulated ? "<em>DEMO DATA — Simulated</em><br/>" : ""}
            Category: <b>${cell.primary_category.replaceAll("_", " ")}</b><br/>
            Aggregated reports: <b>${cell.report_count}</b><br/>
            ${cell.has_health_risk_signal ? "<span style='color:#d97706'>Environmental review signal</span>" : ""}
          </div>`,
        );
        circle.addTo(group);
        bounds.push([cell.center_lat, cell.center_lng]);
      }

      // Aggregated cluster centroids (exact private citizen points never emitted)
      for (const cl of clusters) {
        if (cl.centroid_lat === null || cl.centroid_lng === null) continue;
        const color = CATEGORY_COLORS[cl.category] ?? "#E6B85C";
        const marker = L.circleMarker([cl.centroid_lat, cl.centroid_lng], {
          radius: Math.min(18, 8 + cl.complaint_count),
          color: "#07111F",
          weight: 2,
          fillColor: color,
          fillOpacity: 0.9,
        });
        marker.bindTooltip(
          `${cl.locality_label}: ${cl.category.replaceAll("_", " ")} (${cl.complaint_count})`,
        );
        marker.on("click", () => {
          onSelectCluster?.(cl);
        });
        marker.addTo(group);
        bounds.push([cl.centroid_lat, cl.centroid_lng]);
      }

      if (bounds.length > 0) {
        map.fitBounds(bounds, { padding: [36, 36], maxZoom: 13 });
      }
    }
    void drawOverlays();
    return () => {
      cancelled = true;
    };
  }, [cells, clusters, isSimulated, onSelectCluster]);

  const hasData = cells.length > 0 || clusters.some((c) => c.centroid_lat !== null);

  return (
    <div className="space-y-3">
      <div className="relative overflow-hidden rounded-2xl border border-[#36C5F0]/30 bg-[#07111F]">
        <div
          ref={containerRef}
          aria-label="Aggregated community complaint heatmap"
          className="h-[360px] w-full sm:h-[420px]"
        />
        {!hasData && (
          <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center bg-[#07111F]/75 p-6 text-center">
            <MapPin className="mb-2 h-8 w-8 text-[#36C5F0]/70" aria-hidden="true" />
            <p className="text-sm font-semibold text-[#F4F7FC]">
              No aggregated hotspots meet the privacy threshold
            </p>
            <p className="mt-1 max-w-sm text-xs text-[#A9B8CC]">
              Areas with fewer than 5 distinct reports are automatically suppressed to protect
              citizen privacy.
            </p>
          </div>
        )}
        {tileError && (
          <div className="absolute bottom-3 left-3 right-3 flex items-center gap-2 rounded-lg border border-[#E6B85C]/40 bg-[#07111F]/90 px-3 py-2 text-xs text-[#E6B85C]">
            <ShieldAlert className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>
              Base map tiles unavailable offline — aggregated hotspot overlays remain computed by
              the backend.
            </span>
          </div>
        )}
      </div>

      {/* Accessible Legend */}
      <div className="flex flex-wrap gap-3 text-xs text-[#A9B8CC]" aria-label="Map category legend">
        {Object.entries(CATEGORY_COLORS)
          .slice(0, 7)
          .map(([cat, color]) => (
            <span key={cat} className="inline-flex items-center gap-1.5">
              <span
                className="h-3 w-3 rounded-full border border-white/20"
                style={{ backgroundColor: color }}
                aria-hidden="true"
              />
              <span className="capitalize">{cat.replaceAll("_", " ")}</span>
            </span>
          ))}
      </div>
    </div>
  );
}
