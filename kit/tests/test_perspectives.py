"""Exercise the real CLI in a disposable project, including its saved camera."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]


def main():
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp)
        for folder in ("art", "data", "examples", "pxkit"):
            shutil.copytree(KIT / folder, project / folder, ignore=shutil.ignore_patterns("__pycache__"))

        def run(*args, expected=0):
            result = subprocess.run([sys.executable, "-I", "examples/build_all.py", *args],
                                    cwd=project, capture_output=True, text=True)
            assert result.returncode == expected, (args, result.stdout, result.stderr)
            if not expected:
                assert "VALIDATION OK" in result.stdout

        def check(out, mode, folders):
            manifest = json.loads((out / "art_manifest.json").read_text(encoding="utf-8"))
            assert manifest["perspective"] == mode
            assert {name.split("/")[0] for name in manifest["sheets"]} == folders
            colors = json.loads((out / "data/palette.json").read_text(encoding="utf-8"))["colors"]
            assert ("turf3" in colors) == (mode == "iso")

        out = project / "out"
        pref = project / "perspective.json"
        run("--iso", "--topdown", expected=2)
        run("--remember", expected=2)
        run("--sideview", "godot", expected=2)
        assert not out.exists()
        run("--iso", "--remember")
        check(out / "iso", "iso", {"iso"})
        assert json.loads(pref.read_text())["perspective"] == "iso"
        # Other modes must not even import the park or need its palette.
        (project / "art/iso/ramps.json").unlink()
        (project / "examples/iso_park.py").unlink()
        run("--sideview", "--remember")
        check(out / "sideview", "sideview", {"scene", "vfx"})
        run("custom")
        check(project / "custom", "sideview", {"scene", "vfx"})
        run("--topdown")
        assert json.loads(pref.read_text())["perspective"] == "sideview"
        pref.write_text('{"perspective":"unknown"}')
        run(expected=2)
        pref.unlink()
        run()
        check(out, "topdown", {"char", "weapons", "props", "world", "vfx"})
        check(out / "sideview", "sideview", {"scene", "vfx"})
        check(out / "iso", "iso", {"iso"})
        assert not pref.exists()
    print("PERSPECTIVES OK")


if __name__ == "__main__":
    main()
