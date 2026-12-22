"""Build the offline Chrome distribution from a fixed list of public files."""
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo

root = Path(__file__).resolve().parents[1]
src = root / "extension"
version = json.loads((src / "manifest.json").read_text("utf8"))["version"]
target = root / "dist" / f"sqliguard-extension-v{version}.zip"
target.parent.mkdir(exist_ok=True)
with ZipFile(target, "w") as archive:
    for name in ("manifest.json", "popup.html", "popup.js", "worker.js", "icon.png"):
        content = (src / name).read_bytes()
        archive.writestr(ZipInfo(name), content if name.endswith(".png") else content.replace(b"\r\n", b"\n"))
with ZipFile(target) as archive:
    assert archive.testzip() is None
print(target)
