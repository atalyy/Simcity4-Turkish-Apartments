"""Produce the verified V0.2 pack with the Yıldız pilot and V0.1 companions."""
import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from dbpf import open_package
from ids import S3D, YILDIZ
from verify import check_set, paths


def release(root, output, game, active):
    model_count, lot_count = check_set(output, game, active)
    if (model_count, lot_count) != (15, 18):
        raise ValueError("The complete pack requires fifteen models and eighteen growable lots")
    with open_package(output / f"{YILDIZ}.SC4Model") as pilot:
        if sum(key[0] == S3D for key in pilot.entries) != 20:
            raise ValueError("V0.2 requires the new twenty-view Yıldız BAT")
    assets = {f"Plugins/KaraProduction/TurkishApartments/{file.name}":file for file in paths(output)}
    documents = {name:root/name for name in (
        "README.md", "LICENSE", "THIRD_PARTY_NOTICES.md", "TEST_GUIDE.md", "TEST_REPORT.md",
        "CHANGELOG.md", "ROADMAP.md", "docs/PIPELINE.md",
    )}
    previews = {f"assets/previews/{name}":root/"assets/previews"/name for name in (
        "gallery.png", "04-yildiz-before-after.png", "04-yildiz-native-zooms.png", "04-yildiz-night-zooms.png",
        "04-yildiz-facade-conditions.png",
        "04-yildiz-lot-study.png", "04-yildiz-v020-v021.png",
    )}
    installer = {name:root/name for name in (
        "install.ps1", "uninstall.ps1", "scripts/environment.ps1", "scripts/manage.py",
        "scripts/dbpf.py", "scripts/verify.py", "scripts/ids.py", "scripts/exemplar.py",
    )}
    files = assets | documents | previews | installer
    folder = root / "releases"
    folder.mkdir(exist_ok=True)
    name = "SC4-Turkish-Apartments-v0.3.0-pilot.zip"
    staged = folder / (name + ".part")
    with ZipFile(staged, "w", ZIP_DEFLATED, compresslevel=3) as archive:
        for artifact, file in sorted(files.items()):
            archive.write(file, artifact)
    with ZipFile(staged) as archive:
        if set(archive.namelist()) != set(files) or archive.testzip():
            raise ValueError("Release ZIP failed archive verification")
        for artifact, file in files.items():
            if sha256(archive.read(artifact)).digest() != sha256(file.read_bytes()).digest():
                raise ValueError(f"Release entry differs from original build: {artifact}")
    final = staged.replace(folder / name)
    digest = sha256(final.read_bytes()).hexdigest()
    (folder / (name + ".sha256")).write_text(f"{digest}  {name}\n", encoding="ascii")
    print(f"{final.name} · {len(assets)} native files · SHA-256 {digest}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, required=True)
    cli.add_argument("--package", type=Path)
    cli.add_argument("--game", type=Path, required=True)
    cli.add_argument("--plugins", type=Path, required=True)
    args = cli.parse_args()
    release(args.root, args.package or args.root/"plugins", args.game, args.plugins)
