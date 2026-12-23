from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from eta_nexus.util.auth_utils import (
        KeyCertPair as KeyCertPair,
        PEMKeyCertPair as PEMKeyCertPair,
        SelfsignedKeyCertPair as SelfsignedKeyCertPair,
    )
    from eta_nexus.util.io_utils import (
        Suppressor as Suppressor,
        autoload_env as autoload_env,
        json_import as json_import,
        load_config as load_config,
        toml_import as toml_import,
        yaml_import as yaml_import,
    )
    from eta_nexus.util.logging_utils import (
        LOG_DEBUG as LOG_DEBUG,
        LOG_ERROR as LOG_ERROR,
        LOG_FORMATS as LOG_FORMATS,
        LOG_INFO as LOG_INFO,
        LOG_WARNING as LOG_WARNING,
        get_logger as get_logger,
        log_add_filehandler as log_add_filehandler,
        log_add_streamhandler as log_add_streamhandler,
    )
    from eta_nexus.util.time_utils import (
        ensure_timezone as ensure_timezone,
        round_timestamp as round_timestamp,
    )
    from eta_nexus.util.type_utils import (
        DTYPE_TO_VARIANT_TYPE as DTYPE_TO_VARIANT_TYPE,
        check_type_mismatch as check_type_mismatch,
    )
    from eta_nexus.util.utils import (
        dict_get_any as dict_get_any,
        dict_pop_any as dict_pop_any,
        dict_search as dict_search,
        url_parse as url_parse,
    )


_EXPORTS_BY_MODULE = {
    "eta_nexus.util.auth_utils": [
        "KeyCertPair",
        "PEMKeyCertPair",
        "SelfsignedKeyCertPair",
    ],
    "eta_nexus.util.io_utils": [
        "Suppressor",
        "autoload_env",
        "json_import",
        "load_config",
        "toml_import",
        "yaml_import",
    ],
    "eta_nexus.util.logging_utils": [
        "LOG_DEBUG",
        "LOG_ERROR",
        "LOG_FORMATS",
        "LOG_INFO",
        "LOG_WARNING",
        "get_logger",
        "log_add_filehandler",
        "log_add_streamhandler",
    ],
    "eta_nexus.util.time_utils": [
        "ensure_timezone",
        "round_timestamp",
    ],
    "eta_nexus.util.type_utils": [
        "DTYPE_TO_VARIANT_TYPE",
        "check_type_mismatch",
    ],
    "eta_nexus.util.utils": [
        "dict_get_any",
        "dict_pop_any",
        "dict_search",
        "url_parse",
    ],
}

_EXPORTS = {
    attr_name: (module_name, attr_name)
    for module_name, attr_names in _EXPORTS_BY_MODULE.items()
    for attr_name in attr_names
}

__all__ = list(_EXPORTS)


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
