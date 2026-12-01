"""Download only the pinned waveform archive and its README; verify before use."""

import argparse
import hashlib
import json
from pathlib import Path
import time
import urllib.error
import urllib.request

SOURCE = Path(__file__).with_name("source.json")


def hashes(path):
    md5 = hashlib.md5(usedforsecurity=False)
    sha256 = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            md5.update(chunk)
            sha256.update(chunk)
    return {"md5": md5.hexdigest(), "sha256": sha256.hexdigest()}


def verify(path, expected):
    digest = hashes(path)
    if Path(path).stat().st_size != expected["size_bytes"] or digest["md5"] != expected["md5"]:
        raise ValueError(f"Pinned size/checksum mismatch for {expected['name']}")
    return digest


def download_one(spec, directory):
    target = directory / spec["name"]
    if target.exists():
        return verify(target, spec)
    partial = target.with_suffix(target.suffix + ".partial")
    for attempt in range(3):
        try:
            request = urllib.request.Request(spec["url"], headers={"User-Agent": "Preambl-data-audit/1.0"})
            with urllib.request.urlopen(request, timeout=60) as reply, partial.open("wb") as stream:
                while chunk := reply.read(1024 * 1024):
                    stream.write(chunk)
            digest = verify(partial, spec)
            partial.replace(target)
            return digest
        except (OSError, urllib.error.URLError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError("Unreachable download state")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data/raw/pulse/zenodo-16730902"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    results = []
    for spec in source["files"]:
        print(f"Downloading/verifying {spec['name']}", flush=True)
        digest = download_one(spec, args.output)
        results.append({**spec, **digest})
    manifest = {**source, "files": results}
    (args.output / "download-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(results)} files. No pretrained model/result archives downloaded.")


if __name__ == "__main__":
    main()
