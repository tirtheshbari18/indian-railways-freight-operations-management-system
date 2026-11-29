import { useEffect, useRef } from "react";
import L from "leaflet";
import type { DfcCorridor, DfcStation, FreightTrain, TrackSection } from "../types";

export function DfcCorridorMap({
  corridor,
  stations,
  sections,
  trains,
  proposedStations = [],
  proposedSections = [],
  highlightCode,
  mapColor,
}: {
  corridor: DfcCorridor;
  stations: DfcStation[];
  sections: TrackSection[];
  trains: FreightTrain[];
  proposedStations?: DfcStation[];
  proposedSections?: TrackSection[];
  highlightCode?: string;
  mapColor: string;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);

  useEffect(() => {
    if (!containerRef.current || stations.length === 0) return;

    if (!mapRef.current) {
      const mid = stations[Math.floor(stations.length / 2)];
      mapRef.current = L.map(containerRef.current).setView([mid.latitude, mid.longitude], 5);
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors | DFCCIL Network View (Simulated)",
        maxZoom: 18,
      }).addTo(mapRef.current);
    }

    const map = mapRef.current;
    const layer = L.layerGroup().addTo(map);

    // Operational sections
    sections.forEach((sec) => {
      if (!sec.from_station || !sec.to_station) return;
      const color =
        sec.congestion_level === "HIGH"
          ? "#dc2626"
          : sec.congestion_level === "MODERATE"
            ? "#d97706"
            : mapColor;
      L.polyline(
        [
          [sec.from_station.latitude, sec.from_station.longitude],
          [sec.to_station.latitude, sec.to_station.longitude],
        ],
        { color, weight: 4, opacity: 0.85 }
      )
        .bindTooltip(
          `<strong>${sec.section_name}</strong> (${sec.distance_km} km)<br/>
          Max Speed: ${sec.max_speed_kmph} km/h | Axle: ${sec.max_axle_load_tonnes}t<br/>
          Congestion: ${sec.congestion_level} (${sec.current_occupancy_trains} trains)`
        )
        .addTo(layer);
    });

    // Proposed / Planning layer sections (dashed purple/grey, clearly separated)
    proposedSections.forEach((sec) => {
      if (!sec.from_station || !sec.to_station) return;
      L.polyline(
        [
          [sec.from_station.latitude, sec.from_station.longitude],
          [sec.to_station.latitude, sec.to_station.longitude],
        ],
        { color: "#7c3aed", weight: 3, dashArray: "6, 8", opacity: 0.7 }
      )
        .bindTooltip(
          `<strong>[PROPOSED PLANNING LAYER]</strong> ${sec.section_name} (${sec.distance_km} km)`
        )
        .addTo(layer);
    });

    // Stations
    const allStations = [...stations, ...proposedStations];
    allStations.forEach((s) => {
      const isProposed = s.section_status === "PROPOSED";
      const isHighlighted =
        highlightCode && s.station_code.toLowerCase().includes(highlightCode.toLowerCase());
      const marker = L.circleMarker([s.latitude, s.longitude], {
        radius: isHighlighted ? 11 : s.station_type === "DFC_JUNCTION" ? 8 : 6,
        color: isHighlighted ? "#facc15" : "#0f172a",
        weight: isHighlighted ? 3 : 1.5,
        fillColor: isProposed ? "#7c3aed" : mapColor,
        fillOpacity: 0.95,
      });
      marker.bindPopup(
        `<div style="font-size:12px;">
          <strong>${s.station_code}</strong> — ${s.station_name}<br/>
          Chainage: ${s.chainage_km} km | Type: ${s.station_type}<br/>
          Status: <strong>${s.section_status}</strong><br/>
          Loops: ${s.loop_lines_count} (${s.max_train_length_m}m max)<br/>
          ${s.ir_interchange_code ? `IR Interchange: ${s.ir_interchange_code}<br/>` : ""}
          ${s.has_ohe_substation ? "⚡ OHE Substation " : ""}
          ${s.has_maintenance_depot ? "🔧 Maint Depot" : ""}
        </div>`
      );
      marker.addTo(layer);
    });

    // Simulated live freight train markers
    trains.forEach((tr) => {
      const st = tr.current_station || tr.origin_station;
      if (!st) return;
      L.circleMarker([st.latitude + 0.08, st.longitude + 0.08], {
        radius: 7,
        color: "#ffffff",
        weight: 2,
        fillColor: tr.status === "DETAINED" ? "#e11d48" : "#16a34a",
        fillOpacity: 1,
      })
        .bindTooltip(
          `🚂 ${tr.train_number} (${tr.status}) — ${tr.current_speed_kmph} km/h [SIMULATED]`
        )
        .addTo(layer);
    });

    const bounds = L.latLngBounds(allStations.map((s) => [s.latitude, s.longitude]));
    if (bounds.isValid()) {
      map.fitBounds(bounds.pad(0.15));
    }

    return () => {
      layer.remove();
    };
  }, [corridor, stations, sections, trains, proposedStations, proposedSections, highlightCode, mapColor]);

  useEffect(() => {
    return () => {
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
      }
    };
  }, []);

  return (
    <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden">
      <div className="px-4 py-2.5 border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 flex flex-wrap items-center justify-between gap-2 text-xs">
        <div>
          <span className="font-bold text-slate-900 dark:text-white">{corridor.name}</span>
          <span className="ml-2 text-slate-500">
            ~{corridor.total_length_km} km • {corridor.traction_system} • {corridor.max_axle_load_tonnes}t axle
          </span>
        </div>
        <span className="rounded bg-emerald-100 text-emerald-900 px-2 py-0.5 text-[10px] font-bold">
          {corridor.status}
        </span>
      </div>
      <div ref={containerRef} className="h-80 w-full" />
    </div>
  );
}
