import asyncio
from ast import literal_eval
from datetime import datetime, timedelta
from unittest.mock import Mock

import pandas as pd
import pytest
import requests_cache
from dateutil import tz

from eta_nexus.connections import EneffcoConnection
from eta_nexus.nodes import Node
from eta_nexus.subscription_handlers import DFSubscriptionHandler
from test.utilities.vcr.eneffco import BASE_URL, FROM_TIME, POINT_CODES, TO_TIME, normalize_request

pytestmark = [pytest.mark.vcr("reads.yaml"), pytest.mark.block_network]
START = datetime.fromisoformat(FROM_TIME)
END = datetime.fromisoformat(TO_TIME)

# Results used for local tests
sample_series = pd.Series(
    data=[1, 2, 3], index=pd.DatetimeIndex(["2020-11-05 10:00:00", "2020-11-05 10:00:01.1", "2020-11-05 10:15:01.7"])
)


@pytest.fixture
def config_eneffco():
    return {"user": "dummy-user", "pw": "dummy-password", "url": BASE_URL}


@pytest.fixture
def vcr_config():
    return {
        "match_on": ["method", "uri"],
        "allow_playback_repeats": True,
        "filter_headers": ["authorization", "cookie"],
        "before_record_request": normalize_request,
    }


@pytest.fixture
def eneffco_nodes(config_eneffco):
    return {
        "node": Node(
            "CH1.Elek_U.L1-N",
            config_eneffco["url"],
            "eneffco",
            eneffco_code=POINT_CODES[0],
        ),
        "node2": Node("Pu3.425.ThHy_Q", config_eneffco["url"], "eneffco", eneffco_code=POINT_CODES[1]),
        "node_write": Node("RM.Elek_P.Progn", config_eneffco["url"], "eneffco", eneffco_code=POINT_CODES[0]),
    }


async def stop_execution(sleep_time):
    await asyncio.sleep(sleep_time)
    raise KeyboardInterrupt


@pytest.fixture(autouse=True)
def connection(monkeypatch):
    monkeypatch.setattr(
        EneffcoConnection, "_initialize_session", lambda self: requests_cache.CachedSession(backend="memory")
    )
    monkeypatch.delenv("ENEFFCO_API_TOKEN", raising=False)


@pytest.fixture
def fixed_time(monkeypatch):
    monkeypatch.setattr(
        "eta_nexus.connections.eneffco_connection.datetime",
        Mock(now=Mock(return_value=END.astimezone(tz.tzlocal()).replace(tzinfo=None))),
    )


def test_eneffco_read(config_eneffco, eneffco_nodes, fixed_time):
    """Test eneffco read function"""
    # Test reading a single node
    server = EneffcoConnection(eneffco_nodes["node"].url, config_eneffco["user"], config_eneffco["pw"])
    res = server.read_series(
        START,
        END,
        [eneffco_nodes["node"], eneffco_nodes["node2"]],
        timedelta(seconds=60),
    )

    assert isinstance(res, pd.DataFrame)
    assert set(res.columns) == {"CH1.Elek_U.L1-N", "Pu3.425.ThHy_Q"}
    assert str(res.index.tz) == "UTC"
    assert not res.empty

    res2 = server.read({eneffco_nodes["node"], eneffco_nodes["node2"]})
    assert isinstance(res2, pd.DataFrame)
    # Only the second point has a measurement in this recorded one-second window.
    assert set(res2.columns) == {"Pu3.425.ThHy_Q"}
    assert len(res2.index) == 1
    assert str(res2.index.tz) == "UTC"
    assert res2.index.min() >= END - timedelta(seconds=1)
    assert res2.index.max() < END


def test_eneffco_read_info(config_eneffco, eneffco_nodes):
    """Test the read_info() method"""
    server = EneffcoConnection(
        eneffco_nodes["node"].url,
        config_eneffco["user"],
        config_eneffco["pw"],
    )

    res = server.read_info([eneffco_nodes["node"], eneffco_nodes["node2"]])

    assert isinstance(res, pd.DataFrame)
    assert len(res) > 0


@pytest.mark.parametrize("values", [12.5, sample_series, sample_series.to_dict()], ids=["scalar", "series", "dict"])
def test_eneffco_write(config_eneffco, eneffco_nodes, monkeypatch, values):
    """Test writing a single node"""
    server = EneffcoConnection(
        eneffco_nodes["node_write"].url,
        config_eneffco["user"],
        config_eneffco["pw"],
    )

    server.id_from_code(eneffco_nodes["node"].eneffco_code, raw_datapoint=True)
    request = Mock()
    monkeypatch.setattr(server.session, "request", request)
    server.write({eneffco_nodes["node"]: values})

    assert request.call_args.args[0] == "POST"
    auth = request.call_args.kwargs["auth"]
    assert (auth.username, auth.password) == (config_eneffco["user"], config_eneffco["pw"])
    assert "Postman-Token" not in request.call_args.kwargs["headers"]
    assert request.call_args.kwargs["params"]["comment"]
    samples = literal_eval(request.call_args.kwargs["data"])["Values"]
    assert [sample["Value"] for sample in samples] == ([12.5] if isinstance(values, float) else [1, 2, 3])
    assert all("T" in sample["From"] and sample["From"].endswith("Z") for sample in samples)
    assert all(pd.Timestamp(sample["To"]) - pd.Timestamp(sample["From"]) == timedelta(seconds=1) for sample in samples)


def test_eneffco_naive_timezone(config_eneffco, eneffco_nodes):
    """Test reading a series with timezone naive timestamps"""
    server = EneffcoConnection(eneffco_nodes["node"].url, config_eneffco["user"], config_eneffco["pw"])

    res = server.read_series(
        START.astimezone(tz.tzlocal()).replace(tzinfo=None),
        END.astimezone(tz.tzlocal()).replace(tzinfo=None),
        [eneffco_nodes["node"], eneffco_nodes["node2"]],
        timedelta(seconds=60),
    )

    # Timezone-naive input retains local interpretation; returned indexes use UTC.
    assert str(res.index.tz) == "UTC"


def test_eneffco_subscribe_multi(config_eneffco, eneffco_nodes, fixed_time):
    """Test eneffco subscribe_series function"""

    # Test subscribing nodes with multiple time steps
    server = EneffcoConnection(
        eneffco_nodes["node"].url,
        config_eneffco["user"],
        config_eneffco["pw"],
    )
    # changed write_interval from 10 to 1
    handler = DFSubscriptionHandler(write_interval=1)
    loop = asyncio.get_event_loop()

    try:
        server.subscribe_series(
            handler, req_interval=3600, data_interval=60, nodes=[eneffco_nodes["node"], eneffco_nodes["node2"]]
        )
        loop.run_until_complete(stop_execution(2))
    except KeyboardInterrupt:
        pass
    finally:
        server.close_sub()
        handler.close()


def test_connection_from_node_ids(config_eneffco):
    server = EneffcoConnection.from_ids(
        ids=list(POINT_CODES),
        url=config_eneffco["url"],
        usr=config_eneffco["user"],
        pwd=config_eneffco["pw"],
    )
    res = server.read_series(
        from_time=START,
        to_time=END,
        interval=timedelta(seconds=60),
    )

    assert isinstance(res, pd.DataFrame)
    assert set(res.columns) == set(POINT_CODES)


def test_connection_from_node(config_eneffco, eneffco_nodes):
    server = EneffcoConnection.from_node(
        eneffco_nodes["node"], usr=config_eneffco["user"], pwd=config_eneffco["pw"], retry_total=1
    )
    assert server._retry_total == 1


def test_eneffco_validate_nodes_inheritance(config_eneffco, eneffco_nodes):
    server = EneffcoConnection(
        eneffco_nodes["node"].url,
        config_eneffco["user"],
        config_eneffco["pw"],
        nodes=[eneffco_nodes["node"], eneffco_nodes["node2"]],
    )

    result = server._validate_nodes(eneffco_nodes["node"])
    assert isinstance(result, set)
    assert len(result) == 1
    assert eneffco_nodes["node"] in result
    assert all(hasattr(node, "eneffco_code") for node in result)

    result = server._validate_nodes([eneffco_nodes["node"], eneffco_nodes["node2"]])
    assert isinstance(result, set)
    assert len(result) == 2
    assert all(node in result for node in [eneffco_nodes["node"], eneffco_nodes["node2"]])

    result = server._validate_nodes(None)
    assert isinstance(result, set)
    assert len(result) > 0
    assert all(hasattr(node, "eneffco_code") for node in result)


def test_parser_accepts_mixed_iso_precision_and_offsets(config_eneffco):
    server = EneffcoConnection(config_eneffco["url"], config_eneffco["user"], config_eneffco["pw"])
    samples = [
        "2024-08-09T22:00:00Z",
        "2024-08-09T22:00:00.1234567Z",
        "2024-08-10T00:00:00.1234567+02:00",
    ]
    timestamps, values = server._parse_response(
        [{"From": timestamp, "Value": i} for i, timestamp in enumerate(samples)]
    )
    assert str(timestamps.tz) == "UTC"
    assert timestamps[1] == timestamps[2]
    assert timestamps[1].nanosecond == 700
    assert list(values) == [0, 1, 2]


@pytest.mark.parametrize("payload", [[], [{"From": FROM_TIME, "Value": None}]])
def test_empty_series_has_utc_index(config_eneffco, eneffco_nodes, monkeypatch, payload):
    server = EneffcoConnection(config_eneffco["url"], config_eneffco["user"], config_eneffco["pw"])
    server.id_from_code(eneffco_nodes["node"].eneffco_code)
    monkeypatch.setattr(server, "_raw_request", Mock(return_value=Mock(json=Mock(return_value=payload))))
    data = server.read_series(START, END, nodes=[eneffco_nodes["node"]], interval=60)
    assert data.empty
    assert list(data.columns) == [eneffco_nodes["node"].name]
    assert isinstance(data.index, pd.DatetimeIndex)
    assert str(data.index.tz) == "UTC"
