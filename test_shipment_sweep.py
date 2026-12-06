from datetime import datetime, timezone
from shipment_sweep import CleanupRequest, ProofOfDelivery, ShipmentEvent, stale_proof_keys


def test_only_old_proof_for_delivered_shipment_is_selected():
    old = datetime(2026, 1, 1, tzinfo=timezone.utc)
    cutoff = datetime(2026, 2, 1, tzinfo=timezone.utc)
    request = CleanupRequest(
        events=[
            ShipmentEvent("S-1", old, "delivered"),
            ShipmentEvent("S-2", old, "in_transit"),
        ],
        proofs=[
            ProofOfDelivery("S-1", "S-1/proof.pdf", old),
            ProofOfDelivery("S-1", "S-1/current.pdf", cutoff),
            ProofOfDelivery("S-2", "S-2/proof.pdf", old),
        ],
        before=cutoff,
    )
    assert stale_proof_keys(request) == ["S-1/proof.pdf"]
