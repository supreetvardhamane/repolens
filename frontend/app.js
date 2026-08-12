/* ==========================================================================
   RepoLens — Frontend Application Logic (V2 - 7-Pillar Model)
   ========================================================================== */

(function() {
  'use strict';

  // Constants
  const API_BASE = '/api';
  const SCORE_RING_CIRCUMFERENCE = 2 * Math.PI * 52; // ~326.73

  // State
  let currentData = null;
  let currentViewMode = 'developer'; // 'developer' or 'recruiter'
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

  function getClassificationBadge(classification) {
    switch (classification) {
      case 'portfolio-worthy':
        return '<span class="repo-card__badge repo-card__badge--portfolio">⭐ Portfolio-Worthy</span>';
      case 'strong':
        return '<span class="repo-card__badge repo-card__badge--active">🟢 Strong</span>';
      case 'needs-improvement':
        return '<span class="repo-card__badge repo-card__badge--cooling">🟡 Needs Work</span>';
      case 'low-quality':
        return '<span class="repo-card__badge repo-card__badge--stale">🔴 Low Quality</span>';
      case 'fork':
        return '<span class="repo-card__badge repo-card__badge--fork">📦 Fork</span>';
      case 'archived':
        return '<span class="repo-card__badge repo-card__badge--fork">🗃️ Archived</span>';
      default:
        return '';
    }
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

    const toggle = document.getElementById('view-toggle');
    if (toggle) {
      if (sectionId === 'dashboard-section') {
        toggle.classList.remove('hidden');
      } else {
        toggle.classList.add('hidden');
      }
    }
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
    ['profile', 'code', 'docs', 'testing', 'commits', 'cicd', 'score'].forEach(step => {
      setStepState(step, 'pending');
    });
  }

  function simulateLoadingProgress() {
    resetLoadingSteps();
    const steps = ['profile', 'code', 'docs', 'testing', 'commits', 'cicd', 'score'];
    steps.forEach((step, idx) => {
      loadingStepTimeouts.push(setTimeout(() => {
        if (idx > 0) setStepState(steps[idx - 1], 'done');
        setStepState(step, 'active');
      }, idx * 400));
    });
  }

  function completeAllLoadingSteps() {
    clearLoadingStepTimeouts();
    ['profile', 'code', 'docs', 'testing', 'commits', 'cicd', 'score'].forEach(step => {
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
          const resetMsg = data.rate_limit && data.rate_limit.reset_at ? ` Resets at ${formatDate(data.rate_limit.reset_at)}.` : '';
          showError('Rate Limit Exceeded', `GitHub API rate limit reached.${resetMsg} Set GITHUB_TOKEN in backend/.env to fix this.`);
        } else {
          showError('Analysis Error', data.detail || 'Failed to process GitHub profile. Please try again.');
        }
        return;
      }

      currentData = data;
      completeAllLoadingSteps();

      setTimeout(() => {
        renderDashboard(data);
      }, 350);

    } catch (err) {
      showError('Connection Failure', 'Could not connect to the RepoLens server. Please check backend execution.');
    }
  }

  // View Mode Switcher
  function setViewMode(mode) {
    currentViewMode = mode;
    const btnDev = document.getElementById('btn-view-developer');
    const btnRec = document.getElementById('btn-view-recruiter');
    const recruiterCard = document.getElementById('recruiter-card');

    if (mode === 'recruiter') {
      if (btnDev) btnDev.classList.remove('active');
      if (btnRec) btnRec.classList.add('active');
      if (recruiterCard) recruiterCard.classList.remove('hidden');
    } else {
      if (btnDev) btnDev.classList.add('active');
      if (btnRec) btnRec.classList.remove('active');
      if (recruiterCard) recruiterCard.classList.add('hidden');
    }
  }

  // Dashboard Rendering
  function renderDashboard(data) {
    renderProfile(data);
    renderSecurityBanner(data);
    renderScoreOverview(data);
    renderPortfolioSummary(data);
    renderRecruiterCard(data);
    renderTechStack(data);
    renderImprovements(data);
    renderReposList(data);
    renderRateLimit(data);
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

  // Security Banner Rendering
  function renderSecurityBanner(data) {
    const banner = document.getElementById('security-banner');
    const textEl = document.getElementById('security-banner-text');
    const sec = data.security_summary || {};

    if (!banner || !textEl) return;

    if (sec.risk_level === 'high' || sec.risk_level === 'medium') {
      banner.classList.remove('hidden');
      textEl.textContent = `Found ${sec.total_findings} security finding(s) including committed secrets or credential key files in public repositories. Review security details in the repository cards below.`;
    } else {
      banner.classList.add('hidden');
    }
  }

  // Score Overview & 7-Pillar Breakdown
  function renderScoreOverview(data) {
    const score = data.developer_score || 0;
    const breakdown = data.score_breakdown || {};

    animateScoreRing(score);
    animateCountUp('score-value', score);

    const verdictEl = document.getElementById('score-verdict');
    verdictEl.className = `score-verdict ${getVerdictClass(score)}`;
    verdictEl.textContent = generateVerdictText(score, data.repos || []);

    renderScoreBreakdown(breakdown);
  }

  function generateVerdictText(score, repos) {
    if (!repos || repos.length === 0) return 'No public repositories found for this account.';
    if (score >= 80) return 'Exceptional profile! Demonstrates strong code quality, modular architecture, comprehensive documentation, and solid testing practices.';
    if (score >= 60) return 'Solid software foundation. Key areas for score boost include adding automated test suites and configuring lint/format tooling.';
    if (score >= 40) return 'Fair standing. High-gain improvements available by organizing source code into modules and adding documentation.';
    return 'Needs substantial improvements. Start by adding READMEs, licenses, and organizing root code into src/ modules.';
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

  function renderScoreBreakdown(breakdown) {
    const breakdownEl = document.getElementById('score-breakdown');
    if (!breakdownEl) return;

    const pillars = [
      { label: 'Documentation', value: breakdown.documentation || 0 },
      { label: 'Code Quality', value: breakdown.code_quality || 0 },
      { label: 'Architecture', value: breakdown.architecture || 0 },
      { label: 'Testing', value: breakdown.testing || 0 },
      { label: 'Commits', value: breakdown.commit_quality || 0 },
      { label: 'Activity', value: breakdown.activity || 0 },
      { label: 'CI/CD Maturity', value: breakdown.cicd || 0 },
    ];

    breakdownEl.innerHTML = pillars.map(p => createScoreBar(p.label, p.value)).join('');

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

  // Portfolio Summary Rendering
  function renderPortfolioSummary(data) {
    const gridEl = document.getElementById('portfolio-summary-grid');
    const sum = data.portfolio_summary || {};
    if (!gridEl) return;

    gridEl.innerHTML = `
      <div class="summary-badge summary-badge--portfolio">
        <span class="summary-badge__val">${sum.portfolio_worthy || 0}</span>
        <span class="summary-badge__lbl">⭐ Portfolio-Worthy</span>
      </div>
      <div class="summary-badge summary-badge--strong">
        <span class="summary-badge__val">${sum.strong || 0}</span>
        <span class="summary-badge__lbl">🟢 Strong Repos</span>
      </div>
      <div class="summary-badge summary-badge--needs-work">
        <span class="summary-badge__val">${sum.needs_improvement || 0}</span>
        <span class="summary-badge__lbl">🟡 Needs Improvement</span>
      </div>
      <div class="summary-badge summary-badge--low">
        <span class="summary-badge__val">${sum.low_quality || 0}</span>
        <span class="summary-badge__lbl">🔴 Low Quality</span>
      </div>
      <div class="summary-badge summary-badge--fork">
        <span class="summary-badge__val">${sum.forks || 0}</span>
        <span class="summary-badge__lbl">📦 Forks</span>
      </div>
    `;
  }

  // Recruiter View Card
  function renderRecruiterCard(data) {
    const gridEl = document.getElementById('recruiter-card-grid');
    if (!gridEl) return;

    const repos = data.repos || [];
    const topRepos = repos.filter(r => !r.is_fork).slice(0, 3);
    const techs = (data.technology_stack || []).map(t => t.name).slice(0, 6).join(' • ');
    const devScore = data.developer_score || 0;

    gridEl.innerHTML = `
      <div class="recruiter-box">
        <span class="recruiter-box__label">Overall Candidate Rating</span>
        <span class="recruiter-box__score" style="color: ${getScoreCssVar(devScore)}">${devScore} / 100</span>
      </div>
      <div class="recruiter-box">
        <span class="recruiter-box__label">Top Portfolio Projects</span>
        <div class="recruiter-box__content">
          ${topRepos.map(r => `<div><strong>${escapeHtml(r.name)}</strong> — Score: ${r.repo_score} (${escapeHtml(r.classification)})</div>`).join('')}
        </div>
      </div>
      <div class="recruiter-box">
        <span class="recruiter-box__label">Primary Tech Stack</span>
        <div class="recruiter-box__content">${escapeHtml(techs || 'Not detected')}</div>
      </div>
    `;
  }

  // Technology Stack Rendering
  function renderTechStack(data) {
    const listEl = document.getElementById('tech-tags-list');
    const techs = data.technology_stack || [];
    if (!listEl) return;

    if (techs.length === 0) {
      listEl.innerHTML = '<span class="tag">No specific tech stack detected</span>';
      return;
    }

    listEl.innerHTML = techs.map(t => `
      <span class="tag tag--tech">
        ${escapeHtml(t.name)}
        <span class="tag__badge">${t.repo_count} ${t.repo_count === 1 ? 'repo' : 'repos'}</span>
      </span>
    `).join('');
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

    // Security findings
    const secRepos = repos.filter(r => r.security && r.security.findings && r.security.findings.length > 0);
    if (secRepos.length > 0) {
      improvements.push({
        priority: 'high',
        title: `Fix security risks in ${secRepos.length} ${secRepos.length === 1 ? 'repository' : 'repositories'}`,
        description: `Potential secret files or private keys committed in ${secRepos.map(r => r.name).join(', ')}. Move secrets to environment variables.`
      });
    }

    // Missing tests
    const missingTests = repos.filter(r => r.scores && r.scores.testing < 40);
    if (missingTests.length > 0) {
      improvements.push({
        priority: 'high',
        title: `Add automated tests to ${missingTests.length} ${missingTests.length === 1 ? 'repository' : 'repositories'}`,
        description: `Automated test suites show production engineering craft. ${missingTests.slice(0, 3).map(r => r.name).join(', ')} lack testing setup.`
      });
    }

    // Weak READMEs
    const poorReadme = repos.filter(r => r.scores && r.scores.documentation < 50);
    if (poorReadme.length > 0) {
      improvements.push({
        priority: 'high',
        title: `Improve README documentation`,
        description: `${poorReadme.length} ${poorReadme.length === 1 ? 'repository has' : 'repositories have'} incomplete README files. Add setup steps, screenshots, and tech stack details.`
      });
    }

    // Low effort commits
    const totalWip = repos.reduce((sum, r) => sum + (r.commit_stats ? r.commit_stats.wip_count : 0), 0);
    if (totalWip > 0) {
      improvements.push({
        priority: 'medium',
        title: `Improve commit message quality`,
        description: `Detected ${totalWip} WIP / low-effort commits (e.g. "fix", "update"). Use action verbs and conventional commit prefixes (feat:, fix:, docs:).`
      });
    }

    // Missing CI/CD
    const noCicd = repos.filter(r => r.scores && r.scores.cicd < 30);
    if (noCicd.length > 0) {
      improvements.push({
        priority: 'medium',
        title: `Add CI/CD pipelines (.github/workflows)`,
        description: `Adding GitHub Actions workflows for automated testing and linting elevates your engineering maturity score.`
      });
    }

    return improvements.slice(0, 5);
  }

  // Repository List & Cards V2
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
    const classBadge = getClassificationBadge(repo.classification);
    const scores = repo.scores || {};

    return `
      <div class="repo-card ${expandedByDefault ? 'is-expanded' : ''}">
        <div class="repo-card__header" tabindex="0" role="button" aria-expanded="${expandedByDefault}" aria-label="Expand details for ${escapeHtml(repo.name)}">
          <div class="repo-card__left">
            <div class="repo-card__title-row">
              <a href="${escapeHtml(repo.html_url || '#')}" class="repo-card__name" target="_blank" rel="noopener noreferrer" onclick="event.stopPropagation()">${escapeHtml(repo.name)}</a>
              ${classBadge}
            </div>
            <div class="repo-card__meta">
              ${repo.language ? `<span>${escapeHtml(repo.language)}</span>` : ''}
              ${repo.stars > 0 ? `<span>★ ${repo.stars}</span>` : ''}
              ${repo.forks > 0 ? `<span>⑂ ${repo.forks}</span>` : ''}
              ${repo.security && repo.security.findings && repo.security.findings.length > 0 ? `<span class="repo-card__issues repo-card__issues--sec">⚠ ${repo.security.findings.length} security alert(s)</span>` : ''}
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
            ${createSubScoreCard('Docs', scores.documentation)}
            ${createSubScoreCard('Code Qual', scores.code_quality)}
            ${createSubScoreCard('Arch', scores.architecture)}
            ${createSubScoreCard('Testing', scores.testing)}
            ${createSubScoreCard('Commits', scores.commit_quality)}
            ${createSubScoreCard('CI/CD', scores.cicd)}
          </div>

          ${repo.description ? `<p class="repo-detail__description">${escapeHtml(repo.description)}</p>` : ''}

          ${renderRepoSecurityFindings(repo)}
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

  function renderRepoSecurityFindings(repo) {
    if (!repo.security || !repo.security.findings || repo.security.findings.length === 0) return '';

    return `
      <div class="feedback-section feedback-section--sec">
        <h5 class="feedback-section__title" style="color: var(--color-danger)">⚠ Security Findings</h5>
        <div class="sec-findings-list">
          ${repo.security.findings.map(f => `
            <div class="sec-finding-item">
              <strong>[${f.severity.toUpperCase()}] ${escapeHtml(f.finding)}</strong> (File: <code>${escapeHtml(f.file)}</code>)
              <div class="sec-finding-rec">${escapeHtml(f.recommendation)}</div>
            </div>
          `).join('')}
        </div>
      </div>
    `;
  }

  function renderRepoFeedback(repo) {
    let html = '';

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

    if (repo.failed_code_quality && repo.failed_code_quality.length > 0) {
      html += `
        <div class="feedback-section">
          <h5 class="feedback-section__title">Code Quality Signals Missing</h5>
          <div class="feedback-tags">
            ${repo.failed_code_quality.map(item => `<span class="tag tag--warning">✕ ${escapeHtml(item)}</span>`).join('')}
          </div>
        </div>
      `;
    }

    if (repo.commit_stats && repo.commit_stats.low_effort_messages && repo.commit_stats.low_effort_messages.length > 0) {
      html += `
        <div class="feedback-section">
          <h5 class="feedback-section__title">Low-Effort Commit Messages</h5>
          <div class="feedback-tags">
            ${repo.commit_stats.low_effort_messages.map(msg => `<span class="tag tag--warning">⚠ "${escapeHtml(msg)}"</span>`).join('')}
          </div>
        </div>
      `;
    }

    if (!html) {
      html = `
        <div class="feedback-section">
          <div class="feedback-tags">
            <span class="tag tag--success">✓ Well-structured repository with clean engineering practices</span>
          </div>
        </div>
      `;
    }

    return html;
  }

  function renderRateLimit(data) {
    const el = document.getElementById('rate-limit-badge');
    if (!el || !data.rate_limit) return;
    const rl = data.rate_limit;
    el.textContent = `GitHub API: ${rl.remaining} / ${rl.limit} requests remaining`;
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

    const btnDev = document.getElementById('btn-view-developer');
    if (btnDev) {
      btnDev.addEventListener('click', () => setViewMode('developer'));
    }

    const btnRec = document.getElementById('btn-view-recruiter');
    if (btnRec) {
      btnRec.addEventListener('click', () => setViewMode('recruiter'));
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
