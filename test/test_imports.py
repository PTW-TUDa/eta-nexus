from __future__ import annotations

import importlib
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from eta_nexus.connections.connection import Connection
from eta_nexus.nodes.forecastsolar_node import ForecastsolarNode

REPO_ROOT = Path(__file__).parents[1]
UNRELATED_MODULES = {
    "eta_nexus.connections.influx_connection",
    "eta_nexus.connections.opcua_connection",
    "eta_nexus.connections.wetterdienst_connection",
    "eta_nexus.nodes.influx_node",
    "eta_nexus.nodes.opcua_node",
    "eta_nexus.nodes.wetterdienst_node",
}


def run_python(script: str) -> str:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(REPO_ROOT)
    result = subprocess.run(
        [sys.executable, "-c", textwrap.dedent(script)],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        check=False,
        text=True,
    )
    assert result.returncode == 0, result.stderr + result.stdout
    return result.stdout


def loaded_modules_after(import_statement: str) -> set[str]:
    indented_import_statement = textwrap.indent(import_statement, "        ")
    stdout = run_python(
        f"""
        import json
        import sys

{indented_import_statement}

        print(json.dumps(sorted(sys.modules)))
        """
    )
    return set(json.loads(stdout))


def assert_unrelated_connectors_not_loaded(modules: set[str]) -> None:
    assert not (modules & UNRELATED_MODULES)


@pytest.mark.parametrize(
    ("module_name", "expected_export"),
    [
        ("eta_nexus", "ConnectionManager"),
        ("eta_nexus.connections", "SmardConnection"),
        ("eta_nexus.nodes", "SmardNode"),
        ("eta_nexus.util", "ensure_timezone"),
    ],
)
def test_lazy_export_modules_include_public_exports_in_dir(module_name: str, expected_export: str) -> None:
    module = importlib.import_module(module_name)

    assert expected_export in dir(module)


@pytest.mark.parametrize(
    ("module_name", "export_name"),
    [
        ("eta_nexus", "LOG_INFO"),
        ("eta_nexus.connections", "Connection"),
        ("eta_nexus.nodes", "Node"),
        ("eta_nexus.util", "ensure_timezone"),
    ],
)
def test_lazy_export_modules_resolve_selected_public_exports(module_name: str, export_name: str) -> None:
    module = importlib.import_module(module_name)

    assert getattr(module, export_name) is not None


@pytest.mark.parametrize(
    "module_name",
    [
        "eta_nexus",
        "eta_nexus.connections",
        "eta_nexus.nodes",
        "eta_nexus.util",
    ],
)
def test_lazy_export_modules_reject_unknown_attributes(module_name: str) -> None:
    module = importlib.import_module(module_name)
    missing_export = "__eta_nexus_missing_export__"

    with pytest.raises(AttributeError, match="has no attribute"):
        getattr(module, missing_export)


def test_direct_smard_module_import_does_not_load_unrelated_connectors() -> None:
    modules = loaded_modules_after("import eta_nexus.connections.smard_connection")

    assert "eta_nexus.connections.smard_connection" in modules
    assert "eta_nexus.nodes.smard_node" in modules
    assert_unrelated_connectors_not_loaded(modules)


def test_smard_example_import_does_not_load_unrelated_connectors() -> None:
    modules = loaded_modules_after("import examples.connections.read_series_smard")

    assert "eta_nexus.connections.smard_connection" in modules
    assert "eta_nexus.nodes.smard_node" in modules
    assert_unrelated_connectors_not_loaded(modules)


def test_convenience_imports_remain_lazy_and_compatible() -> None:
    modules = loaded_modules_after(
        "from eta_nexus.connections import SmardConnection\n"
        "from eta_nexus.nodes import SmardNode\n"
        "assert SmardConnection.__name__ == 'SmardConnection'\n"
        "assert SmardNode.__name__ == 'SmardNode'"
    )

    assert "eta_nexus.connections.smard_connection" in modules
    assert "eta_nexus.nodes.smard_node" in modules
    assert_unrelated_connectors_not_loaded(modules)


def test_root_and_core_imports_do_not_load_unrelated_connectors() -> None:
    modules = loaded_modules_after(
        "import eta_nexus\n"
        "from eta_nexus.connections import Connection\n"
        "from eta_nexus.nodes import Node\n"
        "assert eta_nexus.__all__\n"
        "assert Connection.__name__ == 'Connection'\n"
        "assert Node.__name__ == 'Node'"
    )

    assert_unrelated_connectors_not_loaded(modules)


def test_lazy_registry_resolution_for_smard_node_and_connection() -> None:
    stdout = run_python(
        """
        import json
        import sys

        from eta_nexus.connections.connection import Connection
        from eta_nexus.nodes.node import Node

        node = Node(
            name="solar",
            url="https://smard.api.proxy.bund.dev/app",
            protocol="smard",
            filter=4068,
            region="DE",
        )
        connection = Connection.from_node(node)

        print(json.dumps({
            "node_class": type(node).__name__,
            "connection_class": type(connection).__name__,
            "modules": sorted(sys.modules),
        }))
        """
    )
    result = json.loads(stdout)

    assert result["node_class"] == "SmardNode"
    assert result["connection_class"] == "SmardConnection"
    assert_unrelated_connectors_not_loaded(set(result["modules"]))


def test_connection_from_node_populates_lazy_registry_when_connector_is_not_registered() -> None:
    original_connection_class = Connection._registry.pop("forecast_solar", None)
    try:
        node = ForecastsolarNode(
            name="solar",
            url="",
            protocol="forecast_solar",
            endpoint="estimate",
            latitude=9,
            longitude=8,
            declination=1,
            azimuth=2,
            kwp=3,
        )

        connection = Connection.from_node(node)

        assert type(connection).__name__ == "ForecastsolarConnection"
        assert Connection._registry["forecast_solar"] is type(connection)
    finally:
        if original_connection_class is None:
            Connection._registry.pop("forecast_solar", None)
        else:
            Connection._registry["forecast_solar"] = original_connection_class
