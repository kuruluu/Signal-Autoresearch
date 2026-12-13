"""Fetch pinned CPU runtime and local weights. Resume interrupted transfers."""
import hashlib
import json
from pathlib import Path
import time
import urllib.request as http
import zipfile

root = Path("D:/NemotronResearch")
root.mkdir(exist_ok=True)
repo = "unsloth/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-GGUF"

def fetch(url, name, size, digest):
    path = root / name
    for attempt in range(8):
        start = path.stat().st_size if path.exists() else 0
        if start == size:
            break
        try:
            req = http.Request(url, headers={"Range": f"bytes={start}-"})
            with http.urlopen(req, timeout=120) as response:
                if start or response.status == 206:
                    assert response.headers["Content-Range"].startswith(f"bytes {start}-")
                with path.open("ab") as out:
                    while chunk := response.read(2**20):
                        out.write(chunk)
        except OSError as exc:
            print(name, type(exc).__name__, start, flush=True)
            time.sleep(5)
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError("Size or digest mismatch: " + name)
    print("Verified", name, flush=True)
    return path

def metadata(url):
    with http.urlopen(url, timeout=45) as response:
        return json.load(response)

release = metadata("https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/b13171")
cpu = next(x for x in release["assets"] if x["name"].endswith("win-cpu-x64.zip"))
archive = fetch(cpu["browser_download_url"], cpu["name"], cpu["size"], cpu["digest"].split(":")[1])
with zipfile.ZipFile(archive) as package:
    package.extractall(root / "runtime")
manifest = root / "weights.json"
if not manifest.exists():
    manifest.write_text(json.dumps(metadata(f"https://huggingface.co/api/models/{repo}?blobs=true")))
info = json.loads(manifest.read_text())
parts = [x for x in info["siblings"] if x["rfilename"].startswith("UD-IQ2_XXS/")]
assert len(parts) == 3
for part in parts:
    name = part["rfilename"]
    fetch(f"https://huggingface.co/{repo}/resolve/{info['sha']}/{name}",
          Path(name).name, part["size"], part["lfs"]["sha256"])
(root / "ready").write_text(info["sha"])
