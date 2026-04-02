package ds.authz_test

import rego.v1
import data.ds.authz

# =============================================================================
# OPA Native Rego Tests
# Run with: opa test policies/ policies/tests/ -v
# =============================================================================

# ---------------------------------------------------------------------------
# catalog_owner — Full access including cross-node capabilities
# ---------------------------------------------------------------------------

test_catalog_owner_gets_all_permissions if {
    result := authz.decision with input as {
        "name": "Owner User",
        "email": "owner@uva.nl",
        "role": "catalog_owner",
        "institute": "uva"
    }
    result.permissions == [
        "catalog:read",
        "catalog:create",
        "catalog:update",
        "catalog:delete",
        "decentralized-search:execute",
        "federated-learning:execute"
    ]
}

test_catalog_owner_has_decentralized_search if {
    result := authz.decision with input as {
        "name": "Owner", "email": "o@uva.nl",
        "role": "catalog_owner", "institute": "uva"
    }
    "decentralized-search:execute" in result.permissions
}

test_catalog_owner_has_federated_learning if {
    result := authz.decision with input as {
        "name": "Owner", "email": "o@uva.nl",
        "role": "catalog_owner", "institute": "uva"
    }
    "federated-learning:execute" in result.permissions
}

test_catalog_owner_has_catalog_crud if {
    result := authz.decision with input as {
        "name": "Owner", "email": "o@uva.nl",
        "role": "catalog_owner", "institute": "uva"
    }
    "catalog:read" in result.permissions
    "catalog:create" in result.permissions
    "catalog:update" in result.permissions
    "catalog:delete" in result.permissions
}

test_catalog_owner_any_institute if {
    result := authz.decision with input as {
        "name": "Owner", "email": "o@amc.nl",
        "role": "catalog_owner", "institute": "amc"
    }
    count(result.permissions) == 6
}

# ---------------------------------------------------------------------------
# catalog_creator — Local CRUD only, NO cross-node capabilities
# ---------------------------------------------------------------------------

test_catalog_creator_gets_crud_permissions if {
    result := authz.decision with input as {
        "name": "Creator User",
        "email": "creator@uva.nl",
        "role": "catalog_creator",
        "institute": "uva"
    }
    result.permissions == [
        "catalog:read",
        "catalog:create",
        "catalog:update",
        "catalog:delete"
    ]
}

test_catalog_creator_no_decentralized_search if {
    result := authz.decision with input as {
        "name": "Creator", "email": "c@uva.nl",
        "role": "catalog_creator", "institute": "uva"
    }
    not "decentralized-search:execute" in result.permissions
}

test_catalog_creator_no_federated_learning if {
    result := authz.decision with input as {
        "name": "Creator", "email": "c@uva.nl",
        "role": "catalog_creator", "institute": "uva"
    }
    not "federated-learning:execute" in result.permissions
}

test_catalog_creator_has_exactly_4_permissions if {
    result := authz.decision with input as {
        "name": "Creator", "email": "c@vu.nl",
        "role": "catalog_creator", "institute": "vu"
    }
    count(result.permissions) == 4
}

# ---------------------------------------------------------------------------
# catalog_consumer — Read only
# ---------------------------------------------------------------------------

test_catalog_consumer_gets_read_only if {
    result := authz.decision with input as {
        "name": "Consumer User",
        "email": "consumer@uva.nl",
        "role": "catalog_consumer",
        "institute": "uva"
    }
    result.permissions == ["catalog:read"]
}

test_catalog_consumer_no_write if {
    result := authz.decision with input as {
        "name": "Consumer", "email": "c@uva.nl",
        "role": "catalog_consumer", "institute": "uva"
    }
    not "catalog:create" in result.permissions
    not "catalog:update" in result.permissions
    not "catalog:delete" in result.permissions
}

test_catalog_consumer_no_cross_node if {
    result := authz.decision with input as {
        "name": "Consumer", "email": "c@uva.nl",
        "role": "catalog_consumer", "institute": "uva"
    }
    not "decentralized-search:execute" in result.permissions
    not "federated-learning:execute" in result.permissions
}

test_catalog_consumer_has_exactly_1_permission if {
    result := authz.decision with input as {
        "name": "Consumer", "email": "c@ki.nl",
        "role": "catalog_consumer", "institute": "ki"
    }
    count(result.permissions) == 1
}

# ---------------------------------------------------------------------------
# Unknown / invalid roles — should get empty permissions (default deny)
# ---------------------------------------------------------------------------

test_unknown_role_gets_empty_permissions if {
    result := authz.decision with input as {
        "name": "Unknown", "email": "u@uva.nl",
        "role": "unknown_role", "institute": "uva"
    }
    result.permissions == []
}

test_empty_role_gets_empty_permissions if {
    result := authz.decision with input as {
        "name": "Empty", "email": "e@uva.nl",
        "role": "", "institute": "uva"
    }
    result.permissions == []
}

# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------

test_owner_different_institutes_same_permissions if {
    result_uva := authz.decision with input as {
        "name": "O", "email": "o@uva.nl",
        "role": "catalog_owner", "institute": "uva"
    }
    result_amc := authz.decision with input as {
        "name": "O", "email": "o@amc.nl",
        "role": "catalog_owner", "institute": "amc"
    }
    result_uva.permissions == result_amc.permissions
}
