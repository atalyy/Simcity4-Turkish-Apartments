"""Install and remove only the manifest-owned Turkish Apartments payload."""
import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from verify import check_set, paths

MANIFEST = ".turkish-apartments.json"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def installed_files(folder):
    result = {}
    for entry in folder.iterdir():
        if entry.name != MANIFEST:
            if not entry.is_file() or entry.is_symlink():
                raise ValueError(f"Unmanaged entry in installation: {entry.name}")
            result[entry.name] = digest(entry)
    return result


def owned(folder):
    if folder.is_symlink() or folder.is_junction():
        raise ValueError("Managed installation folder cannot be a symlink or a junction")
    data = json.loads((folder / MANIFEST).read_text(encoding="utf-8"))
    if data.get("project") != "SC4-Turkish-Apartments" or data.get("files") != installed_files(folder):
        raise ValueError("Installed apartment files were changed. Preserve the edited installation before replacing it.")


def manage(action, out, game, plugins):
    plugins = plugins.resolve()
    parent = plugins / "KaraProduction"
    if parent.is_symlink() or parent.is_junction():
        raise ValueError("KaraProduction must be a regular directory")
    target = parent / "TurkishApartments"
    if action == "uninstall":
        if not target.exists():
            print("Turkish Apartments are not installed.")
            return
        owned(target)
        with TemporaryDirectory(dir=plugins.parent) as temp:
            os.rename(target, Path(temp) / "retired")
        print("Removed the manifest-owned apartment files.")
        return
    if target.exists():
        owned(target)
    check_set(out, game, plugins)
    if action == "scan":
        return
    parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=plugins.parent) as temp:
        staged = Path(temp) / "ready"
        staged.mkdir()
        for file in paths(out):
            dest = staged / file.name
            if dest.exists():
                raise ValueError(f"Duplicate install path {file.name}")
            shutil.copy2(file, dest)
        manifest = {"project":"SC4-Turkish-Apartments", "files":installed_files(staged)}
        (staged / MANIFEST).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        previous = Path(temp) / "previous"
        if target.exists():
            owned(target)
            os.rename(target, previous)
        try:
            os.rename(staged, target)
            owned(target)
        except Exception:
            if not staged.exists() and target.exists():
                os.rename(target, staged)
            if previous.exists():
                os.rename(previous, target)
            raise
    print(f"Installed {len(manifest['files'])} native SimCity 4 files in {target}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["scan", "install", "uninstall"])
    p.add_argument("--package", type=Path, required=True)
    p.add_argument("--game", type=Path, required=True)
    p.add_argument("--plugins", type=Path, required=True)
    args = p.parse_args()
    try:
        manage(args.action, args.package, args.game, args.plugins)
    except (OSError, ValueError) as error:
        p.exit(1, f"{error}\n")
