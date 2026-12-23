from __future__ import annotations

from types import SimpleNamespace

from eta_nexus.connection_manager import ConnectionManager
from eta_nexus.connections import InfluxConnection, ModbusConnection
from eta_nexus.nodes import LocalNode, ModbusNode
from eta_nexus.servers import ModbusServer, OpcuaServer
from eta_nexus.subscription_handlers import DFSubscriptionHandler, MultiSubscriptionHandler
from eta_nexus.util import url_parse


def _modbus_node() -> ModbusNode:
    return ModbusNode(
        "temperature",
        "modbus.tcp://admin:secret@plc.example.org",
        "modbus",
        mb_register="holding",
        mb_channel=1,
        mb_byteorder="big",
    )


def test_node_str_is_concise_and_uses_the_protocol() -> None:
    node = LocalNode("setpoint", "https://example.org", "local")

    assert str(node) != repr(node)
    assert all(part in str(node) for part in ("local", "setpoint", "example.org"))


def test_node_repr_redacts_url_credentials_paths_and_query_parameters() -> None:
    node = LocalNode("private", "https://admin:secret@example.org/path?api_token=topsecret", "local")

    representation = repr(node)

    assert "example.org" in representation
    assert all(secret not in representation for secret in ("admin", "secret", "path", "api_token", "topsecret"))


def test_node_representations_tolerate_an_invalid_url_port() -> None:
    node = LocalNode("private", "https://example.org:not-a-port/path?api_token=topsecret", "local")

    for representation in (str(node), repr(node)):
        assert "example.org" in representation
        assert all(secret not in representation for secret in ("path", "api_token", "topsecret"))


def test_connection_representations_are_useful_and_hide_credentials() -> None:
    connection = ModbusConnection.from_node(_modbus_node())

    for representation in (str(connection), repr(connection)):
        assert all(part in representation for part in ("ModbusConnection", "plc.example.org", "nodes=1"))
        assert "admin" not in representation
        assert "secret" not in representation


def test_influx_representation_includes_database_identity() -> None:
    connection = object.__new__(InfluxConnection)
    connection.url_parsed, _, _ = url_parse("https://influx.example.org")
    connection.selected_nodes = set()
    connection.database = "production"

    for representation in (str(connection), repr(connection)):
        assert all(
            part in representation for part in ("InfluxConnection", "influx.example.org", "database", "production")
        )


def test_connection_manager_representations_are_concise() -> None:
    manager = ConnectionManager([_modbus_node()], name="demo")
    unnamed_manager = ConnectionManager([_modbus_node()])

    for representation in (str(manager), repr(manager)):
        assert all(
            part in representation for part in ("ConnectionManager", "demo", "connections=1", "nodes=1", "step=0")
        )
    assert "None" in str(unnamed_manager)


def test_server_representations_only_include_operational_state() -> None:
    modbus_server = object.__new__(ModbusServer)
    modbus_server.url_parsed, _, _ = url_parse("modbus.tcp://127.0.0.1:502")
    modbus_server.nodes = None
    modbus_server._server = SimpleNamespace(is_run=True)

    opcua_server = object.__new__(OpcuaServer)
    opcua_server.url_parsed, _, _ = url_parse("opc.tcp://127.0.0.1:4840")
    opcua_server.nodes = []
    opcua_server._server = SimpleNamespace(
        aio_obj=SimpleNamespace(bserver=SimpleNamespace(_server=SimpleNamespace(_serving=True)))
    )

    for server, expected_type, expected_endpoint in (
        (modbus_server, "ModbusServer", "127.0.0.1:502"),
        (opcua_server, "OpcuaServer", "127.0.0.1:4840"),
    ):
        for representation in (str(server), repr(server)):
            assert all(part in representation for part in (expected_type, expected_endpoint, "active=True"))
        assert "nodes=0" in repr(server)


def test_subscription_handler_representations_do_not_render_data_or_handlers() -> None:
    dataframe_handler = DFSubscriptionHandler(write_interval=0.5, size_limit=10, auto_fillna=False)
    with dataframe_handler._data_lock:
        dataframe_handler._data.loc[0, "temperature"] = "received-value"
    multi_handler = MultiSubscriptionHandler()
    multi_handler.register(dataframe_handler)

    dataframe_representation = repr(dataframe_handler)
    assert all(
        part in dataframe_representation
        for part in ("DFSubscriptionHandler", "write_interval=0.5", "rows=1", "columns=1", "size_limit=10")
    )
    assert "received-value" not in dataframe_representation
    assert "temperature" not in dataframe_representation

    multi_representation = repr(multi_handler)
    assert all(part in multi_representation for part in ("MultiSubscriptionHandler", "handlers=1"))
    assert "DFSubscriptionHandler" not in multi_representation
