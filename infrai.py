import os
import time
from types import SimpleNamespace
import requests

BASE_URL = "https://api.infrai.cc"


class InfraiError(RuntimeError):
    pass


def _call(method, path, payload=None):
    key = os.environ["INFRAI_API_KEY"]
    for attempt in range(4):
        response = requests.request(
            method=method,
            url=f"{BASE_URL}{path}",
            json=payload,
            headers={"Authorization": f"Bearer {key}"},
            timeout=30,
        )
        if response.status_code == 429 and attempt < 3:
            retry_after = response.headers.get("Retry-After")
            delay = float(retry_after) if retry_after else 2**attempt
            time.sleep(delay)
            continue
        try:
            envelope = response.json()
        except ValueError as exc:
            raise InfraiError(f"invalid response: {response.status_code}") from exc
        if not envelope.get("ok"):
            error = envelope.get("error") or {}
            raise InfraiError(error.get("code", "request rejected"))
        return envelope.get("data") or {}
    raise InfraiError("request was rate limited")


def _post(path, **payload):
    return _call("POST", path, payload)


cron = SimpleNamespace(
    create=lambda **kw: _post("/v1/cron/create", **kw),
)
queue = SimpleNamespace(
    publish=lambda **kw: _post("/v1/queue/publish", **kw),
)
storage = SimpleNamespace(
    bucket=SimpleNamespace(create=lambda **kw: _post("/v1/storage/bucket/create", **kw)),
    object=SimpleNamespace(
        presign=lambda bucket, key, **kw: _post(f"/v1/storage/object/presign/{bucket}/{key}", **kw),
        delete_batch=lambda bucket, payload: _call("POST", f"/v1/storage/object/delete_batch/{bucket}", payload),
    ),
)
