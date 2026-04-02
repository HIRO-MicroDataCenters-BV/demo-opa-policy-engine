/**
 * Policy Engine — Policy Builder Tab Module
 *
 * Full CRUD interface for policy rules with pagination, client-side
 * search, inline rule editing, permission tagging, Rego preview,
 * and one-click deploy to OPA.
 *
 * Roles and permissions are **dynamic** — the dropdowns are populated
 * from the backend /meta/roles and /meta/permissions endpoints, and
 * users can type custom values directly.
 *
 * @module builder
 */

import { esc, registerTabRenderer } from './app.js';

// ================================================================
// MODULE STATE
// ================================================================

/** @type {Array<Object>} Rules returned from the current page. */
let builderRules = [];

/** @type {Object} Pagination metadata from the API. */
let builderPagination = {};

/** @type {Object|null} The rule currently being edited, or null. */
let activeRule = null;

/** @type {number} Current page number. */
let builderPage = 1;

/** @type {string[]} Known roles fetched from backend. */
let knownRoles = [];

/** @type {string[]} Known permissions fetched from backend. */
let knownPermissions = [];

// ================================================================
// DATA FETCHING
// ================================================================

/**
 * Fetch a page of rules from the backend API.
 *
 * @param {number} [page=1] - Page number to request.
 * @returns {Promise<void>}
 */
async function loadBuilderRules(page = 1) {
  builderPage = page;
  const resp = await fetch(`/api/v1/rules?page=${page}&page_size=10&sort_by=created_at&sort_order=asc`);
  const json = await resp.json();
  builderRules = json.data?.rules || [];
  builderPagination = json.data?.pagination || {};
}

/**
 * Fetch known roles and permissions from the meta endpoints.
 *
 * @returns {Promise<void>}
 */
async function loadMeta() {
  try {
    const [rolesResp, permsResp] = await Promise.all([
      fetch('/api/v1/rules/meta/roles'),
      fetch('/api/v1/rules/meta/permissions'),
    ]);
    const rolesJson = await rolesResp.json();
    const permsJson = await permsResp.json();
    knownRoles = rolesJson.data?.roles || [];
    knownPermissions = permsJson.data?.permissions || [];
  } catch (_) {
    /* keep previous values */
  }
}

// ================================================================
// RENDER
// ================================================================

/**
 * Render the Policy Builder tab — rule list with pagination on the left,
 * inline rule editor on the right, and a deploy bar at the bottom.
 *
 * @param {HTMLElement} el - The main content container.
 */
function renderBuilder(el) {
  Promise.all([loadBuilderRules(builderPage), loadMeta()]).then(() => {
    const pg = builderPagination;
    el.innerHTML = `
    <div style="display:grid;grid-template-columns:340px 1fr;gap:16px;height:calc(100vh - var(--topbar-h) - 100px)">
      <div style="display:flex;flex-direction:column;overflow:hidden">
        <div class="card" style="flex:1;display:flex;flex-direction:column;overflow:hidden;margin-bottom:0">
          <div class="card-header">Rules<button class="btn btn-sm btn-primary" id="new-rule-btn">+ New Rule</button></div>
          <div style="margin-bottom:12px"><input id="b-search" placeholder="Search rules..." style="font-size:12px"></div>
          <div class="rule-list-container" id="rule-list" style="flex:1;overflow-y:auto">
            ${builderRules.map(r => `
              <div class="rule-row ${activeRule && activeRule.id === r.id ? 'active' : ''}" data-rule-id="${r.id}">
                <button class="toggle ${r.enabled !== false ? 'on' : ''}" data-toggle-id="${r.id}"></button>
                <span class="rule-name">${esc(r.name)}</span>
                <span class="rule-role badge badge-blue">${esc(r.role)}</span>
              </div>
            `).join('') || '<div style="padding:20px;text-align:center;color:var(--text-secondary)">No rules yet</div>'}
          </div>
          ${pg.total_pages > 1 ? renderPagination(pg) : ''}
        </div>
      </div>
      <div id="rule-editor" style="overflow-y:auto">
        ${activeRule ? renderRuleEditor() : '<div class="card" style="display:flex;align-items:center;justify-content:center;height:100%;color:var(--text-secondary)">Select a rule or create a new one</div>'}
      </div>
    </div>
    <div class="deploy-bar">
      <button class="btn btn-success" id="deploy-btn">Deploy to OPA</button>
      <div class="deploy-status" id="deploy-status"><span class="status-dot yellow"></span>Ready to deploy</div>
    </div>
    `;

    // Bind events
    document.getElementById('new-rule-btn').addEventListener('click', newRule);
    document.getElementById('deploy-btn').addEventListener('click', deployPolicies);
    document.getElementById('b-search').addEventListener('input', searchRules);

    // Rule list delegation
    document.getElementById('rule-list').addEventListener('click', (e) => {
      const toggleBtn = e.target.closest('[data-toggle-id]');
      if (toggleBtn) { e.stopPropagation(); toggleBuilderRule(toggleBtn.dataset.toggleId); return; }
      const row = e.target.closest('.rule-row');
      if (row) selectRule(row.dataset.ruleId);
    });

    bindEditorEvents();
  });
}

/**
 * Generate pagination HTML for the rule list.
 *
 * @param {Object} pg - Pagination metadata from the API.
 * @returns {string} HTML string.
 */
function renderPagination(pg) {
  return `<div class="pagination" id="pagination-container">
    <button class="page-btn" data-page="${pg.page - 1}" ${pg.has_previous ? '' : 'disabled'}>&#9664;</button>
    ${Array.from({ length: pg.total_pages }, (_, i) =>
      `<button class="page-btn ${pg.page === i + 1 ? 'active' : ''}" data-page="${i + 1}">${i + 1}</button>`
    ).join('')}
    <button class="page-btn" data-page="${pg.page + 1}" ${pg.has_next ? '' : 'disabled'}>&#9654;</button>
  </div>
  <div class="page-info">Showing ${(pg.page - 1) * pg.page_size + 1}-${Math.min(pg.page * pg.page_size, pg.total_items)} of ${pg.total_items} rules</div>`;
}

/**
 * Render the rule editor form.  Role and permission fields use a
 * combination of datalist (for suggestions) and free-text input
 * so that users can either pick existing values or type new ones.
 *
 * @returns {string} HTML string for the editor card.
 */
function renderRuleEditor() {
  const r = activeRule;
  const isNew = !r.id;
  const perms = r.permissions || [];

  // Build role options from known roles
  const roleOptions = knownRoles.map(role =>
    `<option value="${esc(role)}">`
  ).join('');

  // Build permission options (exclude already-added ones)
  const permOptions = knownPermissions.filter(p => !perms.includes(p)).map(p =>
    `<option value="${esc(p)}">`
  ).join('');

  return `<div class="card">
    <div class="card-header">${isNew ? 'New Rule' : 'Edit Rule'}</div>
    <div class="form-grid">
      <div><label>Rule Name</label><input id="r-name" value="${esc(r.name || '')}" placeholder="e.g. Catalog Owner Full Access"></div>
      <div><label>Description</label><input id="r-desc" value="${esc(r.description || '')}"></div>
    </div>
    <div class="form-grid" style="margin-top:12px">
      <div>
        <label>Role</label>
        <input id="r-role" list="role-suggestions" value="${esc(r.role || '')}" placeholder="Type or select a role..." autocomplete="off">
        <datalist id="role-suggestions">${roleOptions}</datalist>
        <div class="card-muted" style="margin-top:4px">Type a new role name or pick from existing</div>
      </div>
      <div>
        <label>Add Permission</label>
        <div style="display:flex;gap:4px">
          <input id="r-perm-input" list="perm-suggestions" placeholder="Type or select..." style="flex:1" autocomplete="off">
          <datalist id="perm-suggestions">${permOptions}</datalist>
          <button class="btn btn-sm btn-primary" id="add-perm-btn">Add</button>
        </div>
        <div class="card-muted" style="margin-top:4px">Format: resource:action (e.g. catalog:read)</div>
      </div>
    </div>
    <div id="r-perms" style="display:flex;flex-wrap:wrap;gap:4px;margin-top:8px">
      ${perms.map(p => `<span class="perm-tag">${esc(p)}<span class="x" data-perm="${p}">&#10005;</span></span>`).join('')}
    </div>
    <div class="section">
      <div class="section-title">Rego Preview</div>
      <div class="code-block" id="r-preview">Click "Preview" to see generated Rego</div>
    </div>
    <div style="display:flex;gap:8px;margin-top:16px">
      <button class="btn btn-primary" id="save-rule-btn">${isNew ? 'Create Rule' : 'Save Changes'}</button>
      <button class="btn btn-outline" id="preview-rego-btn">Preview Rego</button>
      ${!isNew ? '<button class="btn btn-danger" id="delete-rule-btn">Delete</button>' : ''}
      <button class="btn btn-outline" id="cancel-rule-btn">Cancel</button>
    </div>
  </div>`;
}

/**
 * Bind event listeners inside the rule editor.
 */
function bindEditorEvents() {
  const saveBtn = document.getElementById('save-rule-btn');
  const previewBtn = document.getElementById('preview-rego-btn');
  const deleteBtn = document.getElementById('delete-rule-btn');
  const cancelBtn = document.getElementById('cancel-rule-btn');
  const addPermBtn = document.getElementById('add-perm-btn');
  const permInput = document.getElementById('r-perm-input');
  const permsEl = document.getElementById('r-perms');
  const paginationEl = document.getElementById('pagination-container');

  if (saveBtn) saveBtn.addEventListener('click', saveRule);
  if (previewBtn) previewBtn.addEventListener('click', previewRego);
  if (deleteBtn) deleteBtn.addEventListener('click', deleteRule);
  if (cancelBtn) cancelBtn.addEventListener('click', () => {
    activeRule = null;
    renderBuilder(document.getElementById('main-content'));
  });

  // Add permission via button or Enter key
  if (addPermBtn && permInput) {
    addPermBtn.addEventListener('click', () => {
      addBuilderPerm(permInput.value.trim());
      permInput.value = '';
      permInput.focus();
    });
    permInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        e.preventDefault();
        addBuilderPerm(permInput.value.trim());
        permInput.value = '';
      }
    });
  }

  // Remove permission tag
  if (permsEl) permsEl.addEventListener('click', (e) => {
    const x = e.target.closest('.x[data-perm]');
    if (x) removeBuilderPerm(x.dataset.perm);
  });

  // Pagination
  if (paginationEl) paginationEl.addEventListener('click', (e) => {
    const btn = e.target.closest('.page-btn');
    if (btn && !btn.disabled) {
      loadBuilderRules(Number(btn.dataset.page)).then(() => renderBuilder(document.getElementById('main-content')));
    }
  });
}

// ================================================================
// CRUD HELPERS
// ================================================================

/**
 * Initialise a blank rule and re-render the builder to show the editor.
 */
function newRule() {
  activeRule = { name: '', description: '', role: '', permissions: [], enabled: true };
  renderBuilder(document.getElementById('main-content'));
}

/**
 * Select a rule by ID and re-render the builder to show its editor.
 *
 * @param {string} id - Rule ID.
 */
function selectRule(id) {
  activeRule = builderRules.find(r => r.id === id) || null;
  renderBuilder(document.getElementById('main-content'));
}

/**
 * Read the current permission tags from the editor DOM.
 *
 * @returns {string[]} Array of permission strings.
 */
function getBuilderPerms() {
  return Array.from(document.getElementById('r-perms').querySelectorAll('.perm-tag'))
    .map(t => t.textContent.replace('\u2715', '').trim());
}

/**
 * Append a permission tag to the editor if not already present.
 * Validates the resource:action format before adding.
 *
 * @param {string} v - Permission string (e.g. "catalog:read").
 */
function addBuilderPerm(v) {
  if (!v) return;
  if (getBuilderPerms().includes(v)) return;

  // Basic format check
  if (!/^[a-z][a-z0-9_-]*:[a-z][a-z0-9_-]*$/.test(v)) {
    alert('Permission must follow "resource:action" format using lowercase letters, digits, hyphens, underscores.\n\nExample: catalog:read, data-export:execute');
    return;
  }

  const el = document.getElementById('r-perms');
  el.insertAdjacentHTML('beforeend', `<span class="perm-tag">${esc(v)}<span class="x" data-perm="${v}">&#10005;</span></span>`);
}

/**
 * Remove a permission tag from the editor.
 *
 * @param {string} v - Permission string to remove.
 */
function removeBuilderPerm(v) {
  document.querySelectorAll('#r-perms .perm-tag').forEach(t => {
    if (t.textContent.replace('\u2715', '').trim() === v) t.remove();
  });
}

/**
 * Save (create or update) the currently edited rule via the API.
 */
async function saveRule() {
  const role = document.getElementById('r-role').value.trim();
  const body = {
    name: document.getElementById('r-name').value,
    description: document.getElementById('r-desc').value,
    role: role,
    permissions: getBuilderPerms(),
    enabled: activeRule.enabled !== false,
  };

  if (!body.name) { alert('Rule name is required'); return; }
  if (!body.role) { alert('Role is required'); return; }
  if (!body.permissions.length) { alert('At least one permission is required'); return; }

  const isNew = !activeRule.id;
  const resp = await fetch(isNew ? '/api/v1/rules' : `/api/v1/rules/${activeRule.id}`, {
    method: isNew ? 'POST' : 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const json = await resp.json();
  if (json.status === 'success') {
    activeRule = json.data.rule;
    renderBuilder(document.getElementById('main-content'));
  } else {
    alert(json.message || 'Error saving rule');
  }
}

/**
 * Delete the currently selected rule after confirmation.
 */
async function deleteRule() {
  if (!activeRule || !activeRule.id) return;
  if (!confirm(`Delete rule "${activeRule.name}"?`)) return;
  await fetch(`/api/v1/rules/${activeRule.id}`, { method: 'DELETE' });
  activeRule = null;
  renderBuilder(document.getElementById('main-content'));
}

/**
 * Toggle the enabled state of a rule.
 *
 * @param {string} id - Rule ID to toggle.
 */
async function toggleBuilderRule(id) {
  await fetch(`/api/v1/rules/${id}/toggle`, { method: 'PATCH' });
  renderBuilder(document.getElementById('main-content'));
}

/**
 * Fetch the Rego preview from the backend.
 */
/**
 * Build a rules array reflecting the current editor state merged with
 * all other saved rules — so the preview shows what "would" be
 * generated if the user saved and deployed.
 *
 * @returns {Object[]} Rules array for preview.
 */
function buildPreviewRules() {
  // Start with all saved rules
  const rules = builderRules.map(r => ({ ...r }));

  if (!activeRule) return rules;

  // Build the "live" version from the editor form
  const liveRule = {
    ...activeRule,
    name: document.getElementById('r-name')?.value || activeRule.name,
    description: document.getElementById('r-desc')?.value || activeRule.description,
    role: document.getElementById('r-role')?.value || activeRule.role,
    permissions: getBuilderPerms(),
    enabled: activeRule.enabled !== false,
  };

  if (activeRule.id) {
    // Editing existing — replace it in the list
    const idx = rules.findIndex(r => r.id === activeRule.id);
    if (idx >= 0) rules[idx] = liveRule;
    else rules.push(liveRule);
  } else {
    // New unsaved rule — append it
    rules.push(liveRule);
  }

  return rules;
}

async function previewRego() {
  const rules = buildPreviewRules();
  const resp = await fetch('/api/v1/policies/preview', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ rules }),
  });
  const json = await resp.json();
  document.getElementById('r-preview').textContent = json.data?.rego || 'Error';
}

/**
 * Deploy all enabled rules to OPA.
 */
async function deployPolicies() {
  const status = document.getElementById('deploy-status');
  status.innerHTML = '<span class="status-dot yellow"></span>Deploying...';
  const resp = await fetch('/api/v1/policies/deploy', { method: 'POST' });
  const json = await resp.json();
  const ok = json.status === 'success';
  status.innerHTML = `<span class="status-dot ${ok ? 'green' : 'red'}"></span>${ok ? 'Deployed' : 'Failed'}: ${json.data?.deployed_at ? new Date(json.data.deployed_at).toLocaleString() : ''}`;
  if (ok) {
    document.getElementById('deploy-modal-body').innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px">
        <h3>Deploy Successful</h3>
        <button class="btn btn-outline btn-sm" id="close-deploy-modal-btn">Close</button>
      </div>
      <div class="badge badge-green" style="margin-bottom:12px">${json.data.rules_count} rules deployed</div>
      <div class="section-title">Generated Rego</div>
      <div class="code-block">${esc(json.data?.rego || '')}</div>`;
    document.getElementById('deploy-modal').classList.add('show');
    document.getElementById('close-deploy-modal-btn').addEventListener('click', () => {
      document.getElementById('deploy-modal').classList.remove('show');
    });
  }
}

/**
 * Client-side filter of rule rows based on the search input.
 */
function searchRules() {
  const q = document.getElementById('b-search').value.toLowerCase();
  document.querySelectorAll('.rule-row').forEach(row => {
    const name = row.querySelector('.rule-name').textContent.toLowerCase();
    row.style.display = name.includes(q) ? '' : 'none';
  });
}

// ================================================================
// REGISTER
// ================================================================

registerTabRenderer('builder', renderBuilder);
