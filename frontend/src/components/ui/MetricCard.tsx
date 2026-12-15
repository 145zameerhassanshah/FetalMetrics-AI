
import type { ReactNode } from "react";

type MetricCardProps = {
  label: string;
  value: string;
  note: string;
  icon: ReactNode;
};

export function MetricCard({
  label,
  value,
  note,
  icon,
}: MetricCardProps) {
  return (
    <article className="fm-card fm-metric">
      <div className="fm-metric-top">
        <span className="fm-metric-label">{label}</span>
        <span className="fm-metric-icon" aria-hidden="true">
          {icon}
        </span>
      </div>

      <div className="fm-metric-value">{value}</div>
      <p className="fm-metric-note">{note}</p>
    </article>
  );
}