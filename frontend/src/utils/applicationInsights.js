export const APPLICATION_STATUSES = [
  { value: 'saved', label: 'Saved' },
  { value: 'applied', label: 'Applied' },
  { value: 'interviewing', label: 'Interviewing' },
  { value: 'offer', label: 'Offer' },
  { value: 'rejected', label: 'Rejected' },
  { value: 'withdrawn', label: 'Withdrawn' }
];

export const FOLLOW_UP_AFTER_DAYS = 14;

const SUBMITTED_STATUSES = new Set(['applied', 'interviewing', 'offer', 'rejected']);
const RESPONDED_STATUSES = new Set(['interviewing', 'offer', 'rejected']);

function toEpochSeconds(value) {
  if (typeof value === 'number' && Number.isFinite(value)) return value;
  if (typeof value !== 'string' || !value.trim()) return null;

  const numeric = Number(value);
  if (Number.isFinite(numeric)) return numeric;
  const parsed = Date.parse(value);
  return Number.isNaN(parsed) ? null : parsed / 1000;
}

export function getApplicationInsights(applications, nowSeconds = Date.now() / 1000) {
  const items = Array.isArray(applications) ? applications : [];
  const statusCounts = Object.fromEntries(
    APPLICATION_STATUSES.map(({ value }) => [value, 0])
  );

  items.forEach((application) => {
    if (Object.hasOwn(statusCounts, application.status)) {
      statusCounts[application.status] += 1;
    }
  });

  const submittedCount = items.filter((application) =>
    SUBMITTED_STATUSES.has(application.status)
  ).length;
  const responseCount = items.filter((application) =>
    RESPONDED_STATUSES.has(application.status)
  ).length;
  const followUps = items
    .filter((application) => application.status === 'applied')
    .map((application) => {
      const appliedAt = toEpochSeconds(application.applied_at);
      if (appliedAt === null) return null;
      const daysWaiting = Math.floor((nowSeconds - appliedAt) / 86400);
      return daysWaiting >= FOLLOW_UP_AFTER_DAYS
        ? { ...application, daysWaiting }
        : null;
    })
    .filter(Boolean)
    .sort((left, right) => right.daysWaiting - left.daysWaiting);

  return {
    total: items.length,
    statusCounts,
    inProgressCount: statusCounts.saved + statusCounts.applied + statusCounts.interviewing,
    submittedCount,
    responseCount,
    responseRate: submittedCount ? Math.round((responseCount / submittedCount) * 100) : null,
    interviewCount: statusCounts.interviewing,
    offerCount: statusCounts.offer,
    followUps
  };
}
