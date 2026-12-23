from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from eta_nexus.connections.connection import (
        Connection as Connection,
        RESTConnection as RESTConnection,
    )
    from eta_nexus.connections.emonio_connection import EmonioConnection as EmonioConnection
    from eta_nexus.connections.eneffco_connection import EneffcoConnection as EneffcoConnection
    from eta_nexus.connections.entsoe_connection import EntsoeConnection as EntsoeConnection
    from eta_nexus.connections.forecastsolar_connection import ForecastsolarConnection as ForecastsolarConnection
    from eta_nexus.connections.influx_connection import InfluxConnection as InfluxConnection
    from eta_nexus.connections.modbus_connection import ModbusConnection as ModbusConnection
    from eta_nexus.connections.opcua_connection import OpcuaConnection as OpcuaConnection
    from eta_nexus.connections.smard_connection import SmardConnection as SmardConnection
    from eta_nexus.connections.wetterdienst_connection import (
        WetterdienstConnection as WetterdienstConnection,
        WetterdienstObservationConnection as WetterdienstObservationConnection,
        WetterdienstPredictionConnection as WetterdienstPredictionConnection,
    )


_EXPORTS = {
    "Connection": ("eta_nexus.connections.connection", "Connection"),
    "EmonioConnection": ("eta_nexus.connections.emonio_connection", "EmonioConnection"),
    "EneffcoConnection": ("eta_nexus.connections.eneffco_connection", "EneffcoConnection"),
    "EntsoeConnection": ("eta_nexus.connections.entsoe_connection", "EntsoeConnection"),
    "ForecastsolarConnection": ("eta_nexus.connections.forecastsolar_connection", "ForecastsolarConnection"),
    "InfluxConnection": ("eta_nexus.connections.influx_connection", "InfluxConnection"),
    "ModbusConnection": ("eta_nexus.connections.modbus_connection", "ModbusConnection"),
    "OpcuaConnection": ("eta_nexus.connections.opcua_connection", "OpcuaConnection"),
    "RESTConnection": ("eta_nexus.connections.connection", "RESTConnection"),
    "SmardConnection": ("eta_nexus.connections.smard_connection", "SmardConnection"),
    "WetterdienstConnection": ("eta_nexus.connections.wetterdienst_connection", "WetterdienstConnection"),
    "WetterdienstObservationConnection": (
        "eta_nexus.connections.wetterdienst_connection",
        "WetterdienstObservationConnection",
    ),
    "WetterdienstPredictionConnection": (
        "eta_nexus.connections.wetterdienst_connection",
        "WetterdienstPredictionConnection",
    ),
}

__all__ = [
    "Connection",
    "EmonioConnection",
    "EneffcoConnection",
    "EntsoeConnection",
    "ForecastsolarConnection",
    "InfluxConnection",
    "ModbusConnection",
    "OpcuaConnection",
    "RESTConnection",
    "SmardConnection",
    "WetterdienstConnection",
    "WetterdienstObservationConnection",
    "WetterdienstPredictionConnection",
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
