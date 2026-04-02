/**
 * Policy Engine — Policy Tester Tab Module
 *
 * Renders the policy evaluation form, quick-scenario buttons, and the
 * decision log panel.  Communicates with the backend via
 * POST /api/v1/policies/evaluate.
 *
 * The role dropdown is populated dynamically from the backend so that
 * custom roles added via the Policy Builder appear automatically.
 *
 * @module tester
 */

import { esc, registerTabRenderer } from './app.js';

// ================================================================
// MODULE STATE
// ================================================================

/** @type {Array<{time:string, role:string, institute:string, permissions:string[]}>} */
let decisionLog = [];

/** @type {string[]} Known roles (fetched from backend). */
let testerRoles = [];

// ================================================================
// RENDER
// ================================================================

/**
 * Render the Policy Tester tab into the given container element.
 *
 * @param {HTMLElement} el - The main content container.
 */
async function renderTester(el) {
  // Fetch known roles for the dropdown
  try {
    const resp = await fetch('/api/v1/rules/meta/roles');
    const json = await resp.json();
    testerRoles = json.data?.roles || [];
  } catch (_) { /* keep previous */ }

  const roleOptions = testerRoles.map(r =>
    `<option value="${esc(r)}">${esc(r)}</option>`
  ).join('');

  // Build quick scenario buttons from first few roles
  const scenarios = testerRoles.slice(0, 5).map((role, i) => {
    const institutes = ['uva', 'amc', 'vu', 'ki', 'uva'];
    const inst = institutes[i % institutes.length];
    const label = role.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
    return `<button class="scenario-btn" data-role="${esc(role)}" data-inst="${esc(inst)}">${label} @ ${inst.toUpperCase()}</button>`;
  }).join('');

  el.innerHTML = `
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;height:calc(100vh - var(--topbar-h) - 48px)">
      <div style="display:flex;flex-direction:column;gap:16px;overflow-y:auto">
        <div class="card">
          <div class="card-header">Policy Tester</div>
          <div class="form-grid">
            <div><label>Name</label><input id="t-name" value="John Doe" placeholder="Full name"></div>
            <div><label>Email</label><input id="t-email" value="user@uva.nl" placeholder="email@institute.nl"></div>
          </div>
          <div class="form-grid" style="margin-top:12px">
            <div><label>Role</label>
              <select id="t-role">
                ${roleOptions || '<option value="">No roles configured</option>'}
              </select></div>
            <div><label>Institute</label><input id="t-institute" value="uva" placeholder="e.g. uva, amc, vu"></div>
          </div>
          <div style="margin-top:16px">
            <button class="btn btn-primary" id="evaluate-btn">Evaluate Policy</button>
          </div>
          <div id="t-result"></div>
          ${scenarios ? `<div class="section" style="margin-top:16px">
            <div class="section-title">Quick Scenarios</div>
            <div class="scenarios" id="scenarios-container">${scenarios}</div>
          </div>` : ''}
        </div>
      </div>
      <div class="log-panel">
        <div class="log-header">
          <h3>Decision Log</h3>
          <button class="btn btn-sm btn-outline" id="clear-log-btn">Clear</button>
        </div>
        <div class="log-entries" id="decision-log">
          ${decisionLog.length ? decisionLog.map(renderLogEntry).join('') : '<div style="padding:20px;color:var(--text-secondary);text-align:center">No evaluations yet.</div>'}
        </div>
      </div>
    </div>
  `;

  // Bind event listeners
  document.getElementById('evaluate-btn').addEventListener('click', evaluatePolicy);
  document.getElementById('clear-log-btn').addEventListener('click', () => {
    decisionLog = [];
    renderTester(document.getElementById('main-content'));
  });
  const scenariosEl = document.getElementById('scenarios-container');
  if (scenariosEl) {
    scenariosEl.addEventListener('click', (e) => {
      const btn = e.target.closest('.scenario-btn');
      if (btn) quickScenario(btn.dataset.role, btn.dataset.inst);
    });
  }
}

// ================================================================
// LOG ENTRY
// ================================================================

/**
 * Produce HTML for a single decision log entry.
 *
 * @param {{time:string, role:string, institute:string, permissions:string[]}} entry
 * @returns {string} HTML string for the entry.
 */
function renderLogEntry(entry) {
  const isAllow = entry.permissions && entry.permissions.length > 0;
  const cls = isAllow ? 'allow' : 'deny';
  return `<div class="log-entry ${cls}">
    <span class="log-time">${entry.time}</span>
    <span class="log-status ${cls}">${isAllow ? 'ALLOW' : 'DENY'}</span>
    <span style="margin-left:6px">role=${esc(entry.role)}</span>
    <div class="log-detail">institute=${esc(entry.institute)} permissions=[${(entry.permissions || []).join(', ')}]</div>
  </div>`;
}

// ================================================================
// EVALUATE
// ================================================================

/**
 * Read form values, POST them to /api/v1/policies/evaluate, display
 * the result card, and prepend an entry to the decision log.
 */
async function evaluatePolicy() {
  const body = {
    name: document.getElementById('t-name').value,
    email: document.getElementById('t-email').value,
    role: document.getElementById('t-role').value,
    institute: document.getElementById('t-institute').value,
  };
  try {
    const resp = await fetch('/api/v1/policies/evaluate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    const json = await resp.json();
    const perms = json.data?.permissions || [];
    const isAllow = perms.length > 0;
    document.getElementById('t-result').innerHTML = `
      <div class="result-card ${isAllow ? 'allowed' : 'denied'}">
        <div class="result-status">${isAllow ? '<span style="color:var(--green)">&#10003; ALLOWED</span>' : '<span style="color:var(--red)">&#10007; DENIED</span>'}</div>
        <div class="card-muted">Permissions (${perms.length})</div>
        <div class="result-perms">${perms.map(p => `<span class="perm-tag">${esc(p)}</span>`).join('') || '<span class="card-muted">No permissions granted</span>'}</div>
      </div>`;
    const now = new Date();
    decisionLog.unshift({ time: now.toLocaleTimeString(), role: body.role, institute: body.institute, permissions: perms });
    document.getElementById('decision-log').innerHTML = decisionLog.map(renderLogEntry).join('');
  } catch (e) {
    document.getElementById('t-result').innerHTML = `<div class="result-card denied"><div class="result-status" style="color:var(--red)">Error: ${esc(e.message)}</div></div>`;
  }
}

// ================================================================
// QUICK SCENARIOS
// ================================================================

/**
 * Populate the form with a preset role/institute and trigger evaluation.
 *
 * @param {string} role      - Role value.
 * @param {string} institute - Institute value.
 */
function quickScenario(role, institute) {
  document.getElementById('t-role').value = role;
  document.getElementById('t-institute').value = institute;
  document.getElementById('t-name').value = role.replace(/_/g, ' ') + ' user';
  document.getElementById('t-email').value = `user@${institute}.nl`;
  evaluatePolicy();
}

// ================================================================
// REGISTER
// ================================================================

registerTabRenderer('tester', renderTester);
