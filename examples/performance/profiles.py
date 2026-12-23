"""Fixed input sizes for the ConnectionManager performance example."""

from __future__ import annotations

from typing import Any, Final

PROFILES: Final[dict[str, dict[str, Any]]] = {
    "minimal": {
        "nodes": {"opcua": 20, "modbus": 10, "smard": 5},
        "connections": {"opcua": 1, "modbus": 1, "smard": 1},
        "observe_nodes_per_connection": 3,
        "writable_nodes_per_connection": 2,
    },
    "medium": {
        "nodes": {"opcua": 100, "modbus": 50, "smard": 20},
        "connections": {"opcua": 3, "modbus": 3, "smard": 1},
        "observe_nodes_per_connection": 3,
        "writable_nodes_per_connection": 2,
    },
    "maximum": {
        "nodes": {"opcua": 500, "modbus": 250, "smard": 40},
        "connections": {"opcua": 10, "modbus": 10, "smard": 1},
        "observe_nodes_per_connection": 3,
        "writable_nodes_per_connection": 2,
    },
}
