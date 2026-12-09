# Release 0.3.0 (2026-11-25)

This release updates Python support to **3.11–3.13** (dropping Python 3.10) alongside a refreshed
dependency stack, and brings major reliability fixes across the EnEffCo, Wetterdienst,
Forecast.Solar, SMARD, and Modbus server connectors.

## Breaking Changes

- Dropped support for Python 3.10 and updated the supported Python range to `>=3.11,<3.14.0`
  (with CI, Docker images, and docs targeting Python 3.11–3.13). ([!92](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/92)) @J.Stock
- `WetterdienstPredictionConnection.read_series` changed its default `interval` from `0` to
  `3600`, and `WetterdienstPredictionNode.issue` / `.station_group` are now actually applied to
  MOSMIX requests instead of being silently ignored. ([!110](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/110)) @H.Albert
- Forecast.Solar coordinate representation and generated request URLs now use rounded floats
  instead of truncated integers. ([!122](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/122)) @Hailu_M
- EnEffCo time-series indexes consistently use UTC, including empty results. ([!124](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/124)) @Hailu_M
- Updated `wetterdienst` connector usage for compatibility with the `wetterdienst` v0.98.0+
  data model. ([!78](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/78)) @H.Albert

## New Features

- Added support for Python 3.13. ([!92](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/92)) @J.Stock
- Allowed passing the ENTSO-E API token via keyword argument (e.g.
  `EntsoeConnection.from_node(node, api_token="TOKEN")`), matching `ForecastsolarConnection`.
  ([!109](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/109)) @N.Finger
- `ModbusServer` now exposes a `nodes` attribute, and `servers_loader.from_dict()` instantiates
  and attaches configured Modbus nodes with explicit per-protocol branching (symmetric with OPC UA).
  ([!98](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/98)) @H.Albert
- Improved duplicate-node error messages to include the names of conflicting nodes.
  ([!107](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/107)) @H.Albert
- Added missing "Example Usage" documentation for Modbus, OPC UA, and Forecast.Solar connections.
  ([!97](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/97)) @H.Albert

## Bug Fixes

- Restored EnEffCo reads and writes: removed redundant token/Postman requirements, accepted
  fractional ISO-8601 timestamps, and corrected scalar and historical write payloads.
  ([!124](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/124)) @Hailu_M
- Fixed `ZeroDivisionError` and `DwdMosmixRequest` API incompatibility in
  `WetterdienstPredictionConnection` and corrected `read_series` interval handling.
  ([!110](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/110)) @H.Albert,
  ([!112](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/112)) @Hailu_M
- Fixed `DwdMosmixParameter` import error after `wetterdienst` updates.
  ([!78](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/78)) @H.Albert
- Preserved Forecast.Solar latitude/longitude decimal precision and timezone information during
  boundary insertion.
  ([!122](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/122)) @Hailu_M,
  ([!112](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/112)) @Hailu_M
- Unified environment-variable API token handling in `RESTConnection` subclasses
  (`ForecastsolarConnection`, `EntsoeConnection`), moving token checking from `ForecastsolarNode`
  into the connection layer.
  ([!95](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/95)) @N.Finger
- Fixed SMARD multi-chunk queries for long timespans and `SmardConnection.read()` returning future
  `NaN` values when the latest chunk contains unavailable data.
  ([!84](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/84)) @N.Finger,
  ([!93](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/93)) @J.Stock
- Stopped `servers_loader.from_dict()` from silently discarding Modbus node configurations.
  ([!98](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/98)) @H.Albert

## Internal Changes

- Updated Poetry to 2.4.1, refreshed `poetry.lock` and dev tooling (`mypy`, `ruff`, `pytest`,
  `codespell`, pre-commit), switched TOML reading to stdlib `tomllib`, and replaced `toml` with
  `tomli-w`.
  ([!92](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/92)) @J.Stock,
  ([!94](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/94)) @Balzer_J
- Reworked CI pipelines: added a dedicated `image-build` stage with a Python 3.11–3.13 Kaniko
  matrix, added uncached `*_updated_deps` test jobs, refined `linkcheck-docs` rules, and removed
  obsolete docs deploy jobs.
  ([!100](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/100)) @Hailu_M,
  ([!86](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/86)) @H.Albert,
  ([!125](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/125)) @Hailu_M,
  ([!90](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/90)) @Balzer_J
- Migrated EnEffCo and Forecast.Solar tests to sanitized VCR recordings, added SMARD multi-chunk
  test coverage, and documented `pytest-recording` in the development guide.
  ([!124](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/124)) @Hailu_M,
  ([!122](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/122)) @Hailu_M,
  ([!84](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/84)) @N.Finger,
  ([!99](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/99)) @N.Finger
- Updated `AUTHORS.rst` with missing contributors.
  ([!102](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/102)) @J.Stock

---

# Release 0.2.1 (2026-05-08)

Small patch for ETA Nexus to include citation metadata in a release.

### New Features
* Added citation metadata via `CITATION.cff`. (MR !87 by @J.Stock)
* Added repository agent guidance via `AGENTS.md`. (MR !87 by @J.Stock)

### Bug Fixes
- Patched OPC-UA tests to prevent error messages (MR !75 by @N.Finger)

# Release 0.2.0 (2026-04-14)

This release brings REST API connections to eta-nexus! The first implemented REST API connection class is to
the [SMARD API](https://smard.api.bund.dev/). Additionally, connections to [InfluxDB](https://www.influxdata.com/)
are now possible. Of course this releases also brings bug-fixes, test-optimizations and pipeline-fixes and -updates.

## New Features

- Added a generic REST API connection class with request retrying
  mechanism. ([!50](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/50), [!
  72](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/72))
  @Hailu_M
    - Added [SMARD API](https://smard.api.bund.dev/) Connector with
      documentation. ([!63](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/63))
      @Hailu_M
    - Added generic `read_node` to unify common functionality observed through existing REST
      connectors. ([!59](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/59))
      @Hailu_M
- Added [InfluxDB](https://www.influxdata.com/) Connector with
  documentation. ([!37](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/37))
  @A.Clement, ([!57](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/57), [!
  58](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/58))
  @Hasan_S
- Added a guide for implementing new connector
  classes. ([!64](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/64))
  @Hailu_M
- Added support and tests for creating both Opcua and Modbus servers from the same configuration
  file. ([!51](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/51), [!56]
  (https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/56))
  @J.Chen

## Bug Fixes

- Enhanced error handling and messages across all file I/O
  operations. ([!69](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/69))
  @Hailu_M
- Added type mismatch detection for Opcua
  connections. ([!68](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/68))
  @Hailu_M
- Connection Manager now pulls input nodes from observe_value-section of the config
  file. ([!53](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/53)) @J.Stock

## Breaking Changes

- Renamed status protocols and subscription handlers for clearer semantic
  differentiation ([!65](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/65))
  @J.Stock
    - Protocols: `Readable/Writable/Subscribable` → `StatusReadable/StatusWritable/StatusSubscribable`.
    - Subscription handler module/class:
        - `eta_nexus.subhandlers.*` → `eta_nexus.subscription_handlers.*`
        - `CsvSubHandler/DFSubHandler/MultiSubHandler` →
          `CsvSubscriptionHandler/DFSubscriptionHandler/MultiSubscriptionHandler`.

## Internal Changes

- Added parallel test execution and optimized test
  performance/duration. ([!70](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/70), [!71](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/71))
  @Hailu_M
- Pipeline Fixes and
  Optimizations ([!67](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/67), [!74](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/74), [!77](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/77))
  @Hailu_M
- Moved from custom-built REST-mocking to
  pytest-recording/VCR ([!76](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/76))
  @Hailu_M
- Removed examples from wheel
  distribution ([!52](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/52))
  @Balzer_J

## Other

- Bump
  dependencies ([!54](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/54))
  @Balzer_J

---

# Release 0.1.1 (2025-08-21)

This is minor hotfix-release to make ETA Nexus compatible
with [ETA Utility](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-utility).

## Bug Fixes

- Added dependency compatibility with
  eta-utility ([!48](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/48))
  @Balzer_J

---

# Release 0.1.0 (2025-08-21)

Besides bug-fixes and changes under the hood, this release brings three major changes to the package:

- Project rename – the library is now officially called **ETA Nexus** throughout the code and documentation.
- **Migration from eta_utility** – the project now uses its own internal implementation, removing the legacy dependency
  and simplifying the code base.
- **Redesign of the `Connection` class hierarchy** – a new, clearer class structure for all connection types, with
  deprecated code removed.

Furthermore, new notable features are **OPC UA server** creation through the connection-manager, **secret-management**
and
big **documentation** updates.

## New Features

- Added the ability to create an OPC UA server directly from a connection‑manager
  file. ([!39](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/39)) – @J.Chen
- Implemented secret‑management
  support. ([!24](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/24)) –
  @Balzer_J
- Added a **Pyenv + Poetry** guide to the documentation to help set up a reproducible Python
  environment. ([!19](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/19)) –
  @Balzer_J

## Bug Fixes

- Fixed an extra, unintended specification in `pyproject.toml` that caused packaging
  issues. ([!46](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/46)) –
  @Balzer_J
- Corrected `load_config` so that it respects the explicitly provided file extension instead of preferring `.json`/
  `.toml`. ([!40](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/40)) –
  @J.Chen
- Fixed inconsistent timezone handling in `read_series`, ensuring timestamps are interpreted
  correctly. ([!35](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/35)) –
  @Hailu_M
- Added missing 15‑minute price data for the DEU‑LUX day‑ahead market
  query. ([!38](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/38)) –
  @Hailu_M
- Removed redundant HTTP‑error and URL logging in
  `_raw_request`. ([!30](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/30)) –
  @Hailu_M
- Cleaned up connection subclasses by deleting unnecessary `_validate_nodes`
  overrides. ([!26](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/26)) –
  @J.Chen
- Added handling for `HTTPError` in `_raw_request` and related methods to prevent uncaught
  exceptions. ([!25](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/25)) –
  @J.Chen
- Fixed `ConnectionManager.from_config` so it can be called with a string path to a configuration
  file. ([!21](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/21)) –
  @Balzer_J

## Breaking Changes

- Redesigned the **Connection** class hierarchy, introducing a new structure for connection
  handling. ([!10](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/10)) –
  @A.Clement
- Removed the outdated "Python and git installation" documentation
  pages. ([!22](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/22)) –
  @Balzer_J
- Re‑structured the **LiveConnect** component, changing its public
  API. ([!6](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/6)) – @Balzer_J
- Renamed the project from *ETA* to **ETA Nexus** throughout the codebase and
  documentation. ([!17](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/17)) –
  @Balzer_J
- Deleted all code marked as `@deprecated` in the various classes, cleaning up the public
  interface. ([!13](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/13)) –
  @J.Stock
- Re‑organized the **Connection** and **Node** files, moving them into a new package
  layout. ([!9](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/9)) –
  @Balzer_J
- Migrated the project away from the legacy `eta_utility` package to the new internal
  implementation. ([!1](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/1)) –
  @Balzer_J

## Internal Changes

- Removed an obsolete Sphinx link from the
  documentation. ([!43](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/43)) –
  @J.Stock
- Follow‑up work on specifying the available data types for nodes, improving type
  safety. ([!36](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/36)) –
  @Hailu_M
- Defined the set of data types that each node can provide, clarifying the API
  contract. ([!14](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/14)) –
  @Balzer_J
- Updated the test suite to reflect the new package
  structure. ([!18](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/18)) –
  @Balzer_J
- Added a user‑story template for issue tracking and enhanced existing issue
  templates. ([!32](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/32)) –
  @Hailu_M
- Replaced direct usage of the `requests` library with `requests_cache` to enable transparent HTTP
  caching. ([!29](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/29)) –
  @Hailu_M
- Streamlined imports from the `wetterdienst` package to reduce import
  overhead. ([!27](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/27)) –
  @Balzer_J
- Copied and refactored ENTSO‑E related changes from the former `eta_utility`
  repository. ([!16](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/16)) –
  @Balzer_J
- Integrated the `DFSubhandler` updates from the `eta‑utility`
  release. ([!20](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/20)) –
  @Balzer_J
- Moved Modbus utility functions into the dedicated Modbus node
  module. ([!12](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/12)) –
  @Balzer_J
- Updated the project's **ruff** linting rules to the latest
  standards. ([!15](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/15)) –
  @Balzer_J
- Switched the dependency specification in `pyproject.toml` to Poetry’s default markup
  format. ([!8](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/8)) –
  @A.Clement
- Refreshed the `README` and `AUTHORS` files with up‑to‑date project
  information. ([!5](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/5)) –
  @Balzer_J
- Drafted an initial version of the “Adjust documentation” merge request, laying groundwork for future doc
  improvements. ([!3](https://git.ptw.maschinenbau.tu-darmstadt.de/eta-fabrik/public/eta-nexus/-/merge_requests/3)) –
  @Balzer_J
