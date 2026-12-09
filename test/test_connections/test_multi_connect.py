import asyncio

import pandas as pd
import pytest
from pyModbusTCP import client as mbclient

from eta_nexus.connections import EneffcoConnection
from eta_nexus.connections.connection import Connection
from eta_nexus.nodes import Node
from eta_nexus.servers import OpcuaServer
from eta_nexus.subscription_handlers import CsvSubscriptionHandler
from test.conftest import stop_execution
from test.utilities.pyModbusTCP.client import ModbusClient as MockModbusClient

node = Node(
    "Pu3.425.Mech_n",
    "opc.tcp://192.168.115.10:48050",
    "opcua",
    opc_id="ns=6;s=.HLK.System_425.Pumpe_425.Zustand.Drehzahl",
)
ip = "127.0.0.1"  # local ip address


@pytest.fixture(autouse=True)
def local_server(config_opcua_port):
    server = OpcuaServer(5, ip=ip, port=config_opcua_port)
    yield server
    server.stop()


@pytest.fixture(autouse=True)
def _mock_client(monkeypatch):
    monkeypatch.setattr(mbclient, "ModbusClient", MockModbusClient)
    # This integration checks subscription routing; API behavior is covered by VCR tests.
    monkeypatch.setattr(
        EneffcoConnection,
        "read_series",
        lambda self, start, end, nodes, **kwargs: pd.DataFrame(
            {node.name: [1.0] for node in nodes}, index=pd.DatetimeIndex([start])
        ),
    )
    monkeypatch.delenv("ENEFFCO_API_TOKEN", raising=False)


def test_multi_connect(config_nodes_file, config_eneffco, temp_dir):
    nodes = Node.from_excel(config_nodes_file["file"], config_nodes_file["sheet"])

    connections = Connection.from_nodes(nodes, usr=config_eneffco["user"], pwd=config_eneffco["pw"])

    subscription_handler = CsvSubscriptionHandler(temp_dir / "multi_connect_test_output.csv")
    loop = asyncio.get_event_loop()

    try:
        for connection in connections.values():
            connection.subscribe(subscription_handler)

        loop.run_until_complete(stop_execution(3))

    except KeyboardInterrupt:
        pass
    finally:
        for connection in connections.values():
            connection.close_sub()

        try:
            subscription_handler.close()
        except Exception:
            pass
