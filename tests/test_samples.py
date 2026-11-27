import json
from pathlib import Path

from b1evidence.manifest.keys import load_public
from b1evidence.manifest.signing import verify_envelope

S = Path(__file__).resolve().parent.parent / "samples"


def test_committed_sample_manifest_verifies():
    env = json.loads((S / "demo_case.manifest.json").read_text(encoding="utf-8"))
    assert verify_envelope(env, load_public(S / "demo_public_key.pem")) == (True, "ok")
    env["manifest"]["case_id"] = "X"
    assert not verify_envelope(env, load_public(S / "demo_public_key.pem"))[0]
