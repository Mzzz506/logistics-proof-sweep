from dataclasses import dataclass
from datetime import datetime, timezone
import infrai

BUCKET = "logistics-proof"
QUEUE = "shipment-cleanup"
SWEEP_URL = "https://example.com/hooks/shipment-cleanup"


@dataclass(frozen=True)
class ShipmentEvent:
    shipment_id: str
    happened_at: datetime
    status: str


@dataclass(frozen=True)
class ProofOfDelivery:
    shipment_id: str
    object_key: str
    uploaded_at: datetime


@dataclass(frozen=True)
class CleanupRequest:
    events: list[ShipmentEvent]
    proofs: list[ProofOfDelivery]
    before: datetime


def stale_proof_keys(request: CleanupRequest) -> list[str]:
    delivered = {event.shipment_id for event in request.events if event.status == "delivered"}
    return [
        proof.object_key
        for proof in request.proofs
        if proof.shipment_id in delivered and proof.uploaded_at < request.before
    ]


def prepare_storage() -> None:
    infrai.storage.bucket.create(name=BUCKET)


def schedule_sweep() -> str:
    job = infrai.cron.create(cron_expr="0 2 * * *", task=SWEEP_URL)
    return job["job_id"]


def enqueue_cleanup(keys: list[str]) -> dict:
    return infrai.queue.publish(queue=QUEUE, payload={"object_keys": keys})


def cleanup(request: CleanupRequest) -> list[str]:
    keys = stale_proof_keys(request)
    if keys:
        enqueue_cleanup(keys)
        infrai.storage.object.delete_batch(BUCKET, {"keys": keys})
    return keys


def presigned_read_url(object_key: str) -> str:
    result = infrai.storage.object.presign(
        BUCKET,
        object_key,
        op="get",
        expires_seconds=600,
        response_disposition="attachment",
    )
    return result["url"]


if __name__ == "__main__":
    prepare_storage()
    job_id = schedule_sweep()
    print(f"scheduled cleanup job {job_id}")
