import assert from 'node:assert/strict';
import test from 'node:test';

import { getGitHubSkillEvidence } from '../src/utils/githubSkillEvidence.js';

test('maps declared skills to explicit GitHub language, topic, and metadata signals', () => {
  const skills = [
    { id: 'python', label: 'Python' },
    { id: 'react', label: 'React' },
    { id: 'linux_git', label: 'Linux & Git' },
    { id: 'kubernetes', label: 'Kubernetes' }
  ];
  const repositories = [
    {
      name: 'career-api',
      description: 'A portfolio API.',
      language: 'Python',
      topics: ['fastapi']
    },
    {
      name: 'frontend',
      description: 'A TypeScript application.',
      language: 'TypeScript',
      topics: ['react']
    },
    {
      name: 'linux-git-labs',
      description: 'Shell practice',
      language: 'Shell',
      topics: []
    },
    {
      name: 'javascript-examples',
      description: 'JavaScript samples',
      language: 'JavaScript',
      topics: []
    }
  ];

  const result = getGitHubSkillEvidence(skills, repositories);

  assert.equal(result[0].evidence[0].signals[0].type, 'Primary language');
  assert.equal(result[1].evidence[0].signals[0].type, 'GitHub topic');
  assert.equal(result[2].evidence[0].signals[0].type, 'Repository name');
  assert.equal(result[3].evidence.length, 0);
  assert.equal(
    getGitHubSkillEvidence(
      [{ id: 'python', label: 'Python' }],
      [{ name: 'python-helper', description: 'FastAPI sample', language: null, topics: [] }]
    )[0].evidence[0].signals[0].type,
    'Repository name'
  );
});

test('uses complete terms so similar language names do not become false evidence', () => {
  const result = getGitHubSkillEvidence(
    [
      { id: 'java', label: 'Java' },
      { id: 'sql_relational', label: 'SQL' }
    ],
    [
      { name: 'javascript-app', language: 'JavaScript', description: '', topics: [] },
      { name: 'dashboard', language: 'TypeScript', description: 'A SQL reporting tool', topics: [] }
    ]
  );

  assert.deepEqual(result[0].evidence, []);
  assert.equal(result[1].evidence[0].signals[0].type, 'Description');
});

test('returns no matches for empty or malformed inputs', () => {
  assert.deepEqual(getGitHubSkillEvidence(null, null), []);
  assert.deepEqual(
    getGitHubSkillEvidence([{ id: 'python', label: 'Python' }], [null, 'invalid']),
    [{ skill: { id: 'python', label: 'Python' }, evidence: [] }]
  );
});
