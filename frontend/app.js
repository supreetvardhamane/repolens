/* ==========================================================================
   RepoLens — Frontend Application Logic
   ========================================================================== */

(function() {
  'use strict';

  // Constants
  const API_BASE = '/api';
  const SCORE_RING_CIRCUMFERENCE = 2 * Math.PI * 52; // ~326.73

  // State
  let currentData = null;
  let loadingStepTimeouts = [];

  // Utility Functions
  function escapeHtml(str) {
    if (str === null || str === undefined) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  function formatDate(isoString) {
    if (!isoString) return '';
    try {
      const date = new Date(isoString);
      const now = new Date();
      const diffDays = Math.floor((now - date) / (1000 * 60 * 60 * 24));
      
      if (diffDays < 1) return 'today';
      if (diffDays === 1) return 'yesterday';
      if (diffDays < 30) return `${diffDays} days ago`;
      if (diffDays < 365) {
        const months = Math.floor(diffDays / 30);
        return `${months} ${months === 1 ? 'month' : 'months'} ago`;
      }
      const years = Math.floor(diffDays / 365);
      return `${years} ${years === 1 ? 'year' : 'years'} ago`;
    } catch (e) {
      return isoString;
    }
  }

  function formatAccountAge(days) {
    if (!days || days <= 0) return 'New account';
    const years = Math.floor(days / 365);
    const months = Math.floor((days % 365) / 30);
    
    if (years > 0 && months > 0) return `${years}y ${months}m old`;
    if (years > 0) return `${years} ${years === 1 ? 'year' : 'years'} old`;
    if (months > 0) return `${months} ${months === 1 ? 'month' : 'months'} old`;
    return `${days} days old`;
  }

  function getScoreCssVar(score) {
    if (score >= 80) return 'var(--color-success)';
    if (score >= 60) return 'var(--accent-primary)';
    if (score >= 40) return 'var(--color-warning)';
    return 'var(--color-danger)';
  }

  function getVerdictClass(score) {
    if (score >= 80) return 'verdict--excellent';
    if (score >= 60) return 'verdict--good';
    if (score >= 40) return 'verdict--fair';
    return 'verdict--poor';
  }

  // Section Management
  function showSection(sectionId) {
    ['landing-section', 'loading-section', 'error-section', 'dashboard-section'].forEach(id => {
      const el = document.getElementById(id);
      if (el) {
        if (id === sectionId) {
          el.classList.remove('hidden');
        } else {
          el.classList.add('hidden');
        }
      }
    });
  }

  // Theme Management
  function initTheme() {
    const savedTheme = localStorage.getItem('repolens-theme');
    if (savedTheme) {
      document.documentElement.setAttribute('data-theme', savedTheme);
      updateThemeIcons(savedTheme);
    } else {
      const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
      const theme = prefersDark ? 'dark' : 'light';
      document.documentElement.setAttribute('data-theme', theme);
      updateThemeIcons(theme);
    }
  }

  function toggleTheme() {
    const current = document.documentElement.getAttribute('data-theme');
    const next = current === 'light' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', next);
    localStorage.setItem('repolens-theme', next);
    updateThemeIcons(next);
  }

  function updateThemeIcons(theme) {
    const sunIcon = document.querySelector('.theme-icon-sun');
    const moonIcon = document.querySelector('.theme-icon-moon');
    if (theme === 'light') {
      if (sunIcon) sunIcon.classList.add('hidden');
      if (moonIcon) moonIcon.classList.remove('hidden');
    } else {
      if (sunIcon) sunIcon.classList.remove('hidden');
      if (moonIcon) moonIcon.classList.add('hidden');
    }
  }

  // Loading Steps Animation
  function clearLoadingStepTimeouts() {
    loadingStepTimeouts.forEach(t => clearTimeout(t));
    loadingStepTimeouts = [];
  }

  function setStepState(stepName, state) {
    const stepEl = document.querySelector(`.loading__step[data-step="${stepName}"]`);
    if (!stepEl) return;
    
    stepEl.classList.remove('loading__step--pending', 'loading__step--active', 'loading__step--done');
    stepEl.classList.add(`loading__step--${state}`);

    const iconEl = stepEl.querySelector('.loading__step-icon');
    if (iconEl) {
      if (state === 'done') {
        iconEl.textContent = '✓';
      } else if (state === 'active') {
        iconEl.textContent = '●';
      } else {
        iconEl.textContent = '';
      }
    }
  }

  function resetLoadingSteps() {
    clearLoadingStepTimeouts();
    ['profile', 'repos', 'structure', 'readme', 'commits', 'score'].forEach(step => {
      setStepState(step, 'pending');
    });
  }

  function simulateLoadingProgress() {
    resetLoadingSteps();
    
    setStepState('profile', 'active');
    
    loadingStepTimeouts.push(setTimeout(() => {
      setStepState('profile', 'done');
      setStepState('repos', 'active');
    }, 400));

    loadingStepTimeouts.push(setTimeout(() => {
      setStepState('repos', 'done');
      setStepState('structure', 'active');
    }, 900));

    loadingStepTimeouts.push(setTimeout(() => {
      setStepState('structure', 'done');
      setStepState('readme', 'active');
    }, 1500));

    loadingStepTimeouts.push(setTimeout(() => {
      setStepState('readme', 'done');
      setStepState('commits', 'active');
    }, 2100));

    loadingStepTimeouts.push(setTimeout(() => {
      setStepState('commits', 'done');
      setStepState('score', 'active');
    }, 2700));
  }

  function completeAllLoadingSteps() {
    clearLoadingStepTimeouts();
    ['profile', 'repos', 'structure', 'readme', 'commits', 'score'].forEach(step => {
      setStepState(step, 'done');
    });
  }

  // Error State Display
  function showError(title, message) {
    clearLoadingStepTimeouts();
    document.getElementById('error-title').textContent = title;
    document.getElementById('error-message').textContent = message;
    showSection('error-section');
  }

  // API Call & Analysis Trigger
  async function analyzeUser(username) {
    showSection('loading-section');
    simulateLoadingProgress();

    try {
      const response = await fetch(`${API_BASE}/analyze?username=${encodeURIComponent(username)}`);
      const data = await response.json();

      if (!response.ok) {
        if (response.status === 404) {
          showError('User Not Found', `GitHub profile "@${escapeHtml(username)}" does not exist. Check spelling and try again.`);
        } else if (response.status === 403) {
          showError('Rate Limit Exceeded', 'GitHub API rate limit reached. Ensure GITHUB_TOKEN is set in backend/.env or wait a short while.');
        } else {
          showError('Analysis Error', data.detail || 'Failed to process GitHub profile. Please try again.');
        }
        return;
      }

      currentData = data;
      completeAllLoadingSteps();

      // Brief delay to allow completed steps animation
      setTimeout(() => {
        renderDashboard(data);
      }, 350);

    } catch (err) {
      showError('Connection Failure', 'Could not connect to the RepoLens server. Please check backend execution.');
    }
  }

  // Dashboard Rendering
  function renderDashboard(data) {
    renderProfile(data);
    renderScoreOverview(data);
    renderImprovements(data);
    renderReposList(data);
    showSection('dashboard-section');
  }

  // Profile Rendering
  function renderProfile(data) {
    const profile = data.profile || {};
    const avatarEl = document.getElementById('profile-avatar');
    avatarEl.src = profile.avatar_url || 'https://github.githubassets.com/images/modules/logos_page/GitHub-Mark.png';
    avatarEl.alt = `${profile.name || data.username}'s avatar`;

    document.getElementById('profile-name').textContent = profile.name || data.username;
    document.getElementById('profile-username').textContent = `@${data.username}`;

    const bioEl = document.getElementById('profile-bio');
    if (profile.bio) {
      bioEl.textContent = profile.bio;
      bioEl.classList.remove('hidden');
    } else {
      bioEl.classList.add('hidden');
    }

    const statsEl = document.getElementById('profile-stats');
    statsEl.innerHTML = `
      <span class="profile__stat">${profile.public_repos || 0} Repositories</span>
      <span class="profile__stat">${profile.followers || 0} Followers</span>
      <span class="profile__stat">${formatAccountAge(profile.account_age_days)}</span>
    `;
  }

  // Score Overview Rendering
  function renderScoreOverview(data) {
    const score = data.developer_score || 0;
    const repos = data.repos || [];

    // Animate score ring SVG fill
    animateScoreRing(score);

    // Count up number animation
    animateCountUp('score-value', score);

    // Verdict text
    const verdictEl = document.getElementById('score-verdict');
    verdictEl.className = `score-verdict ${getVerdictClass(score)}`;
    verdictEl.textContent = generateVerdictText(score, repos);

    // Score breakdown bars
    renderScoreBreakdown(repos);
  }

  function generateVerdictText(score, repos) {
    if (!repos || repos.length === 0) return 'No public repositories found for this account.';
    if (score >= 80) return 'Strong profile! Repositories exhibit clean structure, clear documentation, and consistent activity.';
    if (score >= 60) return 'Solid foundation with key areas to polish. Focus on the priority recommendations below.';
    if (score >= 40) return 'Fair standing. Documentation and repository structure improvements will yield high score gains.';
    return 'Significant improvements needed. Start by adding READMEs, license files, and organizing source code.';
  }

  function animateScoreRing(score) {
    const circle = document.getElementById('score-ring-fill');
    if (!circle) return;

    const offset = SCORE_RING_CIRCUMFERENCE - (score / 100) * SCORE_RING_CIRCUMFERENCE;
    circle.style.stroke = getScoreCssVar(score);

    requestAnimationFrame(() => {
      circle.style.strokeDashoffset = offset;
    });
  }

  function animateCountUp(elementId, target) {
    const el = document.getElementById(elementId);
    if (!el) return;

    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      el.textContent = target;
      return;
    }

    let current = 0;
    const duration = 750;
    const startTime = performance.now();

    function step(timestamp) {
      const elapsed = timestamp - startTime;
      const progress = Math.min(elapsed / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      current = Math.round(eased * target);
      el.textContent = current;
      if (progress < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  function renderScoreBreakdown(repos) {
    const breakdownEl = document.getElementById('score-breakdown');
    if (!breakdownEl) return;

    if (!repos || repos.length === 0) {
      breakdownEl.innerHTML = '';
      return;
    }

    const avgStruct = Math.round(repos.reduce((s, r) => s + (r.structure_score || 0), 0) / repos.length);
    const avgReadme = Math.round(repos.reduce((s, r) => s + (r.readme_score || 0), 0) / repos.length);
    const avgCommit = Math.round(repos.reduce((s, r) => s + (r.commit_quality_score || 0), 0) / repos.length);
    const avgActivity = Math.round(repos.reduce((s, r) => s + (r.activity_score || 0), 0) / repos.length);

    breakdownEl.innerHTML = [
      createScoreBar('Structure', avgStruct),
      createScoreBar('README', avgReadme),
      createScoreBar('Commits', avgCommit),
      createScoreBar('Activity', avgActivity),
    ].join('');

    requestAnimationFrame(() => {
      breakdownEl.querySelectorAll('.score-bar__fill').forEach(bar => {
        bar.style.width = bar.dataset.width;
      });
    });
  }

  function createScoreBar(label, value) {
    const color = getScoreCssVar(value);
    return `
      <div class="score-bar">
        <div class="score-bar__header">
          <span class="score-bar__label">${escapeHtml(label)}</span>
          <span class="score-bar__value">${value}</span>
        </div>
        <div class="score-bar__track">
          <div class="score-bar__fill" data-width="${value}%" style="width: 0%; background-color: ${color};"></div>
        </div>
      </div>
    `;
  }

  // Priority Improvements Generation
  function renderImprovements(data) {
    const repos = data.repos || [];
    const improvements = generateImprovements(repos);
    const listEl = document.getElementById('improvements-list');
    const sectionEl = document.getElementById('improvements-section');

    if (!listEl || !sectionEl) return;

    if (improvements.length === 0) {
      sectionEl.classList.add('hidden');
      return;
    }

    sectionEl.classList.remove('hidden');
    listEl.innerHTML = improvements.map((imp, i) => `
      <div class="improvement-card">
        <div class="improvement-card__header">
          <span class="improvement-card__number">#${i + 1}</span>
          <span class="improvement-card__priority improvement-card__priority--${imp.priority}">${imp.priority === 'high' ? 'High Impact' : 'Medium Impact'}</span>
        </div>
        <h4 class="improvement-card__title">${escapeHtml(imp.title)}</h4>
        <p class="improvement-card__description">${escapeHtml(imp.description)}</p>
      </div>
    `).join('');
  }

  function generateImprovements(repos) {
    const improvements = [];
    if (!repos || repos.length === 0) return improvements;

    // 1. Missing tests
    const missingTests = repos.filter(r => 
      r.failed_structure_signals && r.failed_structure_signals.includes('Has a tests folder')
    );
    if (missingTests.length > 0) {
      improvements.push({
        priority: 'high',
        title: `Add test directories to ${missingTests.length} ${missingTests.length === 1 ? 'repository' : 'repositories'}`,
        description: `Automated tests show engineering craft. ${missingTests.slice(0, 3).map(r => r.name).join(', ')}${missingTests.length > 3 ? ' and others' : ''} ${missingTests.length === 1 ? 'is' : 'are'} missing a tests/ or test/ folder.`
      });
    }

    // 2. Weak/Missing READMEs
    const poorReadme = repos.filter(r => (r.readme_score || 0) < 50);
    if (poorReadme.length > 0) {
      improvements.push({
        priority: 'high',
        title: `Improve README documentation`,
        description: `${poorReadme.length} ${poorReadme.length === 1 ? 'repository has' : 'repositories have'} weak or missing README files. Add setup instructions, usage examples, and tech stack details.`
      });
    }

    // 3. Low effort commit messages
    const totalLowEffort = repos.reduce((sum, r) => sum + (r.low_effort_commits ? r.low_effort_commits.length : 0), 0);
    if (totalLowEffort > 0) {
      improvements.push({
        priority: totalLowEffort >= 5 ? 'high' : 'medium',
        title: `Clean up commit message hygiene`,
        description: `Detected ${totalLowEffort} low-effort commit messages (e.g. "fix", "update", "wip"). Use action-oriented prefix verbs like "Add", "Fix", "Refactor".`
      });
    }

    // 4. Missing LICENSE
    const missingLicense = repos.filter(r => 
      r.failed_structure_signals && r.failed_structure_signals.includes('Has LICENSE')
    );
    if (missingLicense.length > 0) {
      improvements.push({
        priority: 'medium',
        title: `Add LICENSE to ${missingLicense.length} ${missingLicense.length === 1 ? 'repository' : 'repositories'}`,
        description: `A clear open-source LICENSE specifies reuse rights and marks projects as production-ready.`
      });
    }

    // 5. Missing .gitignore
    const missingGitignore = repos.filter(r =>
      r.failed_structure_signals && r.failed_structure_signals.includes('Has .gitignore')
    );
    if (missingGitignore.length > 0) {
      improvements.push({
        priority: 'medium',
        title: `Add .gitignore to ${missingGitignore.length} ${missingGitignore.length === 1 ? 'repository' : 'repositories'}`,
        description: `A .gitignore avoids accidentally committing build artifacts, dependencies, and environment files.`
      });
    }

    return improvements.slice(0, 5);
  }

  // Repository List & Expandable Cards
  function renderReposList(data) {
    const repos = data.repos || [];
    const countEl = document.getElementById('repos-count');
    if (countEl) {
      countEl.textContent = `${repos.length} ${repos.length === 1 ? 'repository' : 'repositories'}`;
    }

    const listEl = document.getElementById('repos-list');
    if (!listEl) return;

    if (repos.length === 0) {
      listEl.innerHTML = `
        <div class="error-state" style="margin:0; max-width:100%;">
          <h3 class="error-state__title">No public repositories</h3>
          <p class="error-state__message">This account has no public repositories available for analysis.</p>
        </div>
      `;
      return;
    }

    listEl.innerHTML = repos.map((repo, idx) => createRepoCard(repo, idx === 0)).join('');

    // Attach click and keyboard listeners for expand/collapse
    listEl.querySelectorAll('.repo-card__header').forEach(header => {
      header.addEventListener('click', () => {
        const card = header.closest('.repo-card');
        card.classList.toggle('is-expanded');
        header.setAttribute('aria-expanded', card.classList.contains('is-expanded'));
      });

      header.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          const card = header.closest('.repo-card');
          card.classList.toggle('is-expanded');
          header.setAttribute('aria-expanded', card.classList.contains('is-expanded'));
        }
      });
    });
  }

  function createRepoCard(repo, expandedByDefault) {
    const scoreColor = getScoreCssVar(repo.repo_score);
    const recencyBand = repo.recency_band || 'Active';
    const bandClass = recencyBand === 'Active' ? 'repo-card__badge--active' :
                      recencyBand === 'Cooling' ? 'repo-card__badge--cooling' : 'repo-card__badge--stale';

    const badges = [
      repo.is_fork ? '<span class="repo-card__badge repo-card__badge--fork">Fork</span>' : '',
      `<span class="repo-card__badge ${bandClass}">${escapeHtml(recencyBand)}</span>`
    ].filter(Boolean).join('');

    const missingReadme = repo.missing_readme_sections || [];
    const failedStruct = repo.failed_structure_signals || [];
    const lowCommits = repo.low_effort_commits || [];

    const issueCount = missingReadme.length + failedStruct.length + lowCommits.length;

    return `
      <div class="repo-card ${expandedByDefault ? 'is-expanded' : ''}">
        <div class="repo-card__header" tabindex="0" role="button" aria-expanded="${expandedByDefault}" aria-label="Expand details for ${escapeHtml(repo.name)}">
          <div class="repo-card__left">
            <div class="repo-card__title-row">
              <a href="${escapeHtml(repo.html_url || '#')}" class="repo-card__name" target="_blank" rel="noopener noreferrer" onclick="event.stopPropagation()">${escapeHtml(repo.name)}</a>
              ${badges}
            </div>
            <div class="repo-card__meta">
              ${repo.language ? `<span>${escapeHtml(repo.language)}</span>` : ''}
              ${repo.stars > 0 ? `<span>★ ${repo.stars}</span>` : ''}
              ${repo.forks > 0 ? `<span>⑂ ${repo.forks}</span>` : ''}
              ${issueCount > 0 ? `<span class="repo-card__issues">${issueCount} ${issueCount === 1 ? 'flag' : 'flags'}</span>` : ''}
            </div>
          </div>
          <div class="repo-card__right">
            <span class="repo-card__score" style="color: ${scoreColor}">${repo.repo_score}</span>
            <svg class="repo-card__expand-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <polyline points="6 9 12 15 18 9"></polyline>
            </svg>
          </div>
        </div>

        <div class="repo-detail">
          <div class="repo-detail__scores">
            ${createSubScoreCard('Structure', repo.structure_score)}
            ${createSubScoreCard('README', repo.readme_score)}
            ${createSubScoreCard('Commits', repo.commit_quality_score)}
            ${createSubScoreCard('Activity', repo.activity_score)}
          </div>

          ${repo.description ? `<p class="repo-detail__description">${escapeHtml(repo.description)}</p>` : ''}

          ${renderRepoFeedback(repo)}

          <div class="repo-detail__footer">
            <span>${repo.last_pushed ? 'Last pushed ' + formatDate(repo.last_pushed) : ''}</span>
            <a href="${escapeHtml(repo.html_url || '#')}" class="repo-detail__link" target="_blank" rel="noopener noreferrer">View Repository &rarr;</a>
          </div>
        </div>
      </div>
    `;
  }

  function createSubScoreCard(label, value) {
    const val = value !== undefined && value !== null ? value : 100;
    const color = getScoreCssVar(val);
    return `
      <div class="repo-detail__score-card">
        <span class="repo-detail__score-label">${escapeHtml(label)}</span>
        <span class="repo-detail__score-value" style="color:${color}">${val}</span>
      </div>
    `;
  }

  function renderRepoFeedback(repo) {
    let html = '';

    // Missing README sections
    if (repo.missing_readme_sections && repo.missing_readme_sections.length > 0) {
      html += `
        <div class="feedback-section">
          <h5 class="feedback-section__title">Missing from README</h5>
          <div class="feedback-tags">
            ${repo.missing_readme_sections.map(item => `<span class="tag tag--danger">✕ ${escapeHtml(item)}</span>`).join('')}
          </div>
        </div>
      `;
    }

    // Structure signals failed
    if (repo.failed_structure_signals && repo.failed_structure_signals.length > 0) {
      html += `
        <div class="feedback-section">
          <h5 class="feedback-section__title">Structure Improvements</h5>
          <div class="feedback-tags">
            ${repo.failed_structure_signals.map(item => `<span class="tag tag--warning">✕ ${escapeHtml(item)}</span>`).join('')}
          </div>
        </div>
      `;
    }

    // Low effort commits
    if (repo.low_effort_commits && repo.low_effort_commits.length > 0) {
      html += `
        <div class="feedback-section">
          <h5 class="feedback-section__title">Low-Effort Commit Messages</h5>
          <div class="feedback-tags">
            ${repo.low_effort_commits.map(msg => `<span class="tag tag--warning">⚠ "${escapeHtml(msg)}"</span>`).join('')}
          </div>
        </div>
      `;
    }

    if (!html) {
      html = `
        <div class="feedback-section">
          <div class="feedback-tags">
            <span class="tag tag--success">✓ Well-structured repository</span>
          </div>
        </div>
      `;
    }

    return html;
  }

  // Initialization & Event Listeners
  function init() {
    initTheme();

    const form = document.getElementById('analyze-form');
    if (form) {
      form.addEventListener('submit', (e) => {
        e.preventDefault();
        const usernameInput = document.getElementById('username-input');
        const username = usernameInput ? usernameInput.value.trim() : '';
        if (username) analyzeUser(username);
      });
    }

    const themeBtn = document.getElementById('theme-toggle');
    if (themeBtn) {
      themeBtn.addEventListener('click', toggleTheme);
    }

    const retryBtn = document.getElementById('error-retry');
    if (retryBtn) {
      retryBtn.addEventListener('click', () => {
        showSection('landing-section');
        const input = document.getElementById('username-input');
        if (input) input.focus();
      });
    }

    const newAnalysisBtn = document.getElementById('new-analysis-button');
    if (newAnalysisBtn) {
      newAnalysisBtn.addEventListener('click', () => {
        showSection('landing-section');
        const input = document.getElementById('username-input');
        if (input) {
          input.value = '';
          input.focus();
        }
      });
    }

    // Support URL query parameter ?username=...
    const urlParams = new URLSearchParams(window.location.search);
    const queryUsername = urlParams.get('username');
    if (queryUsername) {
      const input = document.getElementById('username-input');
      if (input) input.value = queryUsername;
      analyzeUser(queryUsername);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

})();
