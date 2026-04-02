/**
 * Policy Engine — Policy Manager Tab Module
 *
 * Displays the live decision matrix, loaded OPA policies with their
 * Rego source, and an OPA API quick-reference.
 *
 * The decision matrix is fully dynamic — columns are derived from
 * whatever permissions exist in the rules, so custom permissions
 * added via the Policy Builder appear automatically.
 *
 * @module manager
 */

import { esc, registerTabRenderer } from './app.js';

// ================================================================
// RENDER
// ================================================================

/**
 * Render the Policy Manager tab — decision matrix first, then loaded
 * policies, then OPA API reference.
 *
 * @param {HTMLElement} el - The main content container.
 */
async function renderManager(el) {
  el.innerHTML = '<div class="card"><div class="card-header">Loading...</div></div>';

  // Fetch policies
  let policiesHtml = '<div class="card-muted">No policies loaded</div>';
  try {
    const resp = await fetch('/api/v1/opa/policies');
    const json = await resp.json();
    const policies = json.data?.policies || [];
    if (policies.length) {
      policiesHtml = policies.map(p => {
        const raw = p.raw || '(no source available)';
        return `<div style="margin-bottom:16px">
          <div style="display:flex;align-items:center;gap:8px;margin-bottom:8px">
            <span class="badge badge-blue">${esc(p.id)}</span>
          </div>
          <div class="code-block">${esc(raw)}</div>
        </div>`;
      }).join('');
    }
  } catch (e) {
    policiesHtml = `<div class="card-muted">Error loading policies: ${esc(e.message)}</div>`;
  }

  el.innerHTML = `
    <div class="card">
      <div class="card-header">Decision Matrix<button class="btn btn-sm btn-outline" id="refresh-matrix-btn">Refresh</button></div>
      <div id="matrix-container"><div class="card-muted">Loading...</div></div>
    </div>
    <div class="card">
      <div class="card-header">Loaded Policies (from OPA)<button class="btn btn-sm btn-outline" id="refresh-policies-btn">Refresh</button></div>
      ${policiesHtml}
    </div>
    <div class="card">
      <div class="card-header">OPA API Reference</div>
      <div class="api-ref-item"><span class="api-method post">POST</span><span class="api-path">/v1/data/ds/authz/decision</span><div class="api-desc">Evaluate policy — send input, receive permissions decision</div></div>
      <div class="api-ref-item"><span class="api-method put">PUT</span><span class="api-path">/v1/policies/{policy_id}</span><div class="api-desc">Push Rego policy to OPA (Content-Type: text/plain)</div></div>
      <div class="api-ref-item"><span class="api-method get">GET</span><span class="api-path">/v1/policies</span><div class="api-desc">List all loaded policies</div></div>
      <div class="api-ref-item"><span class="api-method delete">DELETE</span><span class="api-path">/v1/policies/{policy_id}</span><div class="api-desc">Remove a policy from OPA</div></div>
      <div class="api-ref-item"><span class="api-method get">GET</span><span class="api-path">/health</span><div class="api-desc">OPA health check</div></div>
    </div>
  `;

  // Bind refresh buttons
  document.getElementById('refresh-policies-btn').addEventListener('click', () => {
    renderManager(document.getElementById('main-content'));
  });
  document.getElementById('refresh-matrix-btn').addEventListener('click', loadMatrix);

  loadMatrix();
}

// ================================================================
// DECISION MATRIX (dynamic columns)
// ================================================================

/**
 * Fetch the decision matrix from the backend and render it as a
 * fully dynamic HTML table.  Columns are derived from whatever
 * permissions exist in the rules — not hardcoded.
 */
async function loadMatrix() {
  try {
    const resp = await fetch('/api/v1/decision-matrix');
    const json = await resp.json();
    const matrix = json.data?.matrix || [];
    const permissions = json.data?.permissions || [];
    const container = document.getElementById('matrix-container');

    if (!matrix.length) {
      container.innerHTML = '<div class="card-muted">Deploy policies first to see the matrix</div>';
      return;
    }

    // Build header from dynamic permissions
    const headerCells = permissions.map(p => `<th>${esc(p)}</th>`).join('');

    // Build rows
    const rows = matrix.map(m => {
      const cells = permissions.map(perm => {
        const key = perm.replace(/:/g, '_').replace(/-/g, '_');
        const has = m[key];
        const badge = has
          ? (perm.includes('decentralized') || perm.includes('federated')
            ? '<span class="badge badge-cyan">Yes</span>'
            : '<span class="badge badge-green">Yes</span>')
          : '<span class="badge badge-red">No</span>';
        return `<td>${badge}</td>`;
      }).join('');
      return `<tr><td><span class="badge badge-purple">${esc(m.role)}</span></td>${cells}</tr>`;
    }).join('');

    container.innerHTML = `<table class="matrix-table">
      <tr><th>Role</th>${headerCells}</tr>
      ${rows}
    </table>`;
  } catch (e) {
    document.getElementById('matrix-container').innerHTML = `<div class="card-muted">Error: ${esc(e.message)}</div>`;
  }
}

// ================================================================
// REGISTER
// ================================================================

registerTabRenderer('manager', renderManager);
