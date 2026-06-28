/**
 * SmartHire AI Dashboard Controller
 * ================================
 * Handles client-side logic, drag-and-drop file upload, tab routing,
 * theme configuration, REST API integrations, gauge rendering, and prompt copying.
 */

// Global State Object
const STATE = {
  activeTab: 'dashboard-tab',
  jobs: [],
  resumes: [],
  selectedJobFilename: '',
  selectedResumeFilename: '',
  currentMatchResult: null,
  currentAIPrompts: {},
  activePromptKey: 'extraction'
};

// ─────────────────────────────────────────────────────────────────────
// 1. APP INITS & EVENT LISTENERS
// ─────────────────────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', () => {
  // Initialize data
  loadJobs();
  loadResumes();
  loadExports();

  // Set up Drag & Drop for Parser Tab Dropzone
  setupDragAndDrop('resume-drop-zone', 'resume-file-input', handleFileUpload);
  
  // Set up Drag & Drop for Modal Dropzone
  setupDragAndDrop('modal-drop-zone', 'modal-file-input', handleModalFileUpload);
});

// Switch active tabs
function switchTab(tabId) {
  // Toggle tab panes
  document.querySelectorAll('.tab-pane').forEach(el => el.classList.remove('active'));
  document.getElementById(tabId).classList.add('active');

  // Toggle sidebar items
  document.querySelectorAll('.menu-item').forEach(el => el.classList.remove('active'));
  const btn = Array.from(document.querySelectorAll('.menu-item')).find(item => 
    item.getAttribute('onclick').includes(tabId)
  );
  if (btn) btn.classList.add('active');

  // Update Page Title
  const titles = {
    'dashboard-tab': { t: 'Dashboard Overview', s: 'Explore candidate leaderboards and pool metrics.' },
    'parser-tab': { t: 'Resume Parser', s: 'Upload resume .txt files to extract structured profiles.' },
    'jobs-tab': { t: 'Job Manager', s: 'Configure positions, requirements, and matching weights.' },
    'match-tab': { t: 'Match Engine', s: 'Score candidates, compare strategy scores, and download reports.' },
    'ai-tab': { t: 'AI Prompt Playground', s: 'Select structured prompts generated from match results.' },
    'exports-tab': { t: 'Saved Reports', s: 'Download generated reports, interactive dashboards, or JSON datasets.' }
  };
  document.getElementById('page-title').innerText = titles[tabId].t;
  document.getElementById('page-subtitle').innerText = titles[tabId].s;

  STATE.activeTab = tabId;

  // Refresh outputs when entering exports tab
  if (tabId === 'exports-tab') {
    loadExports();
  }
}

// Light & Dark theme toggle
function toggleTheme() {
  const body = document.body;
  const toggleBtn = document.getElementById('theme-toggle');
  if (body.classList.contains('dark-theme')) {
    body.classList.remove('dark-theme');
    body.classList.add('light-theme');
    toggleBtn.innerText = '🌓 Toggle Dark Mode';
  } else {
    body.classList.remove('light-theme');
    body.classList.add('dark-theme');
    toggleBtn.innerText = '🌓 Toggle Light Mode';
  }
}

// Drag & Drop helper
function setupDragAndDrop(zoneId, inputId, uploadCallback) {
  const zone = document.getElementById(zoneId);
  const input = document.getElementById(inputId);

  if (!zone || !input) return;

  zone.addEventListener('click', () => input.click());

  input.addEventListener('change', () => {
    if (input.files.length > 0) {
      uploadCallback(input.files[0]);
    }
  });

  zone.addEventListener('dragover', (e) => {
    e.preventDefault();
    zone.style.borderColor = 'var(--color-primary)';
    zone.style.backgroundColor = 'rgba(99, 102, 241, 0.08)';
  });

  zone.addEventListener('dragleave', () => {
    zone.style.borderColor = 'var(--border-card)';
    zone.style.backgroundColor = 'transparent';
  });

  zone.addEventListener('drop', (e) => {
    e.preventDefault();
    zone.style.borderColor = 'var(--border-card)';
    zone.style.backgroundColor = 'transparent';
    if (e.dataTransfer.files.length > 0) {
      uploadCallback(e.dataTransfer.files[0]);
    }
  });
}

// ─────────────────────────────────────────────────────────────────────
// 2. DATA UTILITIES (FETCH API INTERACTIVE ROUTINES)
// ─────────────────────────────────────────────────────────────────────

async function loadJobs() {
  try {
    const res = await fetch('/api/jobs');
    const jobs = await res.json();
    if (jobs.error) throw new Error(jobs.error);

    STATE.jobs = jobs;
    document.getElementById('stat-jobs-count').innerText = jobs.length;

    // Populate dropdowns
    populateJobDropdowns(jobs);
    
    // Populate job library panel
    renderJobLibrary(jobs);
  } catch (e) {
    console.error(e);
  }
}

async function loadResumes() {
  try {
    const res = await fetch('/api/resumes');
    const resumes = await res.json();
    if (resumes.error) throw new Error(resumes.error);

    STATE.resumes = resumes;
    document.getElementById('stat-resumes-count').innerText = resumes.length;

    // Populate dropdowns
    populateResumeDropdowns(resumes);
  } catch (e) {
    console.error(e);
  }
}

function populateJobDropdowns(jobs) {
  const selects = ['leaderboard-job-select', 'match-job-select', 'ai-job-select'];
  selects.forEach(id => {
    const el = document.getElementById(id);
    if (!el) return;
    el.innerHTML = jobs.map(j => `<option value="${j.filename}">${j.title}</option>`).join('');
  });

  // Run initial batch ranking when jobs populate
  if (jobs.length > 0 && STATE.selectedJobFilename === '') {
    STATE.selectedJobFilename = jobs[0].filename;
    runBatchMatching();
  }
}

function populateResumeDropdowns(resumes) {
  const selects = ['match-resume-select', 'ai-resume-select'];
  selects.forEach(id => {
    const el = document.getElementById(id);
    if (!el) return;
    el.innerHTML = resumes.map(r => `<option value="${r.filename}">${r.filename}</option>`).join('');
  });
}

function renderJobLibrary(jobs) {
  const container = document.getElementById('jobs-list-container');
  if (!container) return;

  if (jobs.length === 0) {
    container.innerHTML = `<div class="empty-state">No jobs in library.</div>`;
    return;
  }

  container.innerHTML = jobs.map(j => `
    <div class="job-library-item">
      <div class="job-lib-header">
        <h3>${j.title}</h3>
        <span class="job-lib-dept">${j.department}</span>
      </div>
      <div class="job-lib-details">
        <span>📍 ${j.location}</span>
        <span>💰 ${j.salary_range}</span>
        <span>📅 Exp: ${j.min_experience}+ Yrs</span>
      </div>
      <div style="font-size:12px; color:var(--text-secondary); margin-top:8px;">
        <strong>Required:</strong> ${j.required_skills.join(', ') || 'none'}
      </div>
    </div>
  `).join('');
}

// ─────────────────────────────────────────────────────────────────────
// 3. PARSING CLIENT ROUTINES
// ─────────────────────────────────────────────────────────────────────

async function handleFileUpload(file) {
  const formData = new FormData();
  formData.append('file', file);

  const resultsContainer = document.getElementById('parser-results-container');
  const spinner = document.getElementById('parser-loading');
  const badge = document.getElementById('parser-badge');

  spinner.classList.remove('hidden');
  resultsContainer.innerHTML = '';
  badge.innerText = 'Parsing...';
  badge.className = 'badge badge-secondary';

  try {
    const res = await fetch('/api/resumes/parse', {
      method: 'POST',
      body: formData
    });
    const data = await res.json();
    if (data.error) throw new Error(data.error);

    renderParsedProfile(data);
    badge.innerText = 'Completed';
    badge.className = 'badge rec-badge-strong';
    
    // Reload resumes list
    loadResumes();
  } catch (e) {
    resultsContainer.innerHTML = `<div class="empty-state text-danger"><h3>Error</h3><p>${e.message}</p></div>`;
    badge.innerText = 'Error';
    badge.className = 'badge rec-badge-not';
  } finally {
    spinner.classList.add('hidden');
  }
}

async function parsePastedResume() {
  const text = document.getElementById('resume-paste-text').value;
  const name = document.getElementById('resume-paste-name').value || 'pasted_candidate';

  if (!text.trim()) {
    alert('Please paste some resume text first!');
    return;
  }

  const resultsContainer = document.getElementById('parser-results-container');
  const spinner = document.getElementById('parser-loading');
  const badge = document.getElementById('parser-badge');

  spinner.classList.remove('hidden');
  resultsContainer.innerHTML = '';
  badge.innerText = 'Parsing...';

  try {
    const res = await fetch('/api/resumes/parse', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, name })
    });
    const data = await res.json();
    if (data.error) throw new Error(data.error);

    renderParsedProfile(data);
    badge.innerText = 'Completed';
    badge.className = 'badge rec-badge-strong';
    
    // Reload resumes list
    loadResumes();
  } catch (e) {
    resultsContainer.innerHTML = `<div class="empty-state text-danger"><h3>Error</h3><p>${e.message}</p></div>`;
    badge.innerText = 'Error';
  } finally {
    spinner.classList.add('hidden');
  }
}

function renderParsedProfile(data) {
  const container = document.getElementById('parser-results-container');
  if (!container) return;

  container.innerHTML = `
    <div class="profile-section">
      <h4>Contact Info</h4>
      <div class="profile-row"><span class="profile-row-label">Name</span><span class="profile-row-value">${data.name}</span></div>
      <div class="profile-row"><span class="profile-row-label">Email</span><span class="profile-row-value">${data.email || '—'}</span></div>
      <div class="profile-row"><span class="profile-row-label">Phone</span><span class="profile-row-value">${data.phone || '—'}</span></div>
      <div class="profile-row"><span class="profile-row-label">Exp (parsed)</span><span class="profile-row-value">${data.experience} year(s)</span></div>
      <div class="profile-row"><span class="profile-row-label">Education</span><span class="profile-row-value">${data.education}</span></div>
    </div>

    <div class="profile-section">
      <h4>Skills Extracted (${data.skills.length})</h4>
      <div class="skills-pills-row">
        ${data.skills.map(s => `<span class="skill-pill pill-neutral">${s}</span>`).join('') || '<em>No skills matched</em>'}
      </div>
    </div>

    <div class="profile-section">
      <h4>Recent Roles & Companies</h4>
      <p style="font-size:14px; font-weight:600; margin-bottom:4px;">Previous Roles:</p>
      <ul>
        ${data.job_titles.map(role => `<li>${role}</li>`).join('') || '<li>Not specified</li>'}
      </ul>
      <p style="font-size:14px; font-weight:600; margin-top:10px; margin-bottom:4px;">Companies:</p>
      <ul>
        ${data.companies.map(c => `<li>${c}</li>`).join('') || '<li>Not specified</li>'}
      </ul>
    </div>

    <div class="profile-section">
      <h4>Resume Summary</h4>
      <p style="font-size:13px; color:var(--text-secondary); font-style:italic;">"${data.summary || 'No summary extracted.'}"</p>
    </div>
  `;
}

// ─────────────────────────────────────────────────────────────────────
// 4. JOB LIBRARY CREATION
// ─────────────────────────────────────────────────────────────────────

async function saveJob(e) {
  e.preventDefault();
  
  const title = document.getElementById('job-title').value;
  const department = document.getElementById('job-dept').value || 'General';
  const location = document.getElementById('job-loc').value || 'On-site';
  const min_experience = parseInt(document.getElementById('job-min-exp').value) || 0;
  const preferred_experience = parseInt(document.getElementById('job-pref-exp').value) || 0;
  const required_education = document.getElementById('job-edu').value;
  
  const reqSkillsInput = document.getElementById('job-req-skills').value;
  const prefSkillsInput = document.getElementById('job-pref-skills').value;
  const required_skills = reqSkillsInput.split(',').map(s => s.trim()).filter(Boolean);
  const preferred_skills = prefSkillsInput.split(',').map(s => s.trim()).filter(Boolean);

  const skills_weight = parseFloat(document.getElementById('weight-skills').value);
  const experience_weight = parseFloat(document.getElementById('weight-exp').value);
  const education_weight = parseFloat(document.getElementById('weight-edu').value);
  
  const description = document.getElementById('job-desc').value;

  const jobPayload = {
    title, department, location, min_experience, preferred_experience, required_education,
    required_skills, preferred_skills, description,
    skill_weights: {} // Simple equal weighting for inputs
  };
  
  // Set equal skill weights in dictionary
  required_skills.forEach(skill => {
    jobPayload.skill_weights[skill.toLowerCase()] = 1.0;
  });

  try {
    const res = await fetch('/api/jobs', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(jobPayload)
    });
    const r = await res.json();
    if (r.error) throw new Error(r.error);

    alert('Job position saved successfully!');
    document.getElementById('job-form').reset();
    
    // Reset weight indicators
    document.getElementById('val-w-skills').innerText = '50%';
    document.getElementById('val-w-exp').innerText = '30%';
    document.getElementById('val-w-edu').innerText = '20%';

    // Reload job arrays
    loadJobs();
  } catch (e) {
    alert('Failed to save job: ' + e.message);
  }
}

// Adjust sliders and keep their sum synchronized to 100%
function adjustWeights(source) {
  let sk = parseInt(document.getElementById('weight-skills').value);
  let ex = parseInt(document.getElementById('weight-exp').value);
  let ed = parseInt(document.getElementById('weight-edu').value);

  const diff = 100 - (sk + ex + ed);

  if (source === 'skills') {
    // Distribute diff between exp and edu
    ex = Math.max(0, ex + Math.round(diff * 0.6));
    ed = 100 - (sk + ex);
  } else if (source === 'exp') {
    sk = Math.max(0, sk + Math.round(diff * 0.7));
    ed = 100 - (sk + ex);
  } else {
    sk = Math.max(0, sk + Math.round(diff * 0.6));
    ex = 100 - (sk + ed);
  }

  // Update slider positions
  document.getElementById('weight-skills').value = sk;
  document.getElementById('weight-exp').value = ex;
  document.getElementById('weight-edu').value = ed;

  // Update labels
  document.getElementById('val-w-skills').innerText = sk + '%';
  document.getElementById('val-w-exp').innerText = ex + '%';
  document.getElementById('val-w-edu').innerText = ed + '%';
}

// ─────────────────────────────────────────────────────────────────────
// 5. MATCH ENGINE INTEGRATION
// ─────────────────────────────────────────────────────────────────────

async function runMatching() {
  const resume = document.getElementById('match-resume-select').value;
  const job = document.getElementById('match-job-select').value;

  if (!resume || !job) {
    alert('Please select both a candidate resume and job posting first!');
    return;
  }

  const loading = document.getElementById('matching-loading');
  const resultsArea = document.getElementById('matching-results-area');

  loading.classList.remove('hidden');
  resultsArea.classList.add('hidden');

  try {
    // 1. Run Matching Analysis (Standard Weighted Engine)
    const matchRes = await fetch('/api/match', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        resume_filename: resume,
        job_filename: job,
        strategy: 'weighted',
        skills_weight: 50.0,
        experience_weight: 30.0,
        education_weight: 20.0
      })
    });
    const matchData = await matchRes.json();
    if (matchData.error) throw new Error(matchData.error);

    // Save state
    STATE.currentMatchResult = matchData;
    STATE.currentAIPrompts = matchData.ai_prompts;

    // 2. Run A/B testing
    const abRes = await fetch('/api/abtest', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        resume_filename: resume,
        job_filename: job,
        skills_weight: 50.0,
        experience_weight: 30.0,
        education_weight: 20.0
      })
    });
    const abData = await abRes.json();
    if (abData.error) throw new Error(abData.error);

    // Render results
    renderMatchingResults(matchData, abData);
    resultsArea.classList.remove('hidden');
  } catch (e) {
    alert('Matching failed: ' + e.message);
  } finally {
    loading.classList.add('hidden');
  }
}

function renderMatchingResults(match, ab) {
  const res = match.match_result;
  const score = res.total_score;

  // 1. Render Circle Gauge
  const circle = document.getElementById('match-visual-circle');
  const color = getScoreColor(score);
  circle.style.background = `conic-gradient(${color} ${score}%, var(--border-card) 0%)`;
  document.getElementById('match-score-num').innerText = Math.round(score);

  // 2. Recommendation Banner
  const banner = document.getElementById('match-rec-banner');
  const detail = document.getElementById('match-rec-detail');
  
  banner.innerText = res.recommendation.replace(/[✅✓⚠✗]/g, '').trim();
  banner.style.backgroundColor = color + '15';
  banner.style.borderColor = color + '40';
  banner.style.color = color;

  const notes = {
    '✅ STRONGLY RECOMMEND': 'Outstanding candidate — prioritize for interview scheduling.',
    '✓  RECOMMEND': 'Good fit — schedule for technical phone screening.',
    '⚠  MAYBE — Review Carefully': 'Partial match — review gaps before advancing candidate.',
    '✗  NOT RECOMMENDED': 'Significant skill or experience gaps found.'
  };
  detail.innerText = notes[res.recommendation] || res.recommendation;

  // 3. Sub-score bars
  document.getElementById('val-match-skills').innerText = `${res.skill_score.toFixed(1)}/50.0`;
  document.getElementById('fill-match-skills').style.width = `${(res.skill_score / 50 * 100)}%`;

  document.getElementById('val-match-exp').innerText = `${res.experience_score.toFixed(1)}/30.0`;
  document.getElementById('fill-match-exp').style.width = `${(res.experience_score / 30 * 100)}%`;

  document.getElementById('val-match-edu').innerText = `${res.education_score.toFixed(1)}/20.0`;
  document.getElementById('fill-match-edu').style.width = `${(res.education_score / 20 * 100)}%`;

  // 4. Skills Pills
  document.getElementById('match-matched-skills').innerHTML = res.matched_skills.map(s => 
    `<span class="skill-pill pill-matched">✓ ${s}</span>`
  ).join('') || '<em>No matched required skills</em>';

  document.getElementById('match-missing-skills').innerHTML = res.missing_skills.map(s => 
    `<span class="skill-pill pill-missing">✗ ${s}</span>`
  ).join('') || '<em>No missing required skills</em>';

  document.getElementById('match-preferred-skills').innerHTML = res.bonus_skills.map(s => 
    `<span class="skill-pill pill-preferred">⭐ ${s}</span>`
  ).join('') || '<em>None</em>';

  // 5. Scorer notes
  document.getElementById('match-notes-list').innerHTML = res.notes.map(n => 
    `<li>${n}</li>`
  ).join('') || '<li>No notes generated.</li>';

  // 6. Console report
  document.getElementById('match-console-report').innerText = match.report_text;

  // 7. A/B testing
  document.getElementById('ab-score-basic').innerText = `${Math.round(ab.scores.BasicScoring)}/100`;
  const weightedName = Object.keys(ab.scores).find(n => n.includes('WeightedScoring'));
  document.getElementById('ab-score-weighted').innerText = `${Math.round(ab.scores[weightedName])}/100`;

  const badge = document.getElementById('ab-agreement-badge');
  if (ab.agreement) {
    badge.innerText = 'Algorithms Agree';
    badge.className = 'ab-agreement-badge-ui';
    badge.style.backgroundColor = 'var(--color-success-bg)';
    badge.style.borderColor = 'var(--color-success-border)';
    badge.style.color = 'var(--color-success)';
  } else {
    badge.innerText = 'Algorithms Diverge';
    badge.className = 'ab-agreement-badge-ui';
    badge.style.backgroundColor = 'var(--color-warning-bg)';
    badge.style.borderColor = 'var(--color-warning-border)';
    badge.style.color = 'var(--color-warning)';
  }

  document.getElementById('ab-summary-text').innerText = ab.summary;

  // 8. Download links
  document.getElementById('btn-export-txt').href = `/api/outputs/download/${match.exports.txt}`;
  document.getElementById('btn-export-html').href = `/api/outputs/download/${match.exports.html}`;
  document.getElementById('btn-export-json').href = `/api/outputs/download/${match.exports.json}`;
}

function getScoreColor(score) {
  if (score >= 80) return '#10b981'; // Emerald
  if (score >= 60) return '#3b82f6'; // Blue
  if (score >= 40) return '#f59e0b'; // Amber
  return '#ef4444'; // Red
}

// ─────────────────────────────────────────────────────────────────────
// 6. BATCH RANKINGS LEADERBOARD
// ─────────────────────────────────────────────────────────────────────

async function runBatchMatching() {
  const job = document.getElementById('leaderboard-job-select').value;
  if (!job) return;

  const spinner = document.getElementById('leaderboard-loading');
  const container = document.getElementById('leaderboard-container');

  spinner.classList.remove('hidden');
  container.innerHTML = '';

  try {
    const res = await fetch('/api/batch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        job_filename: job,
        skills_weight: 50.0,
        experience_weight: 30.0,
        education_weight: 20.0
      })
    });
    const data = await res.json();
    if (data.error) throw new Error(data.error);

    renderLeaderboard(data);
  } catch (e) {
    container.innerHTML = `<div class="empty-state text-danger"><h3>Error</h3><p>${e.message}</p></div>`;
  } finally {
    spinner.classList.add('hidden');
  }
}

function renderLeaderboard(data) {
  const container = document.getElementById('leaderboard-container');
  if (!container) return;

  if (data.leaderboard.length === 0) {
    container.innerHTML = `<div class="empty-state">No candidates scored.</div>`;
    return;
  }

  container.innerHTML = `
    <table class="leaderboard-table">
      <thead>
        <tr>
          <th class="rank-col">Rank</th>
          <th>Candidate Name</th>
          <th>Matched Skills</th>
          <th>Experience</th>
          <th class="score-col">Score</th>
          <th>Hiring Recommendation</th>
        </tr>
      </thead>
      <tbody>
        ${data.leaderboard.map(r => {
          let recClass = 'rec-badge-maybe';
          if (r.recommendation.includes('STRONGLY')) recClass = 'rec-badge-strong';
          else if (r.recommendation.includes('RECOMMEND')) recClass = 'rec-badge-rec';
          else if (r.recommendation.includes('NOT')) recClass = 'rec-badge-not';

          return `
            <tr>
              <td class="rank-col">${r.rank === 1 ? '🥇' : r.rank === 2 ? '🥈' : r.rank === 3 ? '🥉' : '#' + r.rank}</td>
              <td class="cand-name-col">
                <a href="#" style="color:var(--text-primary); text-decoration:none;" onclick="triggerDirectMatch('${r.filename}')">
                  ${r.candidate_name}
                </a>
              </td>
              <td>${r.skills_matched} / ${r.total_required_skills} skills</td>
              <td>${r.experience} yr(s)</td>
              <td class="score-col">${r.score.toFixed(0)}/100</td>
              <td>
                <span class="rec-badge ${recClass}">${r.recommendation.replace(/[✅✓⚠✗]/g, '').trim()}</span>
              </td>
            </tr>
          `;
        }).join('')}
      </tbody>
    </table>

    <div class="card glass-panel mt-4">
      <h2>Talent Pool Aggregated Report</h2>
      <pre class="console-box scroll-y mt-2">${data.comparison_report}</pre>
    </div>
  `;
}

function triggerDirectMatch(resumeFilename) {
  // Select values in matching dropdowns
  document.getElementById('match-resume-select').value = resumeFilename;
  const job = document.getElementById('leaderboard-job-select').value;
  document.getElementById('match-job-select').value = job;
  
  // Switch tab to matching
  switchTab('match-tab');
  
  // Trigger matching function
  runMatching();
}

// ─────────────────────────────────────────────────────────────────────
// 7. AI PLAYGROUND ROUTINES
// ─────────────────────────────────────────────────────────────────────

async function updateAIPrompts() {
  const resume = document.getElementById('ai-resume-select').value;
  const job = document.getElementById('ai-job-select').value;

  if (!resume || !job) {
    alert('Please select both a candidate and job first!');
    return;
  }

  const textarea = document.getElementById('prompt-preview-textarea');
  textarea.value = 'Generating engineered prompt strings...';

  try {
    const res = await fetch('/api/match', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        resume_filename: resume,
        job_filename: job,
        strategy: 'weighted'
      })
    });
    const data = await res.json();
    if (data.error) throw new Error(data.error);

    STATE.currentAIPrompts = data.ai_prompts;
    showPrompt(STATE.activePromptKey);
  } catch (e) {
    textarea.value = 'Failed to load prompts: ' + e.message;
  }
}

function showPrompt(promptKey) {
  // Update sidebar active states
  document.querySelectorAll('.prompt-menu-item').forEach(el => el.classList.remove('active'));
  const btn = Array.from(document.querySelectorAll('.prompt-menu-item')).find(item => 
    item.getAttribute('onclick').includes(promptKey)
  );
  if (btn) btn.classList.add('active');

  STATE.activePromptKey = promptKey;
  
  // Update preview panel titles
  const titles = {
    'extraction': { t: 'Resume Data Extraction Prompt', s: 'Few-shot prompt to parse resume text into JSON fields.' },
    'categorization': { t: 'Taxonomy Categorization Prompt', s: 'Sort extracted skills list into technology buckets.' },
    'matching': { t: 'Recruiters Review Explanation Prompt', s: 'Explain strengths and gaps in a 2-3 paragraph summary.' },
    'recommendation': { t: 'Interviewer Customized Questions Prompt', s: 'Create 8 open-ended, tailored questions with recruiter notes.' },
    'resume_feedback': { t: 'Candidate Resume Feedback Prompt', s: 'Encouraging, actionable career advice for resume refinement.' },
    'score_explanation': { t: 'Hiring Manager Score Briefing Prompt', s: 'Explains matching scores in simple stakeholder terms.' }
  };

  document.getElementById('prompt-preview-title').innerText = titles[promptKey].t;
  document.getElementById('prompt-preview-subtitle').innerText = titles[promptKey].s;

  const textarea = document.getElementById('prompt-preview-textarea');
  if (STATE.currentAIPrompts[promptKey]) {
    textarea.value = STATE.currentAIPrompts[promptKey].trim();
  } else {
    textarea.value = 'No prompts loaded yet. Select a candidate and job above and click "Generate AI Prompts".';
  }
}

function copyPromptToClipboard() {
  const text = document.getElementById('prompt-preview-textarea').value;
  if (!text || text.includes('No prompts loaded')) {
    alert('Nothing to copy!');
    return;
  }
  
  navigator.clipboard.writeText(text)
    .then(() => alert('Prompt copied to clipboard!'))
    .catch(() => alert('Copy failed. Please manually select and copy the text.'));
}

// ─────────────────────────────────────────────────────────────────────
// 8. ARCHIVES EXPORTS ROUTINES
// ─────────────────────────────────────────────────────────────────────

async function loadExports() {
  try {
    const res = await fetch('/api/outputs');
    const files = await res.json();
    if (files.error) throw new Error(files.error);

    // Update stats count
    const totalCount = files.html.length + files.txt.length + files.json.length;
    document.getElementById('stat-reports-count').innerText = totalCount;

    // Render lists
    renderFileList('exports-html-list', files.html, '🌐');
    renderFileList('exports-txt-list', files.txt, '📄');
    renderFileList('exports-json-list', files.json, '📁');
  } catch (e) {
    console.error('Failed to load output folder files: ', e);
  }
}

function renderFileList(elementId, files, icon) {
  const el = document.getElementById(elementId);
  if (!el) return;

  if (files.length === 0) {
    el.innerHTML = `<li><em class="text-secondary text-xs">No files generated</em></li>`;
    return;
  }

  // Sort files descending so newest are on top
  files.sort((a,b) => b.localeCompare(a));

  el.innerHTML = files.map(f => {
    // Make names shorter/friendlier
    let friendlyName = f.replace(/report__/g, '').replace(/report_/g, '').replace(/__/g, ' | ').replace(/_/g, ' ');
    if (friendlyName.length > 28) friendlyName = friendlyName.substring(0,25) + '...';

    return `
      <li class="export-item">
        <a href="/api/outputs/download/${f}" class="export-item-name" title="${f}">
          ${icon} ${friendlyName}
        </a>
        <a href="/api/outputs/download/${f}" class="export-dl-btn" title="Download">⬇️</a>
      </li>
    `;
  }).join('');
}

// ─────────────────────────────────────────────────────────────────────
// 9. MODALS AND TRIGGERS
// ─────────────────────────────────────────────────────────────────────

function openUploadModal() {
  document.getElementById('upload-modal').classList.remove('hidden');
}

function closeUploadModal() {
  document.getElementById('upload-modal').classList.add('hidden');
}

async function handleModalFileUpload(file) {
  const spinner = document.getElementById('modal-loading');
  spinner.classList.remove('hidden');

  const formData = new FormData();
  formData.append('file', file);

  try {
    const res = await fetch('/api/resumes/parse', {
      method: 'POST',
      body: formData
    });
    const data = await res.json();
    if (data.error) throw new Error(data.error);

    alert('Resume parsed and saved successfully!');
    
    // Close modal
    closeUploadModal();
    
    // Reload items lists
    loadResumes();
    
    // Route tab to parser and show details
    switchTab('parser-tab');
    renderParsedProfile(data);
    
    const badge = document.getElementById('parser-badge');
    badge.innerText = 'Completed';
    badge.className = 'badge rec-badge-strong';
  } catch (e) {
    alert('Upload failed: ' + e.message);
  } finally {
    spinner.classList.add('hidden');
  }
}
