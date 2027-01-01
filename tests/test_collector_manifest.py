"""Exercise the workflow's actual Python producer with synthetic Git pins only."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import textwrap
import unittest
from unittest.mock import patch


WORKFLOW = Path(__file__).resolve().parents[1] / ".github/workflows/collector-deploy.yml"


class CollectorManifestTests(unittest.TestCase):
    def test_every_archived_build_input_is_pinned(self):
        body = WORKFLOW.read_text().split("python3 - <<'PYTHON'\n", 1)[1].split("\n          PYTHON", 1)[0]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "collector"
            expected = {}
            for name in ("cloud.py", "host/main.mjs", "host/Dockerfile", "deploy/compose.yaml",
                         "Dockerfile", ".dockerignore", "requirements.txt", "core/arena.py",
                         "core/cloud_job.py", "core/total-descriptors.pb", ".git", "core/__pycache__/x"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(name.encode())
                if name != ".git" and "__pycache__" not in name:
                    expected[name] = hashlib.sha256(path.read_bytes()).hexdigest()
            sha = "a" * 40
            with patch.dict(os.environ, RUNNER_TEMP=tmp, SOURCE_SHA=sha), \
                 patch("subprocess.check_output", return_value=sha):
                exec(textwrap.dedent(body), {})
            release = json.loads((root / "release.json").read_text())
            self.assertEqual(release["schema"], 2)
            self.assertEqual(release["files"], expected)
