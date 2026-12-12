function normalizeTerm(value) {
  return String(value || '')
    .toLowerCase()
    .replace(/[_-]+/g, ' ')
    .replace(/[^a-z0-9+#.]+/g, ' ')
    .trim()
    .replace(/\s+/g, ' ');
}

function skillTerms(skill) {
  const forms = [skill.label, skill.id]
    .filter((value) => typeof value === 'string' && value.trim());
  const terms = new Set();
  forms.forEach((form) => {
    const normalized = normalizeTerm(form);
    if (normalized) terms.add(normalized);
    form.split(/[&/]| \band\b/gi).forEach((part) => {
      const term = normalizeTerm(part);
      if (term.length > 1) terms.add(term);
    });
  });
  return [...terms];
}

function containsPhrase(text, phrase) {
  const normalizedText = ` ${normalizeTerm(text)} `;
  return normalizedText.includes(` ${phrase} `);
}

export function getGitHubSkillEvidence(skills, repositories) {
  const skillList = Array.isArray(skills) ? skills : [];
  const repositoryList = Array.isArray(repositories) ? repositories : [];

  return skillList
    .filter((skill) => skill && typeof skill.id === 'string')
    .map((skill) => {
      const terms = skillTerms(skill);
      const evidence = repositoryList.flatMap((repository) => {
        if (!repository || typeof repository !== 'object') return [];
        const signals = [];

        if (typeof repository.language === 'string') {
          const language = normalizeTerm(repository.language);
          if (terms.includes(language)) {
            signals.push({ type: 'Primary language', value: repository.language });
          }
        }

        const matchingTopics = (Array.isArray(repository.topics) ? repository.topics : [])
          .filter((topic) => terms.includes(normalizeTerm(topic)));
        matchingTopics.forEach((topic) => {
          signals.push({ type: 'GitHub topic', value: topic });
        });

        if (terms.some((term) => containsPhrase(repository.name, term))) {
          signals.push({ type: 'Repository name', value: repository.name });
        }
        if (terms.some((term) => containsPhrase(repository.description, term))) {
          signals.push({ type: 'Description', value: repository.description });
        }

        return signals.length ? [{ repository, signals }] : [];
      });

      return {
        skill: {
          id: skill.id,
          label: typeof skill.label === 'string' && skill.label.trim()
            ? skill.label
            : skill.id
        },
        evidence
      };
    });
}
