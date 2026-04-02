# Policy Engine

Standalone policy-as-code microservice that evaluates user
permissions based on role and institute. Built with **FastAPI** and
**Open Policy Agent (OPA)**, designed with a layered architecture
so the policy engine can be swapped without touching business logic.

## Architecture

```
Request -> FastAPI Routes -> Services -> Adapters -> OPA
                                |
                           Repositories -> JSON / DB
```

**Key design patterns:**

- **Adapter pattern** — `PolicyEngine` protocol in
  `adapters/policy_engine.py`; swap `OpaAdapter` for Cedar,
  custom engine, etc. in `dependencies.py`
- **Strategy pattern** — `RegoGenerationStrategy` in
  `services/rego_generator.py`; swap between permission-based,
  RBAC, or ABAC Rego generation
- **Dependency injection** — single wiring point at
  `core/dependencies.py`; change one line to swap any implementation
- **Protocol classes** — structural typing (no inheritance required);
  any class with the right methods satisfies the interface

## Project Structure

```
ds-policy-engine/
├── docker-compose.yml          # OPA + Policy Engine services
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── app/
│   │   ├── main.py             # App factory, lifespan, exception handlers
│   │   ├── config.py           # Pydantic Settings (env-based config)
│   │   ├── core/
│   │   │   ├── constants.py    # Seed roles, permissions, default matrix
│   │   │   ├── dependencies.py # DI wiring (swap implementations here)
│   │   │   └── exceptions.py   # Custom exception hierarchy
│   │   ├── models/
│   │   │   ├── policy.py       # PolicyEvaluationRequest
│   │   │   ├── rule.py         # RuleCreate, RuleUpdate, pagination models
│   │   │   └── responses.py    # Unified ApiResponse envelope
│   │   ├── adapters/
│   │   │   ├── policy_engine.py    # Protocol interface
│   │   │   └── opa_adapter.py      # OPA HTTP implementation
│   │   ├── repositories/
│   │   │   ├── rule_repository.py      # Protocol interface
│   │   │   └── json_rule_repository.py # JSON file implementation
│   │   ├── services/
│   │   │   ├── rego_generator.py       # Strategy pattern for Rego generation
│   │   │   ├── policy_evaluation.py    # Evaluate user permissions
│   │   │   ├── policy_deployer.py      # Generate + push + save Rego
│   │   │   ├── rule_management.py      # CRUD + validation + pagination
│   │   │   └── decision_matrix.py      # Live role-permission matrix
│   │   └── routes/
│   │       ├── policy.py           # POST /evaluate, /deploy, /preview
│   │       ├── rules.py            # Full CRUD + /meta/roles, /meta/permissions
│   │       ├── decision_matrix.py  # GET /decision-matrix
│   │       ├── opa_management.py   # OPA proxy (list/delete policies, health)
│   │       ├── health.py           # GET /health
│   │       └── ui.py               # Serves dashboard at /
│   └── tests/
│       ├── conftest.py             # MockPolicyEngine, InMemoryRuleRepository
│       ├── unit/                   # 4 test files (48 tests)
│       └── integration/            # 3 test files (44 tests)
├── frontend/
│   ├── index.html                  # Shell (loads ES modules)
│   ├── css/styles.css              # Theme system (dark/light/auto)
│   └── js/
│       ├── app.js                  # Init, sidebar, theme, drag-drop
│       ├── tester.js               # Policy Tester tab
│       ├── builder.js              # Policy Builder tab (CRUD)
│       ├── manager.js              # Policy Manager tab (matrix + policies)
│       └── reference.js            # API Reference tab (Swagger iframe)
└── policies/
    ├── seed_rules.json             # Seed rules (3 roles, 6 permissions)
    ├── authz.rego                  # Auto-generated Rego (after deploy)
    └── tests/
        └── authz_test.rego         # 16 OPA native Rego tests
```

## Quick Start

### Prerequisites

- Docker and Docker Compose

### Run

```bash
docker compose up -d
```

This starts:
- **OPA** on port `8181` (internal, healthchecked)
- **Policy Engine** on port `8800` (exposed)

Seed policies are automatically deployed to OPA on startup.

### Access

| URL | Description |
|-----|-------------|
| http://localhost:8800 | Dashboard UI |
| http://localhost:8800/docs | Swagger API docs |
| http://localhost:8800/redoc | ReDoc API docs |

### Rebuild After Changes

```bash
docker compose down
docker compose build --no-cache policy-engine
docker compose up -d
```

## API Reference

All endpoints return a unified response envelope:

```json
{
  "status": "success",
  "status_code": 200,
  "message": "...",
  "data": { ... },
  "error": null,
  "metadata": { "timestamp": "...", "request_id": "...", "version": "0.1.0" }
}
```

### Policy Evaluation

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/policies/evaluate` | Evaluate user permissions |
| POST | `/api/v1/policies/deploy` | Deploy rules to OPA |
| POST | `/api/v1/policies/preview` | Preview generated Rego |

**Evaluate request:**

```json
POST /api/v1/policies/evaluate
{
  "name": "John Doe",
  "email": "user@uva.nl",
  "role": "catalog_owner",
  "institute": "uva"
}
```

**Response:**

```json
{
  "status": "success",
  "data": {
    "permissions": [
      "catalog:read",
      "catalog:create",
      "catalog:update",
      "catalog:delete",
      "decentralized-search:execute",
      "federated-learning:execute"
    ]
  }
}
```

### Rules CRUD

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/rules` | List rules (paginated, filterable) |
| POST | `/api/v1/rules` | Create rule |
| GET | `/api/v1/rules/{rule_id}` | Get single rule |
| PUT | `/api/v1/rules/{rule_id}` | Update rule |
| DELETE | `/api/v1/rules/{rule_id}` | Delete rule |
| PATCH | `/api/v1/rules/{rule_id}/toggle` | Toggle enabled/disabled |
| GET | `/api/v1/rules/meta/roles` | List all known roles |
| GET | `/api/v1/rules/meta/permissions` | List all known permissions |

**Query parameters for list:**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `page` | int | 1 | Page number |
| `page_size` | int | 10 | Items per page (max 50) |
| `sort_by` | string | created_at | Sort field |
| `sort_order` | string | desc | asc or desc |
| `role` | string | - | Filter by role |
| `enabled` | bool | - | Filter by enabled state |
| `search` | string | - | Search by rule name |

### Other Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/decision-matrix` | Live role-permission matrix |
| GET | `/api/v1/opa/policies` | List policies loaded in OPA |
| DELETE | `/api/v1/opa/policies/{id}` | Remove policy from OPA |
| GET | `/api/v1/opa/health` | OPA health check |
| GET | `/health` | Service health check |

## Dynamic Roles and Permissions

Roles and permissions are **not hardcoded** — you can create custom
values through the Policy Builder UI or the API.

**Validation rules:**
- **Roles:** lowercase, starts with letter,
  letters/digits/underscores, 2-64 chars
  (e.g. `data_steward`, `node_admin`)
- **Permissions:** `resource:action` format, lowercase with
  hyphens/underscores
  (e.g. `data-export:execute`, `audit:read`)

**Seed values (shipped by default):**

| Role | Permissions |
|------|-------------|
| `catalog_owner` | All 6 permissions |
| `catalog_creator` | catalog:read, catalog:create, catalog:update, catalog:delete |
| `catalog_consumer` | catalog:read |

**Adding custom roles/permissions:**

1. Policy Builder UI: type a new role name or permission in the
   input fields
2. API: POST `/api/v1/rules` with any valid role/permission strings
3. Deploy to OPA to activate

## Testing

### Three Test Layers

**1. OPA Rego tests** (16 tests) — native OPA test framework:

```bash
# Fetch current Rego from the running service
curl -s -X POST http://localhost:8800/api/v1/policies/preview | \
  python -c "import sys,json; print(json.load(sys.stdin)['data']['rego'])" > policies/authz.rego

# Run OPA tests
docker run --rm -v "$(pwd)/policies:/policies" \
  openpolicyagent/opa:latest test /policies/authz.rego /policies/tests/ -v
```

**2. Python unit tests** (48 tests) — services and business logic:

```bash
docker compose exec policy-engine python -m pytest tests/unit/ -v
```

**3. Python integration tests** (44 tests) — HTTP endpoints end-to-end:

```bash
docker compose exec policy-engine python -m pytest tests/integration/ -v
```

**Run all Python tests:**

```bash
docker compose exec policy-engine python -m pytest tests/ -v
```

### Linting and Formatting

Uses [ruff](https://docs.astral.sh/ruff/) for both linting and formatting.
Config lives in `pyproject.toml` (line-length 100).

```bash
# Lint check
docker compose exec policy-engine \
  ruff check app/ tests/

# Auto-fix lint issues
docker compose exec policy-engine \
  ruff check app/ tests/ --fix

# Format check
docker compose exec policy-engine \
  ruff format --check app/ tests/

# Auto-format
docker compose exec policy-engine \
  ruff format app/ tests/
```

**Enabled rule sets:** pycodestyle, pyflakes, isort, pep8-naming,
pyupgrade, flake8-bugbear, flake8-simplify, and ruff-specific rules.

## Configuration

Environment variables (set in `docker-compose.yml`):

| Variable | Default | Description |
|----------|---------|-------------|
| `OPA_BASE_URL` | `http://opa:8181` | OPA server URL |
| `OPA_TIMEOUT` | `3.0` | HTTP timeout for OPA calls (seconds) |
| `OPA_POLICY_PATH` | `ds/authz/decision` | OPA data path for decisions |
| `POLICIES_DIR` | `/app/policies` | Directory for rule manifest and Rego files |
| `LOG_LEVEL` | `INFO` | Logging level |
| `APP_VERSION` | `0.1.0` | Displayed in UI and health endpoint |

## Dashboard UI

The dashboard runs at http://localhost:8800 with four tabs:

- **Policy Tester** — evaluate permissions with quick scenarios
  and a live decision log
- **Policy Builder** — full CRUD for rules, live Rego preview,
  one-click deploy to OPA
- **Policy Manager** — decision matrix, loaded OPA policies,
  OPA API reference
- **API Reference** — embedded Swagger UI with dark mode support

**UI features:**
- Dark/light/system theme (persisted in localStorage)
- Collapsible sidebar with drag-and-drop tab reordering
- Modular ES modules (no build tool required)

## Extending

### Swap the policy engine (e.g. OPA to Cedar)

1. Create a new adapter implementing the `PolicyEngine` protocol
2. Change one line in `core/dependencies.py`:
   ```python
   def get_policy_engine():
       return CedarAdapter(settings)
   ```

### Add RBAC/ABAC Rego generation

1. Implement a new class satisfying `RegoGenerationStrategy`
2. Swap in `core/dependencies.py`:
   ```python
   def get_rego_strategy():
       return RbacRegoStrategy()
   ```

### Switch from JSON to database storage

1. Implement the `RuleRepository` protocol with your DB client
2. Swap in `core/dependencies.py`:
   ```python
   def get_rule_repository():
       return PostgresRuleRepository(settings.database_url)
   ```

## Multi-Node Deployment

Each node (e.g. UVA, KI, HUS) runs its own Policy Engine instance
with its own `seed_rules.json`. The `institute` field in evaluation
requests identifies the requesting node. Each instance independently
manages its own policies and permissions.
