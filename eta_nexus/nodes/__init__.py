from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from eta_nexus.nodes.emonio_node import EmonioNode as EmonioNode
    from eta_nexus.nodes.eneffco_node import EneffcoNode as EneffcoNode
    from eta_nexus.nodes.entsoe_node import EntsoeNode as EntsoeNode
    from eta_nexus.nodes.forecastsolar_node import ForecastsolarNode as ForecastsolarNode
    from eta_nexus.nodes.influx_node import InfluxNode as InfluxNode
    from eta_nexus.nodes.local_node import LocalNode as LocalNode
    from eta_nexus.nodes.modbus_node import ModbusNode as ModbusNode
    from eta_nexus.nodes.node import Node as Node
    from eta_nexus.nodes.node_utils import name_map_from_node_sequence as name_map_from_node_sequence
    from eta_nexus.nodes.opcua_node import OpcuaNode as OpcuaNode
    from eta_nexus.nodes.smard_node import SmardNode as SmardNode
    from eta_nexus.nodes.wetterdienst_node import (
        WetterdienstNode as WetterdienstNode,
        WetterdienstObservationNode as WetterdienstObservationNode,
        WetterdienstPredictionNode as WetterdienstPredictionNode,
    )


_EXPORTS = {
    "EmonioNode": ("eta_nexus.nodes.emonio_node", "EmonioNode"),
    "EneffcoNode": ("eta_nexus.nodes.eneffco_node", "EneffcoNode"),
    "EntsoeNode": ("eta_nexus.nodes.entsoe_node", "EntsoeNode"),
    "ForecastsolarNode": ("eta_nexus.nodes.forecastsolar_node", "ForecastsolarNode"),
    "InfluxNode": ("eta_nexus.nodes.influx_node", "InfluxNode"),
    "LocalNode": ("eta_nexus.nodes.local_node", "LocalNode"),
    "ModbusNode": ("eta_nexus.nodes.modbus_node", "ModbusNode"),
    "Node": ("eta_nexus.nodes.node", "Node"),
    "OpcuaNode": ("eta_nexus.nodes.opcua_node", "OpcuaNode"),
    "SmardNode": ("eta_nexus.nodes.smard_node", "SmardNode"),
    "WetterdienstNode": ("eta_nexus.nodes.wetterdienst_node", "WetterdienstNode"),
    "WetterdienstObservationNode": ("eta_nexus.nodes.wetterdienst_node", "WetterdienstObservationNode"),
    "WetterdienstPredictionNode": ("eta_nexus.nodes.wetterdienst_node", "WetterdienstPredictionNode"),
    "name_map_from_node_sequence": ("eta_nexus.nodes.node_utils", "name_map_from_node_sequence"),
}

__all__ = [
    "EmonioNode",
    "EneffcoNode",
    "EntsoeNode",
    "ForecastsolarNode",
    "InfluxNode",
    "LocalNode",
    "ModbusNode",
    "Node",
    "OpcuaNode",
    "SmardNode",
    "WetterdienstNode",
    "WetterdienstObservationNode",
    "WetterdienstPredictionNode",
    "name_map_from_node_sequence",
]


# Let type checkers reject names that are not declared above.
if not TYPE_CHECKING:

    def __getattr__(name: str) -> Any:
        try:
            module_name, attr_name = _EXPORTS[name]
        except KeyError as error:
            raise AttributeError(f"module {__name__!r} has no attribute {name!r}") from error

        value = getattr(import_module(module_name), attr_name)
        globals()[name] = value
        return value


def __dir__() -> list[str]:
    return sorted((*globals(), *__all__))
