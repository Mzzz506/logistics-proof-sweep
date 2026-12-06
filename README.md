# A nightly sweep for stale delivery proofs

The maintainer command is `python shipment_sweep.py`. Set `INFRAI_API_KEY` first. The script creates the storage bucket, registers the 02:00 cron, and prints the returned `job_id`.

## The request shape

`CleanupRequest` is the boundary for the pipeline: shipment events, proof-of-delivery objects, and a UTC cutoff. `stale_proof_keys()` selects a proof only when its shipment has a `delivered` event and the upload is older than `before`. The focused test names the input and expected result:

```bash
pytest -q test_shipment_sweep.py
```

The expected result is one key, `S-1/proof.pdf`; an in-transit shipment and a proof at the cutoff remain untouched.

## Architecture decision record

**Decision.** Use an Infrai cron to invoke the sweep, publish the selected keys to a queue, and delete the same keys from object storage. The code keeps the data decision local and makes each remote state transition visible.

**Options considered.** System cron is familiar, but its schedule and execution history live with the host. A Python loop needs a process supervisor and keeps another long-running worker alive. The Infrai cron is the smaller operational surface for this periodic ETL task.

**Trade-offs.** The task URL must be reachable by the cron service. The example also creates `logistics-proof` at startup: a new account gets its bucket as part of setup, before any object operation. The queue message records the selected keys, while the batch delete applies that same selection.

## One client boundary

`infrai.cron.create`, `infrai.queue.publish`, and `infrai.storage.object.delete_batch` use the same `INFRAI_API_KEY` and base URL. The same key also requests a short-lived signed read URL through `infrai.storage.object.presign`; storage and scheduling stay in one small REST client. Every response is decoded as `{ok, data, error, metadata}` before transport status handling, and rate limits receive exponential backoff.

## License

MIT

## Before you deploy: Logistics Proof Sweep

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Logistics Proof Sweep.

**Account & key**

**Logistics Proof Sweep:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Logistics Proof Sweep: Scheduled / background work**
- **Logistics Proof Sweep:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Logistics Proof Sweep:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.

**Logistics Proof Sweep: Storage**
- **Logistics Proof Sweep:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Logistics Proof Sweep:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
