# ConnectionManager Performance Exploration

This example is a small tool for investigating where ETA-Nexus connection
time is spent. It is intentionally not a benchmark suite: it has no performance
thresholds, CI gate, automatic bottleneck claims, result database, or generic
experiment API.

The tool answers a limited set of questions:

- How much time belongs to artificial infrastructure, client construction,
  first use, repeated operations, and cleanup?
- Does a broad read spend its time in `ConnectionManager` or in a connector?
- How do OPC UA, Modbus, and replay-backed SMARD contribute separately?
- Does distributing the same nodes over more connections change the result?
- Does concurrently reading independent connections appear promising enough
  for a separate investigation?

## Run It

Run every measurement for the minimal profile:

```bash
poetry run python -m examples.performance.connection_manager \
  --tier minimal \
  --experiment all \
  --cycles 1 \
  --runs 1
```

Use multiple runs and cycles when checking whether a result repeats:

```bash
poetry run python -m examples.performance.connection_manager \
  --tier maximum \
  --topology distributed \
  --experiment all \
  --cycles 5 \
  --runs 3
```

`--runs` creates a new `ConnectionManager` for every run while retaining the
same ready local servers. `--cycles` repeats warm operations and read-path
comparisons within each run.

The available experiments are:

- `lifecycle`: client creation, cold reads, supported manager operations, and
  close;
- `read-path`: client creation, cold reads, manager reads, direct sequential
  connector reads, and direct concurrent connector reads;
- `all`: lifecycle and read-path measurements against the same ready servers;
- `topology`: the maximum read-path experiment once with packed and once with
  distributed connections.

The topology control can be run directly:

```bash
poetry run python -m examples.performance.connection_manager \
  --experiment topology \
  --cycles 3 \
  --runs 3
```

## Fixed Profiles

| Profile | OPC UA | Modbus | SMARD | Total connections |
| --- | ---: | ---: | ---: | ---: |
| minimal | 20 nodes / 1 connection | 10 nodes / 1 connection | 5 nodes / 1 connection | 3 |
| medium | 100 nodes / 3 connections | 50 nodes / 3 connections | 20 nodes / 1 connection | 7 |
| maximum distributed | 500 nodes / 10 connections | 250 nodes / 10 connections | 40 nodes / 1 connection | 21 |
| maximum packed | 500 nodes / 1 connection | 250 nodes / 1 connection | 40 nodes / 1 connection | 3 |

Distributed nodes are deliberately unevenly assigned. This avoids making every
server an identical artificial copy while keeping the total deterministic.

OPC UA nodes rotate through `float`, `int`, `bool`, and `str`. Modbus uses
contiguous 32-bit holding registers and coils. Every factory-protocol
connection has an operation-request node, a control value, a small observe set,
and two representative write values. SMARD nodes use distinct combinations of
recorded market-data requests.

These are representative technical sizes, not claims about a particular
factory. Change them only when better connection and node-count evidence is
available.

## Lifecycle Boundaries

The artificial servers execute in a separate process:

```text
start server process and local servers
create and seed nodes
report ready
run one or more ConnectionManager clients
stop local servers and process
```

The output reports:

- `infrastructure.start`: constructors and startup of OPC UA, Modbus, and the
  SMARD replay server;
- `infrastructure.nodes`: OPC UA node creation and Modbus value seeding;
- `infrastructure.ready_total`: complete parent-side wait, including process
  spawn, imports, server startup, and node creation;
- `client.manager_create`: config parsing and connection-object construction;
- `cold.read.<protocol>`: the first complete manager read for that protocol;
- `warm.*`: repeated manager operations after every protocol has been read;
- `client.manager_close`: configured close/reset writes;
- `infrastructure.stop` and `stop_total`: server shutdown inside the child and
  complete parent-side process cleanup.

`cold.read` must not be described as pure network connection time. Depending on
the connector, it can include connection establishment, metadata discovery,
cache initialization, HTTP transfer, parsing, conversion, and DataFrame
construction.

`ConnectionManager.step()` normally sleeps to retain its configured pacing.
The example temporarily skips only that sleep so the reported `warm.step`
value represents its communication path. It still performs activation checks,
writes, and observe reads.

## Read-Path Comparisons

The read-path experiment uses the same warmed nodes for each path:

- `read_path.manager.all`: one manager read across all protocols;
- `read_path.manager.<protocol>`: one manager read restricted to a protocol;
- `read_path.direct_sequential.<protocol>`: the corresponding connector
  objects called sequentially;
- `read_path.direct_parallel.<protocol>`: those independent connector objects
  called concurrently;
- the two `.all` direct variants: all configured connections called
  sequentially or concurrently.

Use the measurements as comparisons, not isolated scores:

| Question | Relevant comparison |
| --- | --- |
| Is manager bookkeeping material? | manager protocol read vs. direct sequential protocol read |
| Is sequential connector dispatch material? | direct sequential vs. direct parallel |
| Which protocol grows with the profile? | protocol measurements across minimal, medium, and maximum |
| Is first use expensive? | cold protocol read vs. later manager protocol read |
| Does REST dominate the mixed read? | SMARD protocol read vs. manager all |
| Does connection topology matter? | maximum packed vs. maximum distributed with identical nodes |
| Does local setup dominate the example? | infrastructure totals vs. client and warm measurements |

The concurrent path is a diagnostic control. It does not change
`ConnectionManager`, and a faster local result alone does not justify adding
concurrency to production code.

## SMARD Replay

SMARD uses a local HTTP server and two compact responses recorded from the
public response shape. No live request is made. Every client receives a new
in-memory request cache, so the first request and repeated cached requests can
be distinguished without contamination from a previous invocation.

This deliberately exercises `SmardConnection` parsing and caching rather than
a generic mock REST connector. It does not reproduce public internet latency or
remote server behavior.

## Interpretation Limits

- Loopback connections have negligible network latency and no production
  routing, packet loss, or bandwidth constraints.
- The OPC UA servers use no security policy. Authentication and secure-channel
  negotiation against a real server can change first-use costs.
- Local Modbus and OPC UA server startup is development infrastructure, not a
  normal ETA-Nexus client operation.
- Averages from one run are orientation only. Increase `--runs` before treating
  a difference as repeatable.
- The tool reports no percentiles, variance, confidence interval, threshold, or
  regression verdict.
- Direct connector diagnostics access manager internals only to ensure that the
  exact same connection and Node objects are compared.
- Subscriptions, `read_series`, `write_series`, Forecast Solar, Wetterdienst,
  and Influx are outside this initial ConnectionManager investigation.

The command exits with a non-zero status if a measured operation or
infrastructure cleanup reports an error.
