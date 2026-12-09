.. _eneffco_connection:

Eneffco Connection
======================

Authentication
----------------------------------------------------
The connector uses HTTP Basic authentication with ``usr`` and ``pwd``.
It does not require ``ENEFFCO_API_TOKEN`` or send a ``Postman-Token`` header.
Existing configurations may remove that environment variable.

Writes
----------------------------------------------------
Scalar writes are converted to one sample at the current UTC time with a
one-second interval by default. Datetime-indexed dictionaries and pandas Series
are supported for historical writes. NaN samples are omitted.

EneffcoConnection
----------------------------------------------------
.. autoclass:: eta_nexus.connections::EneffcoConnection
    :members:
    :noindex:

EneffcoNode
----------------------------------------------------
.. autoclass:: eta_nexus.nodes::EneffcoNode
    :inherited-members:
    :exclude-members: get_eneffco_nodes_from_codes, from_dict, from_excel, protocol, as_dict, as_tuple, evolve
    :noindex:

Example Usage
----------------------------------------------------
A simple example using the **Eneffco Connection**:

.. literalinclude:: ../../examples/connections/read_series_eneffco.py
    :start-after: --main--
    :end-before: --main--
    :dedent:
