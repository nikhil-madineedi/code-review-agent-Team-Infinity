export default function SeverityBadge({ severity }) {
  const normalized = (severity || 'Medium').toLowerCase();
  const className =
    normalized === 'critical'
      ? 'badge-critical'
      : normalized === 'high'
        ? 'badge-high'
        : normalized === 'low'
          ? 'badge-low'
          : 'badge-medium';

  return <span className={`badge ${className}`}>{severity}</span>;
}
