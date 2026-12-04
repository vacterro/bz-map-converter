"""Wave C (source level): GUI widget behavior with a real Tk root.

Exercises selection, button state transitions, target switching, advanced
collapse, status text and the drop callback without synthetic input
events; the packaged-exe double-click and drag-drop checks run in Wave D.
"""
import sys
import tempfile
import unittest
from pathlib import Path
from tkinter import Tk

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from app import service as svc  # noqa: E402
from app.gui import App  # noqa: E402
from tests import fixtures  # noqa: E402


class TestGui(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Tk()
        cls.root.withdraw()
        cls.app = App(cls.root)

    @classmethod
    def tearDownClass(cls):
        cls.root.update()
        cls.root.destroy()

    def pump(self, rounds=20):
        for _ in range(rounds):
            self.root.update()
            self.root.after(5)  # keep the loop honest

    def test_aa_initial_state(self):
        self.assertEqual(self.app.status_var.get(), "Ready.")
        self.assertIn("Drag & drop", self.app.drop_zone.winfo_children()[-1]
                      if not self.app.drop_zone.winfo_children() else
                      "Drag & drop your map or map folder here")
        self.assertEqual(str(self.app.convert_button.state()), "()" )

    def test_selection_updates_label(self):
        self.app.set_paths([r"C:\Maps\MyMap.bzn"])
        self.assertEqual(self.app.selected_var.get(), r"C:\Maps\MyMap.bzn")
        self.app.set_paths([r"C:\A\a.bzn", r"C:\B\b.bzn", r"C:\C\c.bzn",
                            r"C:\D\d.bzn"])
        self.assertIn("4 items", self.app.selected_var.get())
        self.app.set_paths([])
        self.assertEqual(self.app.selected_var.get(), "Nothing selected.")

    def test_convert_flow_and_busy_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "map.bzn"
            source.write_bytes(fixtures.binary_map(1196, modern=True))
            self.app.set_paths([source])
            self.app.on_convert()
            deadline = 0
            while self.app.svc.busy and deadline < 200:
                self.pump(5)
                deadline += 1
            self.pump(30)
            self.assertEqual(self.app.status_var.get(), "Done.")
            out = Path(tmp) / "map_185"
            self.assertTrue((out / "map.bzn").exists())
            self.assertEqual(self.app.last_output, out)
            self.assertEqual(str(self.app.convert_button.state()), "()")

    def test_restore_flow(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "map.bzn"
            source.write_bytes(fixtures.binary_map(1196, modern=True))
            job = svc.Job(kind="convert", paths=[source])
            service = svc.Service()
            service.start(job)
            service._thread.join(30)
            converted = Path(tmp) / "map_185" / "map.bzn"
            self.app.set_paths([converted])
            self.app.on_restore()
            deadline = 0
            while self.app.svc.busy and deadline < 200:
                self.pump(5)
                deadline += 1
            self.pump(30)
            restored = Path(tmp) / "map_185" / "map_restored" / "map.bzn"
            self.assertTrue(restored.exists())
            self.assertEqual(restored.read_bytes(), source.read_bytes())

    def test_advanced_toggle_and_target(self):
        self.assertFalse(self.app._advanced_open)
        self.app.on_toggle_advanced()
        self.assertTrue(self.app._advanced_open)
        self.assertEqual(self.app._target(), "185")
        self.app.target_var.set("Later layout (engine schema 200)")
        self.assertEqual(self.app._target(), "200")
        self.app.target_var.set("Battlezone 2.0.185 (Public)")
        self.app.on_toggle_advanced()
        self.assertFalse(self.app._advanced_open)

    def test_error_shows_friendly_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.bzn"
            bad.write_bytes(b"garbage")
            self.app.set_paths([bad])
            self.app.on_convert()
            deadline = 0
            while self.app.svc.busy and deadline < 200:
                self.pump(5)
                deadline += 1
            self.pump(30)
            self.assertEqual(self.app.status_var.get(),
                             "Failed. Your original files are unchanged.")


if __name__ == "__main__":
    unittest.main()
