import { useEffect, useRef } from "react";
import L from "leaflet";
import type { Consignment, Terminal } from "../types";

export function TerminalMap({
  terminals,
  consignments,
}: {
  terminals: Terminal[];
  consignments: Consignment[];
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;

    if (!mapRef.current) {
      mapRef.current = L.map(containerRef.current).setView([22.5, 79.5], 5);
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors | Demo Terminal Coordinates",
        maxZoom: 18,
      }).addTo(mapRef.current);
    }

    const map = mapRef.current;
    const layerGroup = L.layerGroup().addTo(map);

    terminals.forEach((t) => {
      const util = t.utilization_pct ?? 0;
      const color = util >= 80 ? "#dc2626" : util >= 50 ? "#d97706" : "#0284c7";
      const marker = L.circleMarker([t.latitude, t.longitude], {
        radius: 9,
        color: "#0f172a",
        weight: 1.5,
        fillColor: color,
        fillOpacity: 0.9,
      });
      marker.bindPopup(
        `<div style="font-size:12px;">
          <strong>${t.code}</strong> — ${t.name}<br/>
          Zone: ${t.zone_code} / Div: ${t.division_code}<br/>
          Active Rakes: ${t.active_rakes_count ?? 0}/${t.capacity_rakes} (${util}%)<br/>
          <em>Synthetic Demo Coordinates</em>
        </div>`
      );
      marker.addTo(layerGroup);
    });

    // Draw active corridor polylines for IN_TRANSIT / LOADING / DETAINED consignments
    consignments
      .filter((c) => c.origin_terminal && c.destination_terminal && c.status !== "CANCELLED")
      .slice(0, 12)
      .forEach((c) => {
        if (!c.origin_terminal || !c.destination_terminal) return;
        const isDetained = c.status === "DETAINED";
        L.polyline(
          [
            [c.origin_terminal.latitude, c.origin_terminal.longitude],
            [c.destination_terminal.latitude, c.destination_terminal.longitude],
          ],
          {
            color: isDetained ? "#e11d48" : c.status === "IN_TRANSIT" ? "#0369a1" : "#64748b",
            weight: c.status === "IN_TRANSIT" ? 2.5 : 1.5,
            dashArray: c.status === "IN_TRANSIT" ? undefined : "5, 6",
            opacity: 0.7,
          }
        )
          .bindTooltip(`${c.rr_number}: ${c.origin_terminal.code} → ${c.destination_terminal.code} (${c.status})`)
          .addTo(layerGroup);
      });

    return () => {
      layerGroup.remove();
    };
  }, [terminals, consignments]);

  useEffect(() => {
    return () => {
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
      }
    };
  }, []);

  return (
    <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
      <div className="px-4 py-2.5 border-b border-slate-200 flex flex-wrap items-center justify-between gap-2 bg-slate-50">
        <span className="text-xs font-semibold text-slate-700">
          Freight Corridor & Terminal Map (Illustrative Demo Coordinates)
        </span>
        <div className="flex items-center gap-3 text-[11px] text-slate-600">
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded-full bg-sky-600 inline-block" /> Normal Load
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded-full bg-amber-600 inline-block" /> Busy (&ge;50%)
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded-full bg-red-600 inline-block" /> Congested (&ge;80%)
          </span>
        </div>
      </div>
      <div ref={containerRef} className="h-80 w-full" />
    </div>
  );
}
