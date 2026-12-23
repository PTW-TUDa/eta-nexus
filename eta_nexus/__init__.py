from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from eta_nexus.connection_manager import ConnectionManager as ConnectionManager
    from eta_nexus.util.auth_utils import (
        KeyCertPair as KeyCertPair,
        PEMKeyCertPair as PEMKeyCertPair,
        SelfsignedKeyCertPair as SelfsignedKeyCertPair,
    )
    from eta_nexus.util.io_utils import (
        Suppressor as Suppressor,
        json_import as json_import,
    )
    from eta_nexus.util.logging_utils import (
        LOG_DEBUG as LOG_DEBUG,
        LOG_ERROR as LOG_ERROR,
        LOG_INFO as LOG_INFO,
        LOG_WARNING as LOG_WARNING,
        get_logger as get_logger,
        log_add_filehandler as log_add_filehandler,
    )
    from eta_nexus.util.time_utils import ensure_timezone as ensure_timezone
    from eta_nexus.util.utils import (
        dict_get_any as dict_get_any,
        dict_pop_any as dict_pop_any,
        dict_search as dict_search,
        url_parse as url_parse,
    )


_EXPORTS = {
    "ConnectionManager": ("eta_nexus.connection_manager", "ConnectionManager"),
    "LOG_DEBUG": ("eta_nexus.util.logging_utils", "LOG_DEBUG"),
    "LOG_ERROR": ("eta_nexus.util.logging_utils", "LOG_ERROR"),
    "LOG_INFO": ("eta_nexus.util.logging_utils", "LOG_INFO"),
    "LOG_WARNING": ("eta_nexus.util.logging_utils", "LOG_WARNING"),
    "KeyCertPair": ("eta_nexus.util.auth_utils", "KeyCertPair"),
    "PEMKeyCertPair": ("eta_nexus.util.auth_utils", "PEMKeyCertPair"),
    "SelfsignedKeyCertPair": ("eta_nexus.util.auth_utils", "SelfsignedKeyCertPair"),
    "Suppressor": ("eta_nexus.util.io_utils", "Suppressor"),
    "dict_get_any": ("eta_nexus.util.utils", "dict_get_any"),
    "dict_pop_any": ("eta_nexus.util.utils", "dict_pop_any"),
    "dict_search": ("eta_nexus.util.utils", "dict_search"),
    "ensure_timezone": ("eta_nexus.util.time_utils", "ensure_timezone"),
    "get_logger": ("eta_nexus.util.logging_utils", "get_logger"),
    "json_import": ("eta_nexus.util.io_utils", "json_import"),
    "log_add_filehandler": ("eta_nexus.util.logging_utils", "log_add_filehandler"),
    "url_parse": ("eta_nexus.util.utils", "url_parse"),
}

__all__ = [
    "LOG_DEBUG",
    "LOG_ERROR",
    "LOG_INFO",
    "LOG_WARNING",
    "ConnectionManager",
    "KeyCertPair",
    "PEMKeyCertPair",
    "SelfsignedKeyCertPair",
    "Suppressor",
    "dict_get_any",
    "dict_pop_any",
    "dict_search",
    "ensure_timezone",
    "get_logger",
    "json_import",
    "log_add_filehandler",
    "url_parse",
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
