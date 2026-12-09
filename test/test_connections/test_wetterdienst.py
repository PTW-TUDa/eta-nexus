import inspect
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pandas as pd
import pytest
from dateutil import tz
from wetterdienst.provider.dwd.mosmix.api import DwdForecastDate, DwdMosmixStationGroup

from eta_nexus.connections import WetterdienstConnection, WetterdienstPredictionConnection
from eta_nexus.nodes import Node

pred_nodes = [
    Node(
        "pred_node1",
        "https://opendata.dwd.de",
        "wetterdienst_prediction",
        parameter="WIND_SPEED",
        mosmix_type="SMALL",
        station_id="K2596",  # Darmstadt prediction ID
    ),
    Node(
        "pred_node2",
        "https://opendata.dwd.de",
        "wetterdienst_prediction",
        parameter="temperature_air_mean_2m",
        mosmix_type="LARGE",
        latlon=(49.86376654168076, 8.681726558050716),
        number_of_stations=3,
    ),
]

obsv_nodes = [
    Node(
        "obsv_node1",
        "https://opendata.dwd.de",
        "wetterdienst_observation",
        parameter="temperature_air_mean_2m",
        station_id="00917",  # Darmstadt observation ID
        interval=600,
    ),
    Node(
        "obsv_node2",
        "https://opendata.dwd.de",
        "wetterdienst_observation",
        parameter="HUMIDITY",
        station_id="00044",
        interval=3600,
    ),
    Node(
        "obsv_node3",
        "https://opendata.dwd.de",
        "wetterdienst_observation",
        parameter="HUMIDITY",
        latlon=(49.86376654168076, 8.681726558050716),
        number_of_stations=3,
        interval=3600,
    ),
]


class TestWetterdienstConnection:
    def test_prediction_default_interval(self):
        parameters = inspect.signature(WetterdienstPredictionConnection.read_series).parameters

        assert parameters["interval"].default == 3600

    @pytest.mark.xfail(reason="The Wetterdienst API is unstable.")
    @pytest.mark.timeout(60)
    def test_observation(self):
        connection = WetterdienstConnection.from_node(obsv_nodes)

        from_datetime = datetime(2024, 1, 16, 15, 00).replace(tzinfo=UTC)
        to_datetime = datetime(2024, 1, 16, 20, 00).replace(tzinfo=UTC)

        result = connection.read_series(from_time=from_datetime, to_time=to_datetime, interval=timedelta(minutes=20))

        assert result.shape == (16, 5)

    @pytest.mark.xfail(reason="The Wetterdienst API is unstable.")
    @pytest.mark.timeout(60)
    def test_prediction(self):
        connection = WetterdienstConnection.from_node(pred_nodes)

        from_datetime = datetime.now()
        to_datetime = from_datetime + timedelta(days=1)

        result = connection.read_series(from_time=from_datetime, to_time=to_datetime)

        assert result.shape == (24, 4)
        assert result.index.tzinfo == tz.tzlocal(), "The index should be timezone aware"


class TestWetterdienstPredictionRequest:
    """Offline tests that pin the DwdMosmixRequest signature without hitting the live DWD API."""

    def test_read_series_builds_request_with_new_signature(self):
        node = Node(
            "pred_temp",
            "https://opendata.dwd.de",
            "wetterdienst_prediction",
            parameter="temperature_air_mean_2m",
            mosmix_type="SMALL",
            station_id="K2596",  # Darmstadt prediction ID
        )
        connection = WetterdienstConnection.from_node(node)

        from_datetime = datetime(2024, 1, 16, 12, 0).replace(tzinfo=UTC)
        to_datetime = datetime(2024, 1, 16, 18, 0).replace(tzinfo=UTC)

        # Patch retrieve_stations so no network call happens; we only care about how the request is built.
        with (
            patch(
                "eta_nexus.connections.wetterdienst_connection.DwdMosmixRequest",
                autospec=True,
            ) as mock_request,
            patch.object(
                WetterdienstConnection,
                "retrieve_stations",
                return_value=pd.DataFrame({node.name: [1.0]}),
            ),
        ):
            # Call with the default interval to also cover the previously crashing (interval=0) path.
            connection.read_series(from_time=from_datetime, to_time=to_datetime)

        mock_request.assert_called_once()
        kwargs = mock_request.call_args.kwargs

        # New signature: 'parameters' list of (resolution, dataset, parameter); no 'parameter'/'mosmix_type' kwargs.
        assert "parameter" not in kwargs
        assert "mosmix_type" not in kwargs
        assert kwargs["parameters"] == [("hourly", "small", "temperature_air_mean_2m")]

        # issue and station_group must be forwarded from the node (previously dropped).
        assert kwargs["issue"] == DwdForecastDate.LATEST
        assert kwargs["station_group"] == DwdMosmixStationGroup.SINGLE_STATIONS
