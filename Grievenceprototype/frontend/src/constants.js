export const CATEGORY_LABELS = {
  safety: "Electrical safety",
  outage: "Power outage",
  power_quality: "Voltage / power quality",
  billing: "Billing",
  meter: "Meter",
  connection: "Connection",
  other: "Other",
};

export const STATUS_LABELS = {
  received: "Received",
  under_review: "Under review",
  assigned: "Assigned",
  in_progress: "In progress",
  resolved: "Resolved",
  closed: "Closed",
  reopened: "Reopened",
};

export function formatDate(value, options = {}) {
  if (!value) return "Not available";
  return new Intl.DateTimeFormat("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    ...options,
  }).format(new Date(value));
}

export function formatHours(value) {
  if (value == null) return "Awaiting data";
  if (value < 24) return `${Math.round(value)} hrs`;
  const days = value / 24;
  return `${days < 10 ? days.toFixed(1) : Math.round(days)} days`;
}
