import assert from 'node:assert/strict';
import test from 'node:test';

import {
  FOLLOW_UP_AFTER_DAYS,
  getApplicationInsights
} from '../src/utils/applicationInsights.js';

test('application insights count real stages and response rate', () => {
  const now = 2_000_000_000;
  const insights = getApplicationInsights([
    { id: 'saved', status: 'saved' },
    { id: 'applied', status: 'applied', applied_at: now - 20 * 86400 },
    { id: 'interview', status: 'interviewing', applied_at: now - 3 * 86400 },
    { id: 'rejected', status: 'rejected', applied_at: now - 9 * 86400 },
    { id: 'offer', status: 'offer', applied_at: now - 30 * 86400 },
    { id: 'withdrawn', status: 'withdrawn' }
  ], now);

  assert.equal(insights.total, 6);
  assert.equal(insights.inProgressCount, 3);
  assert.equal(insights.submittedCount, 4);
  assert.equal(insights.responseCount, 3);
  assert.equal(insights.responseRate, 75);
  assert.equal(insights.interviewCount, 1);
  assert.equal(insights.offerCount, 1);
  assert.deepEqual(insights.followUps.map(({ id }) => id), ['applied']);
});

test('follow-up suggestions exclude recent, non-applied, and undated records', () => {
  const now = 2_000_000_000;
  const insights = getApplicationInsights([
    { id: 'recent', status: 'applied', applied_at: now - (FOLLOW_UP_AFTER_DAYS - 1) * 86400 },
    { id: 'no-date', status: 'applied', applied_at: null },
    { id: 'offer', status: 'offer', applied_at: now - 40 * 86400 }
  ], now);

  assert.deepEqual(insights.followUps, []);
});

test('empty tracker has no misleading percentage', () => {
  const insights = getApplicationInsights([]);

  assert.equal(insights.total, 0);
  assert.equal(insights.responseRate, null);
  assert.deepEqual(insights.followUps, []);
});
