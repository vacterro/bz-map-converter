"""Wave A: byte-exact parity between the GUI service path and the CLI.

The service must produce the same output bytes and the same sidecar JSON as
`python tools/bzn_compat.py convert / convert-pack` for every supported
input class: binary and text maps across reviewed versions, modern and
legacy crafts, isDamped fields, already-compatible maps, repeated
conversion, and full packs.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from app import service as svc  # noqa: E402
import bzn_compat as bzn  # noqa: E402
from tests import fixtures  # noqa: E402


def cli(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(ROOT / "tools" / "bzn_compat.py"),
                           *args], capture_output=True, text=True)


class ParityBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def service_convert(self, data: bytes, name="map.bzn", target="185"):
        source = self.root / "src"
        source.mkdir(exist_ok=True)
        path = source / name
        path.write_bytes(data)
        job = svc.Job(kind="convert", paths=[path], target=target)
        service = svc.Service()
        service.start(job)
        service._thread.join(30)
        events = list(service.events.queue)
        return events, self.root / "src" / f"{path.stem}_{target}"


class TestSingleMapParity(ParityBase):

    def run_case(self, data: bytes, name: str, target: str = "185"):
        events, out_dir = self.service_convert(data, name, target)
        self.assertEqual(events[-1][0], "done", events)
        # CLI reference conversion in its own directory.
        cli_dir = self.root / "cli"
        cli_dir.mkdir(exist_ok=True)
        result = cli(["convert", str(self.root / "src" / name),
                      "--to", target, "--output-dir", str(cli_dir)])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((cli_dir / name).exists())
        self.assertEqual((out_dir / name).read_bytes(),
                         (cli_dir / name).read_bytes())
        self.assertEqual(
            (Path(str(out_dir / name) + ".compat.json")).read_bytes(),
            (Path(str(cli_dir / name) + ".compat.json")).read_bytes())

    def test_binary_1196_modern(self):
        self.run_case(fixtures.binary_map(1196, modern=True), "a1196.bzn")

    def test_binary_1197_modern_damped(self):
        self.run_case(fixtures.binary_map(1197, modern=True), "a1197.bzn")

    def test_binary_1200_modern_damped(self):
        self.run_case(fixtures.binary_map(1200, modern=True), "a1200.bzn")

    def test_binary_1203_modern(self):
        self.run_case(fixtures.binary_map(1203, modern=True), "a1203.bzn")

    def test_text_1203(self):
        self.run_case(fixtures.text_map(1203, modern=True), "text1203.bzn")

    def test_unsupported_version_refused(self):
        for version in (1195, 1204):
            with self.assertRaises(bzn.ConversionError):
                bzn.convert_map(fixtures.binary_map(version, modern=True),
                                target="185")

    def test_binary_legacy_craft(self):
        self.run_case(fixtures.binary_map(1196, modern=False), "legacy.bzn")

    def test_text_modern(self):
        self.run_case(fixtures.text_map(1196, modern=True), "text.bzn")

    def test_text_damped_1200(self):
        self.run_case(fixtures.text_map(1200, modern=True), "text1200.bzn")

    def test_already_compatible(self):
        legacy = fixtures.binary_map(1196, modern=False, damped=False)
        events, out_dir = self.service_convert(legacy, "ready.bzn")
        self.assertEqual(events[-1][0], "done")
        summary = events[-1][1]
        self.assertEqual(summary.already_compatible, 1)
        self.assertEqual(summary.converted, 0)
        self.assertEqual((out_dir / "ready.bzn").read_bytes(), legacy)

    def test_repeated_conversion_identical(self):
        data = fixtures.binary_map(1196, modern=True)
        events, out_dir = self.service_convert(data, "rep.bzn")
        self.assertEqual(events[-1][0], "done")
        # Second run into the same output directory must reuse it untouched.
        events2, out_dir2 = self.service_convert(data, "rep.bzn")
        self.assertEqual(events2[-1][0], "done")
        self.assertEqual(out_dir2, out_dir)
        self.assertEqual(sorted(p.name for p in out_dir.iterdir()),
                         ["rep.bzn", "rep.bzn.compat.json"])


class TestPackParity(ParityBase):

    def build_pack(self) -> Path:
        pack = self.root / "pack"
        (pack / "Sub").mkdir(parents=True, exist_ok=True)
        (pack / "m1.bzn").write_bytes(fixtures.binary_map(1196, modern=True))
        (pack / "Sub" / "m2.bzn").write_bytes(fixtures.binary_map(1200, modern=True))
        (pack / "terrain.trn").write_bytes(b"[Texture]\r\nTileTexture1=\"a.tga\"\r\n")
        (pack / "Sub" / "noise.wav").write_bytes(b"\x00" * 32)
        return pack

    def test_pack_matches_cli(self):
        pack = self.build_pack()
        job = svc.Job(kind="convert", paths=[pack], target="185")
        service = svc.Service()
        service.start(job)
        service._thread.join(60)
        events = list(service.events.queue)
        self.assertEqual(events[-1][0], "done", events)
        out = self.root / "pack_185"
        cli_out = self.root / "pack_cli"
        result = cli(["convert-pack", str(pack), "--to", "185",
                      "--output-dir", str(cli_out)])
        self.assertEqual(result.returncode, 0, result.stderr)
        for produced in out.rglob("*"):
            if produced.is_file():
                twin = cli_out / produced.relative_to(out)
                self.assertTrue(twin.exists(), produced)
                self.assertEqual(produced.read_bytes(), twin.read_bytes(), produced)
        self.assertEqual(len(list(out.rglob("*.bzn"))), 2)
        summary = events[-1][1]
        self.assertEqual(summary.converted, 2)
        self.assertEqual(summary.assets_copied, 2)


if __name__ == "__main__":
    unittest.main()
