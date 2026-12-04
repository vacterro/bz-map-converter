"""Bridge to the canonical conversion engine.

The GUI never reimplements conversion logic and never shells out to Python:
it imports the reviewed tools/bzn_compat.py and tools/ter_v6_to_v5.py
directly. In a PyInstaller bundle the tools directory ships next to the
frozen app module; both are added to sys.path by this module.
"""
import importlib
import importlib.util
import sys
from pathlib import Path


def _candidate_roots():
    here = Path(__file__).resolve().parent
    roots = [here.parent / "tools"]
    # Frozen executable: tools/ collected by PyInstaller into _MEIPASS/app.
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        roots.insert(0, Path(meipass) / "tools")
        roots.append(Path(meipass))
    return roots


def _load(name: str):
    tried = []
    for root in _candidate_roots():
        path = root / f"{name}.py"
        if path.is_file():
            spec = importlib.util.spec_from_file_location(name, path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
            spec.loader.exec_module(module)
            return module
        tried.append(str(path))
    raise ImportError(f"engine module {name}.py not found; tried: {tried}")


bzn = _load("bzn_compat")
ter = _load("ter_v6_to_v5")

# Re-exported engine surface used by the service layer.
ConversionError = bzn.ConversionError
convert_map = bzn.convert_map
restore_map = bzn.restore_map
write_result = bzn.write_result
inspect_map = bzn.inspect_map
SIDECAR_SUFFIX = bzn.SIDECAR_SUFFIX
ter_downgrade = ter.convert
