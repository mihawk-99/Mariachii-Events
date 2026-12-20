#!/usr/bin/env python3
"""Check, sign or stage the static Mariachii Events feed. Never publishes anything."""
import argparse
import hashlib
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FEED = ROOT / "docs" / "v1"
MANIFEST = FEED / "manifest.txt"
FRIENDS = ("arksama", "bushigan", "akex", "newrival", "kenshin", "blackbear",
           "hyndrid", "bestpig", "lestat", "vampinity", "heyde", "thenextbigthing",
           "softstar", "guppy", "byte_down")
FILES = (*FRIENDS, "christmas")


def load():
    calendar = json.loads((ROOT / "calendar.json").read_text("utf-8"))
    revision = calendar["revision"]
    if type(revision) is not int or not 1 <= revision <= 2**31 - 1:
        raise ValueError("Use a positive revision up to 2147483647.")
    days = []
    for name in ("christmas_start", "christmas_end"):
        day = datetime.strptime("2001-" + calendar[name], "%Y-%m-%d")
        days.append(day.strftime("%m%d"))
    lines = ["Mariachii-Events/1", f"revision={revision}", "christmas=" + "-".join(days)]
    assets = {}
    for name in FILES:
        path = FEED / (name + ".png")
        if path.is_symlink() or not 0 < path.stat().st_size <= 5 * 1024 * 1024:
            raise ValueError(f"Invalid file or size for {name}.")
        with Image.open(path) as image:
            if image.format != "PNG" or getattr(image, "is_animated", False):
                raise ValueError("Only still PNG images are supported.")
            w, h = image.size
            if not (w == h and 128 <= w <= 1536 if name in FRIENDS else (w, h) == (1536, 1024)):
                raise ValueError(f"Wrong dimensions for {name}.")
            image.verify()
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        assets[digest + ".png"] = data
        lines.append(f"{name}.png={digest}")
    return ("\n".join(lines) + "\n").encode("ascii"), assets


def replace(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
        tmp = Path(f.name)
    try:
        tmp.chmod(0o644)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sign", action="store_true", help="sign a new revision with the local private key")
    parser.add_argument("--key", type=Path, default=Path.home() / ".config/mariachii-events/signing.pem")
    parser.add_argument("--stage", type=Path, help="stage an offline copy under this data root's events/ directory")
    args = parser.parse_args()
    payload, assets = load()
    public = serialization.load_pem_public_key((ROOT / "public.pem").read_bytes())
    algorithm = ec.ECDSA(hashes.SHA256())
    if args.sign:
        if MANIFEST.exists():
            old = MANIFEST.read_bytes().splitlines()
            if int(payload.splitlines()[1].split(b"=")[1]) <= int(old[1].split(b"=")[1]):
                parser.error("Increment calendar.json revision before signing an update.")
        private = serialization.load_pem_private_key(args.key.read_bytes(), password=None)
        signature = private.sign(payload, algorithm)
        public.verify(signature, payload, algorithm)
        replace(MANIFEST, payload + b"signature=" + signature.hex().encode("ascii") + b"\n")
    signed = MANIFEST.read_bytes()
    prefix = payload + b"signature="
    if not signed.startswith(prefix) or not signed.endswith(b"\n"):
        parser.error("Assets or calendar differ from the signed manifest.")
    signature = bytes.fromhex(signed[len(prefix):-1].decode("ascii"))
    if prefix + signature.hex().encode("ascii") + b"\n" != signed:
        parser.error("Noncanonical signature.")
    public.verify(signature, payload, algorithm)
    expected = {"v1/manifest.txt", ".nojekyll"} | {f"v1/{name}.png" for name in FILES}
    docs = ROOT / "docs"
    if any(p.is_symlink() for p in docs.rglob("*")) or {
        p.relative_to(docs).as_posix() for p in docs.rglob("*") if p.is_file()
    } != expected:
        parser.error("Unexpected public files. Inspect docs/ before distribution.")
    print(payload.decode("ascii").rstrip(), "\nSignature verified.")
    if args.stage:
        root = args.stage.resolve() / "events"
        if root.is_symlink() or root.is_relative_to(docs):
            parser.error("Choose a data root outside the public feed.")
        root.mkdir(parents=True, exist_ok=True)
        target = root / MANIFEST.name
        if target.is_symlink():
            parser.error("Unexpected manifest link.")
        if target.exists() and int(target.read_bytes().splitlines()[1].split(b"=")[1]) > int(
                payload.splitlines()[1].split(b"=")[1]):
            parser.error("Refusing to replace a newer event pack.")
        for name, data in assets.items():
            replace(root / name, data)
        replace(target, signed)
        print(f"Offline pack ready at {root}")


if __name__ == "__main__":
    main()
