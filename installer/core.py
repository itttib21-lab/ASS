"""Windows installation helpers. No elevation, process injection or game-file patching."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import urllib.request
import zipfile

RELEASE_API = "https://api.github.com/repos/itttib21-lab/ASS/releases/latest"
MAX_DOWNLOAD = 150 * 1024 * 1024


def download(url):
    if not url.startswith("https://"):
        raise ValueError("Only HTTPS downloads are allowed")
    request = urllib.request.Request(url, headers={"User-Agent": "ASS-HostPanel-Installer"})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read(MAX_DOWNLOAD + 1)
    if len(data) > MAX_DOWNLOAD:
        raise ValueError("Download is too large")
    return data


def find_games(roots):
    libraries = set(Path(p) for p in roots)
    for root in list(libraries):
        vdf = root / "steamapps/libraryfolders.vdf"
        if vdf.exists():
            for value in re.findall(r'"path"\s+"([^"]+)"', vdf.read_text(errors="replace")):
                libraries.add(Path(value.replace("\\\\", "\\")))
    found = set()
    for root in libraries:
        for manifest in (root / "steamapps").glob("appmanifest_*.acf"):
            text = manifest.read_text(errors="replace")
            name = re.search(r'"name"\s+"([^"]+)"', text)
            directory = re.search(r'"installdir"\s+"([^"]+)"', text)
            if name and directory and "airport security sucks" in name[1].lower():
                candidate = root / "steamapps/common" / directory[1]
                if valid_game(candidate):
                    found.add(candidate)
    return sorted(found)


def valid_game(path):
    path = Path(path)
    return (path / "GameAssembly.dll").is_file() and any(path.glob("*_Data")) and any(path.glob("*.exe"))


def unpack(data, target, allowed=None):
    target = Path(target).resolve()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if sum(i.file_size for i in archive.infolist()) > 500 * 1024 * 1024:
            raise ValueError("Archive expands beyond size limit")
        entries = []
        for info in archive.infolist():
            name = info.filename.replace("\\", "/")
            parts = name.split("/")
            if name.startswith("/") or any(p in ("..", ".") or ":" in p for p in parts):
                raise ValueError("Unsafe archive path")
            dest = (target / name).resolve()
            if not dest.is_relative_to(target):
                raise ValueError("Archive escapes target folder")
            if allowed and not allowed(name):
                raise ValueError("Unexpected file in mod archive: " + name)
            entries.append((info, dest))
        for info, dest in entries:
            if info.is_dir():
                continue
            if dest.exists():
                raise FileExistsError(f"Refusing to overwrite {dest}. Remove the old mod manually first.")
        for info, dest in entries:
            if not info.is_dir():
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(archive.read(info))


def install_mod(game):
    if not valid_game(game):
        raise ValueError("Not a Unity IL2CPP game folder")
    if not (Path(game) / "BepInEx/interop/Mirror.dll").exists():
        raise ValueError("First install BepInEx 6 IL2CPP x64 and run the game once. See README.")
    release = json.loads(download(RELEASE_API))
    assets = {a["name"]: a for a in release["assets"]}
    asset = assets.get("HostPanel.zip")
    if not asset:
        raise ValueError("No compiled HostPanel.zip in the latest release. The author must build and publish it first.")
    digest = asset.get("digest", "")
    if not digest.startswith("sha256:"):
        raise ValueError("GitHub asset has no SHA-256 digest")
    data = download(asset["browser_download_url"])
    if hashlib.sha256(data).hexdigest() != digest[7:]:
        raise ValueError("Download checksum mismatch")
    unpack(data, game, lambda n: n == "BepInEx/plugins/ASSHostPanel/HostPanel.dll")


def install_loader(game):
    if not valid_game(game):
        raise ValueError("Not a Unity IL2CPP game folder")
    if (Path(game) / "BepInEx").exists() or (Path(game) / "winhttp.dll").exists():
        raise ValueError("A loader already exists. It will not be overwritten.")
    releases = json.loads(download("https://api.github.com/repos/BepInEx/BepInEx/releases?per_page=30"))
    asset = next((a for r in releases if not r["draft"] for a in r["assets"]
                  if a["name"].startswith("BepInEx-Unity.IL2CPP-win-x64-6.") and a["name"].endswith(".zip")), None)
    if not asset:
        raise ValueError("No official BepInEx 6 IL2CPP x64 release found. See README for manual installation.")
    digest = asset.get("digest", "")
    if not digest.startswith("sha256:"):
        raise ValueError("Loader asset has no SHA-256 digest; refusing unverified installation")
    data = download(asset["browser_download_url"])
    if hashlib.sha256(data).hexdigest() != digest[7:]:
        raise ValueError("Loader checksum mismatch")
    unpack(data, game)
