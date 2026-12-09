"""EnEffCo cassette scrubbing; retain response shapes without credentials or plant data."""

import json
import math
from datetime import UTC, datetime
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

BASE_URL = "https://eneffco.example.org"
FROM_TIME = "2026-10-12T08:00:00+00:00"
TO_TIME = "2026-10-12T09:00:00+00:00"
POINT_IDS = ("11111111-1111-1111-1111-111111111111", "22222222-2222-2222-2222-222222222222")
POINT_CODES = ("POINT_A", "POINT_B")


def normalize_request(request):
    """Match equivalent time boundaries without depending on the replay machine's timezone."""
    parts = urlsplit(request.uri)
    query = [
        (key, datetime.fromisoformat(value).astimezone(UTC).isoformat() if key in {"from", "to"} else value)
        for key, value in parse_qsl(parts.query)
    ]
    request.uri = urlunsplit(parts._replace(query=urlencode(query)))
    return request


class EneffcoScrubber:
    """Map explicitly selected IDs/codes and remove all other metadata before saving."""

    def __init__(self, codes, ids):
        self.codes = codes
        self.ids = ids

    def request(self, request):
        if request.method != "GET":
            raise ValueError("EnEffCo recording only permits read requests")
        parts = urlsplit(request.uri)
        path = parts.path
        for original, alias in self.ids.items():
            path = path.replace(original, alias)
        request.uri = urlunsplit(("https", "eneffco.example.org", path, parts.query, ""))
        request.headers = {k: v for k, v in request.headers.items() if k.lower() in {"accept", "content-type"}}
        return normalize_request(request)

    def response(self, response):
        payload = json.loads(response["body"]["string"])
        if isinstance(payload, list) and payload and "Code" in payload[0]:
            payload = [self.metadata(row) for row in payload if row.get("Code") in self.codes]
        elif isinstance(payload, dict) and "Code" in payload:
            payload = self.metadata(payload)
        elif isinstance(payload, list):
            payload = [self.sample(row, i) for i, row in enumerate(payload)]
        else:
            raise ValueError("Unexpected response shape; refuse to save unsanitized data")
        response["body"]["string"] = json.dumps(payload, allow_nan=False).encode()
        response["headers"] = {"Content-Type": ["application/json"]}
        return response

    def metadata(self, row):
        return {"Id": self.ids[row["Id"]], "Code": self.codes[row["Code"]], "IsActive": bool(row.get("IsActive", True))}

    @staticmethod
    def sample(row, index):
        sample = {k: row[k] for k in ("From", "To", "Value", "VQuality") if k in row}
        value = sample["Value"]
        sample["Value"] = float(100 + index) if value is not None and math.isfinite(float(value)) else None
        return sample
