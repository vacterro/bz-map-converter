"""Wave B: filesystem safety and output policy, plus restoration flows.

Covers: source bytes never change, original filenames kept, Unicode and
spaces in paths, read-only source files, unwritable destination, output
bumping on conflicting existing output, reuse of identical output, TER v6
downgrade inside packs, sidecar handling, cancelled jobs, and error
mappings.
"""
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from app import service as svc  # noqa: E402
from tests import fixtures  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def run_job(self, job, expect="done"):
        service = svc.Service()
        self.assertTrue(service.start(job))
        service._thread.join(60)
        events = list(service.events.queue)
        self.assertEqual(events[-1][0], expect, events)
        return events

    def write_map(self, name="map.bzn", data=None, folder=".") -> Path:
        folder = self.root / folder
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / name
        path.write_bytes(data or fixtures.binary_map(1196, modern=True))
        return path


class TestSafety(Base):

    def test_source_untouched_and_filename_kept(self):
        source = self.write_map()
        before = source.read_bytes()
        job = svc.Job(kind="convert", paths=[source])
        events = self.run_job(job)
        summary = events[-1][1]
        out = summary.outputs[0]
        self.assertEqual(out.parent.name, "map_185")
        self.assertEqual(out.name, "map.bzn")
        self.assertEqual(source.read_bytes(), before)

    def test_unicode_and_spaces(self):
        source = self.write_map(name="Карта с пробелом Ő.bzn")
        job = svc.Job(kind="convert", paths=[source])
        events = self.run_job(job)
        summary = events[-1][1]
        out = summary.outputs[0]
        self.assertEqual(out.name, "Карта с пробелом Ő.bzn")
        self.assertTrue(out.parent.name.endswith("_185"))

    def test_readonly_source(self):
        source = self.write_map()
        source.chmod(stat.S_IREAD)
        try:
            job = svc.Job(kind="convert", paths=[source])
            events = self.run_job(job)
            self.assertEqual(events[-1][1].converted, 1)
        finally:
            source.chmod(stat.S_IWRITE)

    def test_unwritable_destination(self):
        source = self.write_map()
        # A file occupies the intended output-directory name, so no
        # directory can be created there.
        blocked = self.root / "blocked"
        blocked.write_bytes(b"not a directory")
        job = svc.Job(kind="convert", paths=[source], output_dir=blocked)
        events = self.run_job(job, expect="error")
        friendly = events[-1][1][0]
        self.assertIn("cannot be written", friendly)

    def test_no_write_into_source_folder_without_new_name(self):
        source = self.write_map()
        job = svc.Job(kind="convert", paths=[source], output_dir=source.parent)
        events = self.run_job(job, expect="error")
        self.assertIn("would overwrite your original map", events[-1][1][0])

    def test_conflicting_output_bumps_directory(self):
        source = self.write_map()
        self.run_job(svc.Job(kind="convert", paths=[source]))
        # Change the map: same name, different bytes -> new output dir.
        source.write_bytes(fixtures.binary_map(1200, modern=True))
        events = self.run_job(svc.Job(kind="convert", paths=[source]))
        summary = events[-1][1]
        self.assertEqual(summary.outputs[0].parent.name, "map_185_2")

    def test_restore_roundtrip(self):
        source = self.write_map()
        events = self.run_job(svc.Job(kind="convert", paths=[source]))
        converted = events[-1][1].outputs[0]
        events = self.run_job(svc.Job(kind="restore", paths=[converted]))
        restored = events[-1][1].outputs[0]
        self.assertEqual(restored.parent.name, "map_restored")
        self.assertEqual(restored.read_bytes(), source.read_bytes())

    def test_restore_edited_map_refused(self):
        source = self.write_map()
        events = self.run_job(svc.Job(kind="convert", paths=[source]))
        converted = events[-1][1].outputs[0]
        data = bytearray(converted.read_bytes())
        data[-1] ^= 0xFF
        converted.write_bytes(bytes(data))
        events = self.run_job(svc.Job(kind="restore", paths=[converted]),
                              expect="error")
        self.assertIn("changed since conversion", events[-1][1][0])

    def test_restore_missing_sidecar(self):
        source = self.write_map()
        events = self.run_job(svc.Job(kind="convert", paths=[source]))
        converted = events[-1][1].outputs[0]
        Path(str(converted) + ".compat.json").unlink()
        events = self.run_job(svc.Job(kind="restore", paths=[converted]),
                             expect="error")
        self.assertIn("restoration information", events[-1][1][0])

    def test_cancel_between_files(self):
        pack = self.root / "pack"
        pack.mkdir()
        for index in range(30):
            (pack / f"m{index:02}.bzn").write_bytes(
                fixtures.binary_map(1196, modern=True))
        job = svc.Job(kind="convert", paths=[pack])
        service = svc.Service()
        self.assertTrue(service.start(job))
        service.cancel()
        service._thread.join(60)
        events = list(service.events.queue)
        self.assertIn(events[-1][0], ("cancelled", "done"))
        if events[-1][0] == "cancelled":
            out = self.root / "pack_185"
            if out.exists():
                for produced in out.rglob("*.bzn"):
                    # every written map must be a complete, parseable file
                    import bzn_compat as bzn
                    bzn.inspect_map(produced.read_bytes())


class TestPackTer(Base):

    def test_pack_downgrades_ter_v6(self):
        pack = self.root / "pack"
        pack.mkdir()
        (pack / "m.bzn").write_bytes(fixtures.binary_map(1196, modern=True))
        (pack / "t.TER").write_bytes(fixtures.ter_v6())
        (pack / "t.WAT").write_bytes(fixtures.ter_v5()[:8] + b"\x00" * 8)
        events = self.run_job(svc.Job(kind="convert", paths=[pack]))
        summary = events[-1][1]
        out = summary.outputs[0].parent
        self.assertEqual(summary.terrains_downgraded, 1)
        self.assertEqual((out / "t.TER").read_bytes(),
                         fixtures.ter_v5())
        # v5 terrain files are copied unchanged, not downgraded again.
        (pack / "old.TER").write_bytes(fixtures.ter_v5())
        (pack / "t.TER").write_bytes(fixtures.ter_v5())
        events = self.run_job(svc.Job(kind="convert", paths=[pack]))
        summary = events[-1][1]
        self.assertEqual(summary.terrains_downgraded, 0)
        out2 = summary.outputs[0].parent
        self.assertEqual((out2 / "old.TER").read_bytes(), fixtures.ter_v5())

    def test_ter_v6_only_folder_without_bzn_refused(self):
        pack = self.root / "pack"
        pack.mkdir()
        (pack / "t.TER").write_bytes(fixtures.ter_v6())
        events = self.run_job(svc.Job(kind="convert", paths=[pack]),
                              expect="error")
        self.assertIn("No Battlezone .bzn maps", events[-1][1][1])

    def test_no_maps_in_folder(self):
        empty = self.root / "empty"
        empty.mkdir()
        events = self.run_job(svc.Job(kind="convert", paths=[empty]),
                              expect="error")
        self.assertIn("No Battlezone .bzn maps", events[-1][1][1])

    def test_invalid_file(self):
        bad = self.write_map(name="bad.bzn", data=b"not a bzn at all")
        events = self.run_job(svc.Job(kind="convert", paths=[bad]),
                              expect="error")
        friendly = events[-1][1][0]
        self.assertTrue("does not support" in friendly
                        or "not a supported Battlezone map" in friendly, friendly)

    def test_unsupported_version(self):
        old = self.write_map(name="old.bzn",
                             data=fixtures.binary_map(1010, modern=False))
        events = self.run_job(svc.Job(kind="convert", paths=[old]),
                              expect="error")
        self.assertIn("does not support", events[-1][1][0])

    def test_missing_input(self):
        ghost = self.root / "ghost.bzn"
        events = self.run_job(svc.Job(kind="convert", paths=[ghost]),
                              expect="error")
        self.assertIn("could not be found", events[-1][1][0])


if __name__ == "__main__":
    unittest.main()
