from voiceguard.policy import default_policy
from voiceguard.simulation import Simulation, generate
from voiceguard.store import Store, calls


def test_integrity_covers_served_call_projection(tmp_path):
    db = Store(f"sqlite:///{tmp_path / 'projection.db'}")
    sample = generate(Simulation(scenario="early_disclosure"), 0)[0]
    db.ingest(sample, default_policy(), trusted=True)
    with db.write() as conn:
        conn.execute(calls.update().values(decision="PASS", body="{}"))
    assert db.verify()["valid"] is False
    db.engine.dispose()
