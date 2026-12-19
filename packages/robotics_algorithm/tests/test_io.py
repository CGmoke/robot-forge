"""robotics_algorithm.io.yaml_config 与 robotics_algorithm.io.binary_envelope 的测试。"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from robotics_algorithm.io.binary_envelope import pack, unpack
from robotics_algorithm.io.yaml_config import dump_yaml, load_yaml


class TestYamlConfig:
    def test_dump_load_round_trip(self, tmp_path):
        path = tmp_path / "cfg.yaml"
        data = {"name": "robot", "limits": [0.1, 0.2], "nested": {"a": 1}}
        dump_yaml(data, path)
        loaded = load_yaml(path)
        assert loaded == data

    def test_load_missing_with_default(self, tmp_path):
        loaded = load_yaml(tmp_path / "nope.yaml", default={"x": 1}, allow_missing=True)
        assert loaded == {"x": 1}

    def test_load_missing_rejected(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            load_yaml(tmp_path / "nope.yaml")

    def test_load_invalid_yaml_raises(self, tmp_path):
        path = tmp_path / "bad.yaml"
        path.write_text("a: [1, 2\n", encoding="utf-8")
        with pytest.raises(Exception):
            load_yaml(path)

    def test_lazy_import_without_pyyaml(self, tmp_path):
        existing = tmp_path / "existing.yaml"
        existing.write_text("port: 8080\n", encoding="utf-8")
        missing = tmp_path / "missing.yaml"
        out_path = tmp_path / "nested" / "out.yaml"
        src_root = Path(__file__).resolve().parent.parent / "src"

        script = """
import dataclasses
import sys
from pathlib import Path


class _BlockYamlFinder:
    def find_spec(self, fullname, path, target=None):
        if fullname == "yaml" or fullname.startswith("yaml."):
            raise ModuleNotFoundError("No module named 'yaml'")
        return None


for name in list(sys.modules):
    if name == "yaml" or name.startswith("yaml."):
        del sys.modules[name]
sys.meta_path.insert(0, _BlockYamlFinder())

import robotics_algorithm.io
from robotics_algorithm.io.binary_envelope import pack, unpack
from robotics_algorithm.io.yaml_config import dump_yaml, from_dict, load_yaml

header, attachments = unpack(pack({"k": 1}, b"hi"))
assert header == {"k": 1} and attachments == [b"hi"]


@dataclasses.dataclass
class DemoConfig:
    host: str = "localhost"
    port: int = 8080


cfg = from_dict(DemoConfig, {"port": 9000})
assert cfg == DemoConfig(host="localhost", port=9000)

existing, missing, out_path = map(Path, sys.argv[1:4])
assert load_yaml(missing, allow_missing=True, default={"x": 1}) == {"x": 1}

try:
    load_yaml(existing)
except ImportError as exc:
    assert "PyYAML" in str(exc), exc
else:
    raise AssertionError("expected ImportError from load_yaml without PyYAML")

try:
    dump_yaml({"a": 1}, out_path)
except ImportError as exc:
    assert "PyYAML" in str(exc), exc
else:
    raise AssertionError("expected ImportError from dump_yaml without PyYAML")

assert not out_path.exists()
assert not out_path.parent.exists()
"""
        env = os.environ.copy()
        env["PYTHONPATH"] = str(src_root)
        result = subprocess.run(
            [sys.executable, "-c", script, str(existing), str(missing), str(out_path)],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr


class TestBinaryEnvelope:
    def test_round_trip_raw(self):
        blob = pack({"kind": "img", "version": 1}, b"\x00\x01\x02", b"payload")
        header, attachments = unpack(blob, backend="raw")
        assert header == {"kind": "img", "version": 1}
        assert attachments == [b"\x00\x01\x02", b"payload"]

    def test_no_attachments(self):
        blob = pack({"kind": "meta"})
        header, attachments = unpack(blob)
        assert attachments == []

    def test_round_trip_empty_header(self):
        blob = pack({})
        header, attachments = unpack(blob)
        assert header == {}
        assert attachments == []

    def test_corrupt_payload_rejected(self):
        with pytest.raises(Exception):
            unpack(b"\xde\xad\xbe\xef")
