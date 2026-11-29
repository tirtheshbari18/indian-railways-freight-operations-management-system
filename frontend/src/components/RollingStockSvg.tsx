export function LocomotiveSvg({
  tractionType,
  classCode,
  retired,
}: {
  tractionType: string;
  classCode: string;
  retired?: boolean;
}) {
  const isTwin = classCode === "WAG-12B" || classCode === "WAG-11";
  const bodyColor = retired
    ? "#64748b"
    : tractionType === "ELECTRIC"
      ? classCode.startsWith("WAG-12")
        ? "#0369a1"
        : "#15803d"
      : "#b45309";
  const stripeColor = retired ? "#cbd5e1" : "#facc15";

  return (
    <svg
      viewBox="0 0 220 64"
      className="w-full h-14 select-none"
      aria-label={`${classCode} technical silhouette`}
    >
      {/* Track rail */}
      <line x1="4" y1="58" x2="216" y2="58" stroke="#64748b" strokeWidth="2.5" />
      {/* Pantograph for electric */}
      {tractionType === "ELECTRIC" && (
        <g stroke="#475569" strokeWidth="1.8" fill="none">
          <path d="M55 14 L65 6 L75 14" />
          <line x1="58" y1="6" x2="72" y2="6" />
          {isTwin && (
            <>
              <path d="M145 14 L155 6 L165 14" />
              <line x1="148" y1="6" x2="162" y2="6" />
            </>
          )}
        </g>
      )}
      {isTwin ? (
        <>
          <rect x="14" y="16" width="90" height="30" rx="4" fill={bodyColor} />
          <rect x="114" y="16" width="90" height="30" rx="4" fill={bodyColor} />
          <rect x="14" y="34" width="90" height="4" fill={stripeColor} />
          <rect x="114" y="34" width="90" height="4" fill={stripeColor} />
          <rect x="104" y="30" width="10" height="6" fill="#334155" />
          <rect x="20" y="21" width="14" height="9" rx="1.5" fill="#e0f2fe" />
          <rect x="184" y="21" width="14" height="9" rx="1.5" fill="#e0f2fe" />
        </>
      ) : (
        <>
          <rect x="24" y="16" width="172" height="30" rx="5" fill={bodyColor} />
          <rect x="24" y="34" width="172" height="4" fill={stripeColor} />
          <rect x="32" y="21" width="18" height="9" rx="1.5" fill="#e0f2fe" />
          <rect x="170" y="21" width="18" height="9" rx="1.5" fill="#e0f2fe" />
        </>
      )}
      {/* Bogies & wheels */}
      {[36, 52, 74, 146, 168, 184].map((cx) => (
        <circle key={cx} cx={cx} cy="52" r="5" fill="#1e293b" stroke="#94a3b8" strokeWidth="1.5" />
      ))}
    </svg>
  );
}

export function WagonSvg({ category, code }: { category: string; code: string }) {
  return (
    <svg
      viewBox="0 0 180 56"
      className="w-full h-12 select-none"
      aria-label={`${code} ${category} silhouette`}
    >
      <line x1="6" y1="50" x2="174" y2="50" stroke="#64748b" strokeWidth="2" />
      {category === "TANK" ? (
        <rect x="20" y="12" width="140" height="26" rx="13" fill="#334155" stroke="#0ea5e9" strokeWidth="1.5" />
      ) : category === "HOPPER" ? (
        <polygon points="20,12 160,12 146,38 34,38" fill="#475569" stroke="#f59e0b" strokeWidth="1.5" />
      ) : category === "FLAT" ? (
        <>
          <rect x="18" y="32" width="144" height="6" fill="#0f172a" />
          <rect x="28" y="14" width="58" height="18" fill="#0284c7" stroke="#e0f2fe" strokeWidth="1" />
          <rect x="92" y="14" width="58" height="18" fill="#0369a1" stroke="#e0f2fe" strokeWidth="1" />
        </>
      ) : category === "COVERED" ? (
        <>
          <rect x="20" y="10" width="140" height="28" rx="2" fill="#7c2d12" />
          <rect x="74" y="14" width="32" height="22" fill="#9a3412" stroke="#fed7aa" strokeWidth="1" />
        </>
      ) : category === "SPECIAL" ? (
        <>
          <rect x="18" y="12" width="144" height="26" rx="3" fill="#4338ca" />
          <line x1="22" y1="25" x2="158" y2="25" stroke="#c7d2fe" strokeWidth="1.2" />
        </>
      ) : (
        <rect x="20" y="16" width="140" height="22" fill="#1e3a8a" stroke="#93c5fd" strokeWidth="1" />
      )}
      <rect x="16" y="38" width="148" height="4" fill="#1e293b" />
      {[34, 48, 132, 146].map((cx) => (
        <circle key={cx} cx={cx} cy="45" r="4.5" fill="#0f172a" stroke="#94a3b8" strokeWidth="1.2" />
      ))}
    </svg>
  );
}
