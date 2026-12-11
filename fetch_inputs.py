"""Fetch pinned course inputs from their upstream GitHub mirrors."""
from base64 import b64decode
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
launch_fields = ("flight_number", "date_utc", "rocket", "payloads", "launchpad", "cores", "id", "name")
for filename, asset in manifest.items():
    if filename == "scrape_export.csv":
        continue  # The current web lab reads the Wikipedia historical page.
    source = asset["url"].split("/")
    repo = "/".join(source[3:5])
    sha = asset["gitBlob"]
    url = f"https://api.github.com/repos/{repo}/git/blobs/{sha}"
    request = Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "falcon9-capstone"})
    with urlopen(request, timeout=30) as response:
        blob = json.load(response)
    data = b64decode(blob["content"])
    git_object = b"blob " + str(len(data)).encode("ascii") + bytes(1) + data
    if hashlib.sha1(git_object).hexdigest() != sha:
        raise RuntimeError(f"Git blob checksum mismatch for {filename}")
    if filename == "API_call_spacex_api.json":
        launches = json.loads(data)
        cleaned = [{key: launch[key] for key in launch_fields if key in launch} for launch in launches]
        data = json.dumps(cleaned, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    (ROOT / filename).write_bytes(data)
    print(f"Retrieved {filename} from {repo} ({sha[:12]})")
