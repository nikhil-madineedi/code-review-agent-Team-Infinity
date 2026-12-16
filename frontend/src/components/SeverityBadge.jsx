// Map severity names to CSS badge classes so every level has a consistent color.
const SEVERITY_CLASS_MAP = {
  critical: 'badge-critical',
  high: 'badge-high',
  medium: 'badge-medium',
  low: 'badge-low',
};

export default function SeverityBadge({ severity }) {
  const normalized = (severity || 'Medium').toLowerCase();
  const className = SEVERITY_CLASS_MAP[normalized] || 'badge-medium';

  return <span className={`badge ${className}`}>{severity}</span>;
}
