from __future__ import annotations

import json
import os
import subprocess
import sys


def test_topic2_backend_starts_without_agent(topic2_client, tmp_path):
    result = topic2_client.health()
    assert result["status"] == "ok"
    assert result["agent_required"] is False
    script = "import json,sys; import apps.topic2_backend.api.app; print(json.dumps(sorted(m for m in sys.modules if 'topic3_agent' in m or m.startswith('ultrafast_agent'))))"
    env = {**os.environ, "TOPIC2_DB_PATH": str(tmp_path / "isolated.db")}
    process = subprocess.run(
        [sys.executable, "-c", script],
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )
    assert json.loads(process.stdout.strip()) == []
