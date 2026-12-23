"""Explore ConnectionManager costs with small, mixed local profiles."""

from __future__ import annotations

import argparse
import concurrent.futures
import contextlib
import logging
import multiprocessing
import socket
import sys
import threading
import time
from collections import defaultdict
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

from requests_cache import CachedSession

from eta_nexus import ConnectionManager
from eta_nexus.connection_manager import time as connection_manager_time
from eta_nexus.connections import SmardConnection
from eta_nexus.connections.connection import StatusReadable
from eta_nexus.nodes import ModbusNode, Node, OpcuaNode
from eta_nexus.nodes.smard_node import ALL_FILTERS
from eta_nexus.servers import ModbusServer, OpcuaServer
from examples.performance.profiles import PROFILES

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping, Sequence


HOST = "127.0.0.1"
REPLAY_DIR = Path(__file__).parent / "replays" / "smard"
SMARD_INDEX_BODY = (REPLAY_DIR / "index_hour.json").read_bytes()
SMARD_CHART_BODY = (REPLAY_DIR / "chart_data_hour.json").read_bytes()

Timings = dict[str, list[float]]
Errors = dict[str, int]
Model = dict[str, Any]


class _SmardReplayHandler(BaseHTTPRequestHandler):
    """Serve the two recorded response shapes used by SmardConnection.read()."""

    def do_GET(self) -> None:
        body = SMARD_INDEX_BODY if "/index_" in self.path else SMARD_CHART_BODY
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, _format: str, *args: Any) -> None:
        """Keep the terminal output limited to measurements."""


def run_exploration(
    tier: str,
    *,
    topology: str = "distributed",
    experiment: str = "all",
    cycles: int = 1,
    runs: int = 1,
) -> dict[str, Any]:
    """Run one profile against infrastructure shared by all client runs."""
    logging.getLogger("asyncua").setLevel(logging.ERROR)
    if tier not in PROFILES:
        raise ValueError(f"Unknown tier {tier!r}; expected one of {sorted(PROFILES)}.")
    if topology not in {"packed", "distributed"}:
        raise ValueError("Topology must be 'packed' or 'distributed'.")
    if tier != "maximum" and topology != "distributed":
        raise ValueError("The packed control topology is only defined for the maximum tier.")
    if experiment not in {"all", "lifecycle", "read-path"}:
        raise ValueError("Experiment must be 'all', 'lifecycle', or 'read-path'.")
    if cycles < 1 or runs < 1:
        raise ValueError("Cycles and runs must be positive integers.")

    connection_counts = dict(PROFILES[tier]["connections"])
    if tier == "maximum" and topology == "packed":
        connection_counts.update({"opcua": 1, "modbus": 1})

    port_count = connection_counts["opcua"] + connection_counts["modbus"] + 1
    free_ports = _free_ports(port_count)
    opcua_end = connection_counts["opcua"]
    modbus_end = opcua_end + connection_counts["modbus"]
    ports = {
        "opcua": free_ports[:opcua_end],
        "modbus": free_ports[opcua_end:modbus_end],
        "smard": [free_ports[-1]],
    }
    model = build_model(tier, topology=topology, ports=ports)
    timings: Timings = defaultdict(list)
    errors: Errors = defaultdict(int)

    context = multiprocessing.get_context("spawn")
    receive, send = context.Pipe(duplex=False)
    stop_event = context.Event()
    process = context.Process(
        target=_serve_infrastructure,
        args=(model["config"], ports["smard"][0], send, stop_event),
        name="eta-nexus-performance-infrastructure",
    )

    ready_started = time.perf_counter()
    process.start()
    send.close()
    if not receive.poll(120):
        process.terminate()
        process.join(timeout=5)
        raise RuntimeError("Local performance infrastructure did not become ready within 120 seconds.")
    ready_message = cast("dict[str, Any]", receive.recv())
    timings["infrastructure.ready_total"].append(time.perf_counter() - ready_started)
    if not ready_message["ok"]:
        process.join(timeout=5)
        raise RuntimeError(f"Could not start local performance infrastructure: {ready_message['error']}")
    for name, elapsed in ready_message["timings"].items():
        timings[name].append(float(elapsed))

    try:
        for _run in range(runs):
            _run_client(model, experiment=experiment, cycles=cycles, timings=timings, errors=errors)
    finally:
        stop_started = time.perf_counter()
        stop_event.set()
        if receive.poll(30):
            stop_message = cast("dict[str, Any]", receive.recv())
            if stop_message["ok"]:
                for name, elapsed in stop_message["timings"].items():
                    timings[name].append(float(elapsed))
            else:
                errors["infrastructure.stop"] += 1
                sys.stderr.write(f"infrastructure.stop: {stop_message['error']}\n")
        process.join(timeout=30)
        if process.is_alive():
            process.terminate()
            process.join(timeout=5)
            errors["infrastructure.stop"] += 1
        timings["infrastructure.stop_total"].append(time.perf_counter() - stop_started)
        receive.close()

    return {
        "tier": tier,
        "topology": topology,
        "experiment": experiment,
        "cycles": cycles,
        "runs": runs,
        "node_counts": model["node_counts"],
        "connection_counts": model["connection_counts"],
        "timings": dict(timings),
        "errors": dict(errors),
    }


def build_model(tier: str, *, topology: str, ports: Mapping[str, Sequence[int]]) -> Model:
    """Build deterministic ConnectionManager input and operation node sets."""
    profile = PROFILES[tier]
    connection_counts = dict(profile["connections"])
    if tier == "maximum" and topology == "packed":
        connection_counts.update({"opcua": 1, "modbus": 1})

    systems: list[dict[str, Any]] = []
    protocol_nodes: dict[str, list[str]] = defaultdict(list)
    write_values: dict[str, Any] = {}
    step_values: dict[str, float] = {}
    controlled_systems: list[str] = []

    for protocol in ("opcua", "modbus"):
        counts = _split_count(profile["nodes"][protocol], connection_counts[protocol])
        for index, count in enumerate(counts):
            system_name = f"{protocol}_{index:02d}"
            nodes = _opcua_nodes(count, index) if protocol == "opcua" else _modbus_nodes(count)
            systems.append(
                _controlled_system(
                    name=system_name,
                    protocol=protocol,
                    url=f"{HOST}:{ports[protocol][index]}",
                    nodes=nodes,
                    observe_count=int(profile["observe_nodes_per_connection"]),
                )
            )
            names = [f"{system_name}.{node['name']}" for node in nodes]
            protocol_nodes[protocol].extend(names)
            write_values[f"{system_name}.control_value"] = 10.0 + index
            if len(nodes) > 2 and int(profile["writable_nodes_per_connection"]) > 1:
                write_values[f"{system_name}.{nodes[2]['name']}"] = _sample_value(nodes[2]["dtype"], index)
            step_values[f"{system_name}.u"] = 0.7
            controlled_systems.append(system_name)

    smard_nodes = _smard_nodes(profile["nodes"]["smard"])
    systems.append(
        {
            "name": "smard",
            "servers": {"server": {"url": f"http://{HOST}:{ports['smard'][0]}/app", "protocol": "smard"}},
            "nodes": [{"server": "server", **node} for node in smard_nodes],
            "observe": [node["name"] for node in smard_nodes[:5]],
        }
    )
    protocol_nodes["smard"].extend(f"smard.{node['name']}" for node in smard_nodes)

    all_nodes = tuple(name for protocol in ("opcua", "modbus", "smard") for name in protocol_nodes[protocol])
    return {
        "config": {"system": systems},
        "all_nodes": all_nodes,
        "protocol_nodes": {name: tuple(nodes) for name, nodes in protocol_nodes.items()},
        "write_values": write_values,
        "step_values": step_values,
        "controlled_systems": tuple(controlled_systems),
        "node_counts": dict(profile["nodes"]),
        "connection_counts": connection_counts,
    }


def _run_client(
    model: Model,
    *,
    experiment: str,
    cycles: int,
    timings: Timings,
    errors: Errors,
) -> None:
    manager: ConnectionManager | None = None
    with _local_smard_memory_cache():
        manager = cast(
            "ConnectionManager | None",
            _measure(
                timings,
                errors,
                "client.manager_create",
                lambda: ConnectionManager.from_dict(step_size=1, **model["config"]),
            ),
        )
        if manager is None:
            return

        closed = False
        try:
            protocol_nodes = cast("Mapping[str, tuple[str, ...]]", model["protocol_nodes"])
            for protocol, nodes in protocol_nodes.items():
                _measure(
                    timings,
                    errors,
                    f"cold.read.{protocol}",
                    partial(manager.read, *nodes),
                )

            if experiment in {"all", "read-path"}:
                _measure_read_path(manager, model, cycles=cycles, timings=timings, errors=errors)

            if experiment in {"all", "lifecycle"}:
                _measure_lifecycle_operations(manager, model, cycles=cycles, timings=timings, errors=errors)

            _measure(timings, errors, "client.manager_close", manager.close)
            closed = True
        finally:
            if not closed:
                with contextlib.suppress(Exception):
                    manager.close()


def _measure_lifecycle_operations(
    manager: ConnectionManager,
    model: Model,
    *,
    cycles: int,
    timings: Timings,
    errors: Errors,
) -> None:
    systems = cast("tuple[str, ...]", model["controlled_systems"])
    _measure(timings, errors, "warm.activate", partial(_apply_system_action, manager, systems, "activate"))
    _measure(timings, errors, "warm.deactivate", partial(_apply_system_action, manager, systems, "deactivate"))

    for cycle in range(cycles):
        _measure(timings, errors, "warm.read_observe", manager.read)
        _measure(
            timings,
            errors,
            "warm.read_explicit",
            partial(manager.read, *cast("tuple[str, ...]", model["all_nodes"])),
        )
        values = _cycle_write_values(model["write_values"], cycle)
        _measure(timings, errors, "warm.write", partial(manager.write, values))
        _measure(
            timings,
            errors,
            "warm.step",
            partial(_step_without_wait, manager, model["step_values"]),
        )


def _measure_read_path(
    manager: ConnectionManager,
    model: Model,
    *,
    cycles: int,
    timings: Timings,
    errors: Errors,
) -> None:
    connections = cast("dict[str, Any]", cast("Any", manager)._connections)
    nodes_by_connection = _nodes_by_connection(manager, model["all_nodes"])
    connections_by_protocol: dict[str, tuple[str, ...]] = defaultdict(tuple)
    for connection_name, nodes in nodes_by_connection.items():
        protocol = nodes[0].protocol
        connections_by_protocol[protocol] += (connection_name,)

    for _cycle in range(cycles):
        _measure(
            timings,
            errors,
            "read_path.manager.all",
            partial(manager.read, *cast("tuple[str, ...]", model["all_nodes"])),
        )
        _measure(
            timings,
            errors,
            "read_path.direct_sequential.all",
            partial(_read_connections_sequential, connections, nodes_by_connection, tuple(nodes_by_connection)),
        )
        _measure(
            timings,
            errors,
            "read_path.direct_parallel.all",
            partial(_read_connections_parallel, connections, nodes_by_connection, tuple(nodes_by_connection)),
        )

        for protocol, node_names in model["protocol_nodes"].items():
            connection_names = connections_by_protocol[protocol]
            _measure(
                timings,
                errors,
                f"read_path.manager.{protocol}",
                partial(manager.read, *node_names),
            )
            _measure(
                timings,
                errors,
                f"read_path.direct_sequential.{protocol}",
                partial(_read_connections_sequential, connections, nodes_by_connection, connection_names),
            )
            _measure(
                timings,
                errors,
                f"read_path.direct_parallel.{protocol}",
                partial(_read_connections_parallel, connections, nodes_by_connection, connection_names),
            )


def _serve_infrastructure(config: dict[str, Any], smard_port: int, pipe: Any, stop_event: Any) -> None:
    logging.getLogger("asyncua").setLevel(logging.ERROR)
    opcua_servers: list[OpcuaServer] = []
    modbus_servers: list[ModbusServer] = []
    smard_server: ThreadingHTTPServer | None = None
    smard_thread: threading.Thread | None = None
    setup_timings: dict[str, float] = defaultdict(float)

    try:
        for system in config["system"]:
            server_config = next(iter(system["servers"].values()))
            protocol = server_config["protocol"]
            if protocol == "smard":
                continue
            nodes = _system_nodes(system)
            port = int(cast("int", next(iter(nodes)).url_parsed.port))

            started = time.perf_counter()
            if protocol == "opcua":
                local_server: Any = OpcuaServer(6, ip=HOST, port=port)
                opcua_servers.append(local_server)
            else:
                local_server = ModbusServer(ip=HOST, port=port)
                modbus_servers.append(local_server)
            setup_timings["infrastructure.start"] += time.perf_counter() - started

            started = time.perf_counter()
            if isinstance(local_server, OpcuaServer):
                local_server.create_nodes(cast("set[OpcuaNode]", nodes))
                local_server.allow_remote_admin(allow=True)
            else:
                modbus_nodes = cast("set[ModbusNode]", nodes)
                local_server.write(
                    {node: [0] if node.mb_register == "coils" else _initial_value(node.dtype) for node in modbus_nodes}
                )
            setup_timings["infrastructure.nodes"] += time.perf_counter() - started

        started = time.perf_counter()
        smard_server = ThreadingHTTPServer((HOST, smard_port), _SmardReplayHandler)
        smard_thread = threading.Thread(
            target=smard_server.serve_forever,
            kwargs={"poll_interval": 0.01},
            name="smard-replay",
            daemon=True,
        )
        smard_thread.start()
        setup_timings["infrastructure.start"] += time.perf_counter() - started
        pipe.send({"ok": True, "timings": dict(setup_timings)})
    except Exception as error:
        pipe.send({"ok": False, "error": repr(error)})
        _stop_servers(opcua_servers, modbus_servers, smard_server, smard_thread)
        pipe.close()
        return

    stop_event.wait()
    try:
        started = time.perf_counter()
        _stop_servers(opcua_servers, modbus_servers, smard_server, smard_thread)
        pipe.send({"ok": True, "timings": {"infrastructure.stop": time.perf_counter() - started}})
    except Exception as error:
        pipe.send({"ok": False, "error": repr(error)})
    finally:
        pipe.close()


def _stop_servers(
    opcua_servers: Sequence[OpcuaServer],
    modbus_servers: Sequence[ModbusServer],
    smard_server: ThreadingHTTPServer | None,
    smard_thread: threading.Thread | None,
) -> None:
    if smard_server is not None:
        smard_server.shutdown()
        smard_server.server_close()
    if smard_thread is not None:
        smard_thread.join(timeout=2)
    for modbus_server in reversed(modbus_servers):
        modbus_server.stop()
    for opcua_server in reversed(opcua_servers):
        opcua_server.stop()


def _controlled_system(
    *,
    name: str,
    protocol: str,
    url: str,
    nodes: list[dict[str, Any]],
    observe_count: int,
) -> dict[str, Any]:
    server: dict[str, Any] = {"url": url, "protocol": protocol}
    if protocol == "opcua":
        server.update({"usr": "admin", "pwd": "0"})
    return {
        "name": name,
        "servers": {"server": server},
        "nodes": [{"server": "server", **node} for node in nodes],
        "observe": [node["name"] for node in nodes[:observe_count]],
        "activation_indicators": {"op_request": {"compare": "==", "value": True}},
        "set_value": {
            "name": "u",
            "node": "control_value",
            "min": 0,
            "max": 1,
            "threshold": 0.5,
            "mult": 100,
        },
        "actions": {
            "activate": {"op_request": True},
            "deactivate": {"op_request": False},
            "close": {"op_request": False, "control_value": 0.0},
        },
    }


def _opcua_nodes(count: int, connection_index: int) -> list[dict[str, Any]]:
    nodes = [
        {
            "name": "op_request",
            "opc_id": f"ns=6;s=.Performance.Opcua{connection_index:02d}.op_request",
            "dtype": "bool",
        },
        {
            "name": "control_value",
            "opc_id": f"ns=6;s=.Performance.Opcua{connection_index:02d}.control_value",
            "dtype": "float",
        },
    ]
    dtypes = ("float", "int", "bool", "str")
    for index in range(count - 2):
        dtype = dtypes[index % len(dtypes)]
        nodes.append(
            {
                "name": f"sample_{index:03d}",
                "opc_id": f"ns=6;s=.Performance.Opcua{connection_index:02d}.sample_{index:03d}",
                "dtype": dtype,
            }
        )
    return nodes


def _modbus_nodes(count: int) -> list[dict[str, Any]]:
    nodes = [
        {
            "name": "op_request",
            "mb_channel": 0,
            "mb_register": "holding",
            "mb_bit_length": 16,
            "mb_byteorder": "big",
            "dtype": "int",
        },
        {
            "name": "control_value",
            "mb_channel": 1,
            "mb_register": "holding",
            "mb_bit_length": 32,
            "mb_byteorder": "big",
            "dtype": "float",
        },
    ]
    coil_channel = 0
    holding_channel = 3
    for index in range(count - 2):
        if index % 4 == 3:
            nodes.append(
                {
                    "name": f"sample_{index:03d}",
                    "mb_channel": coil_channel,
                    "mb_register": "coils",
                    "mb_bit_length": 1,
                    "mb_byteorder": "big",
                    "dtype": "bool",
                }
            )
            coil_channel += 1
        else:
            nodes.append(
                {
                    "name": f"sample_{index:03d}",
                    "mb_channel": holding_channel,
                    "mb_register": "holding",
                    "mb_bit_length": 32,
                    "mb_byteorder": "big",
                    "dtype": "float" if index % 2 == 0 else "int",
                }
            )
            holding_channel += 2
    return nodes


def _smard_nodes(count: int) -> list[dict[str, Any]]:
    filters = tuple(ALL_FILTERS)
    regions = ("DE", "DE-LU", "50Hertz", "Amprion", "TenneT")
    return [
        {
            "name": f"market_{index:03d}",
            "filter": filters[index % len(filters)],
            "region": regions[(index // len(filters)) % len(regions)],
            "resolution": "hour",
        }
        for index in range(count)
    ]


def _system_nodes(system: Mapping[str, Any]) -> set[Node]:
    nodes: set[Node] = set()
    for raw_node in system["nodes"]:
        node_config = dict(raw_node)
        server = system["servers"][node_config.pop("server")]
        nodes.update(
            Node.from_dict(
                {
                    "name": f"{system['name']}.{node_config.pop('name')}",
                    "url": server["url"],
                    "protocol": server["protocol"],
                    **node_config,
                }
            )
        )
    return nodes


def _nodes_by_connection(manager: ConnectionManager, node_names: Sequence[str]) -> dict[str, tuple[Node, ...]]:
    internal_manager = cast("Any", manager)
    grouped: dict[str, list[Node]] = defaultdict(list)
    for name in node_names:
        grouped[internal_manager._connection_map[name]].append(internal_manager._nodes[name])
    return {connection: tuple(nodes) for connection, nodes in grouped.items()}


def _read_connections_sequential(
    connections: Mapping[str, Any],
    nodes_by_connection: Mapping[str, tuple[Node, ...]],
    connection_names: Sequence[str],
) -> None:
    for name in connection_names:
        _read_connection(connections[name], nodes_by_connection[name])


def _read_connections_parallel(
    connections: Mapping[str, Any],
    nodes_by_connection: Mapping[str, tuple[Node, ...]],
    connection_names: Sequence[str],
) -> None:
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(connection_names)) as executor:
        futures = [
            executor.submit(_read_connection, connections[name], nodes_by_connection[name]) for name in connection_names
        ]
        for future in futures:
            future.result()


def _read_connection(connection: Any, nodes: tuple[Node, ...]) -> None:
    if not isinstance(connection, StatusReadable):
        raise TypeError(f"Connection {connection!r} is not readable.")
    connection.read(nodes)


def _apply_system_action(manager: ConnectionManager, systems: Sequence[str], action: str) -> None:
    callback = manager.activate if action == "activate" else manager.deactivate
    for system in systems:
        callback(system)


def _measure(
    timings: Timings,
    errors: Errors,
    name: str,
    callback: Callable[[], Any],
) -> Any | None:
    started = time.perf_counter()
    try:
        return callback()
    except Exception as error:
        errors[name] += 1
        sys.stderr.write(f"{name}: {error!r}\n")
        return None
    finally:
        timings[name].append(time.perf_counter() - started)


def _step_without_wait(manager: ConnectionManager, values: Mapping[str, float]) -> None:
    original_sleep = connection_manager_time.sleep
    connection_manager_time.sleep = lambda _seconds: None
    try:
        manager.step(values)
    finally:
        connection_manager_time.sleep = original_sleep


@contextlib.contextmanager
def _local_smard_memory_cache() -> Iterator[None]:
    original_initialize_session = SmardConnection._initialize_session

    def initialize_session(_connection: SmardConnection) -> CachedSession:
        session = CachedSession(backend="memory", expire_after=-1, allowable_codes=(200, 400, 404))
        session.headers.update({"accept": "application/json"})
        return session

    type.__setattr__(SmardConnection, "_initialize_session", initialize_session)
    try:
        yield
    finally:
        type.__setattr__(SmardConnection, "_initialize_session", original_initialize_session)


def _cycle_write_values(values: Mapping[str, Any], cycle: int) -> dict[str, Any]:
    return {
        name: value + cycle if isinstance(value, int | float) and not isinstance(value, bool) else value
        for name, value in values.items()
    }


def _initial_value(dtype: Callable[..., Any] | None) -> Any:
    if dtype is bool:
        return False
    if dtype is str:
        return ""
    if dtype is int:
        return 0
    return 0.0


def _sample_value(dtype: str, index: int) -> Any:
    if dtype == "bool":
        return bool(index % 2)
    if dtype == "str":
        return f"run-{index}"
    if dtype == "int":
        return index
    return float(index) + 0.5


def _split_count(total: int, connections: int) -> list[int]:
    weights = list(range(connections, 0, -1))
    weight_total = sum(weights)
    counts = [total * weight // weight_total for weight in weights]
    for index in range(total - sum(counts)):
        counts[index % connections] += 1
    return counts


def _free_ports(count: int) -> list[int]:
    ports: set[int] = set()
    while len(ports) < count:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind((HOST, 0))
            ports.add(int(sock.getsockname()[1]))
    return sorted(ports)


def format_summary(result: Mapping[str, Any]) -> str:
    """Format measurements by question rather than by implementation order."""
    lines = [
        "ETA-Nexus ConnectionManager performance exploration",
        f"profile: {result['tier']}",
        f"topology: {result['topology']}",
        f"experiment: {result['experiment']}",
        f"runs: {result['runs']}, cycles per run: {result['cycles']}",
        "nodes: " + ", ".join(f"{name}={count}" for name, count in result["node_counts"].items()),
        "connections: " + ", ".join(f"{name}={count}" for name, count in result["connection_counts"].items()),
    ]
    groups = (
        ("Infrastructure", ("infrastructure.",)),
        ("Client lifecycle", ("client.",)),
        ("Cold reads", ("cold.",)),
        ("Warm operations", ("warm.",)),
        ("Read-path comparison", ("read_path.",)),
    )
    timings = cast("Mapping[str, list[float]]", result["timings"])
    errors = cast("Mapping[str, int]", result["errors"])
    for title, prefixes in groups:
        names = sorted(name for name in timings if name.startswith(prefixes))
        if not names:
            continue
        lines.extend(("", title))
        for name in names:
            values = timings[name]
            total = sum(values)
            average_ms = total / len(values) * 1000
            lines.append(
                f"  {name}: calls={len(values)}, errors={errors.get(name, 0)}, "
                f"total={total:.3f}s, avg={average_ms:.2f}ms"
            )
    lines.extend(("", f"errors: {sum(errors.values())}"))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Run one experiment or the packed/distributed maximum control."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tier", choices=sorted(PROFILES), default="minimal")
    parser.add_argument("--topology", choices=("distributed", "packed"), default="distributed")
    parser.add_argument("--experiment", choices=("all", "lifecycle", "read-path", "topology"), default="all")
    parser.add_argument("--cycles", type=int, default=1)
    parser.add_argument("--runs", type=int, default=1)
    args = parser.parse_args(argv)

    if args.cycles < 1 or args.runs < 1:
        parser.error("--cycles and --runs must be positive integers")
    if args.experiment != "topology" and args.tier != "maximum" and args.topology == "packed":
        parser.error("--topology packed is only available with --tier maximum")

    if args.experiment == "topology":
        results = [
            run_exploration(
                "maximum",
                topology=topology,
                experiment="read-path",
                cycles=args.cycles,
                runs=args.runs,
            )
            for topology in ("packed", "distributed")
        ]
    else:
        results = [
            run_exploration(
                args.tier,
                topology=args.topology,
                experiment=args.experiment,
                cycles=args.cycles,
                runs=args.runs,
            )
        ]

    sys.stdout.write("\n\n".join(format_summary(result) for result in results) + "\n")
    return 1 if any(sum(result["errors"].values()) for result in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
