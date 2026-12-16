"""Install one CPython 3.14 wheel in a fresh venv and exercise its public Python API."""

import argparse
import hashlib
from email.parser import BytesParser
import os
import platform
import subprocess
import sys
import tempfile
import venv
from importlib.machinery import EXTENSION_SUFFIXES
from pathlib import Path
from zipfile import ZipFile


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    if sys.implementation.name != "cpython" or sys.version_info[:2] != (3, 14):
        parser.error("this release requires CPython 3.14")
    wheel = parser.parse_args().wheel.resolve(strict=True)
    if wheel.suffix != ".whl" or "-cp314-cp314-" not in wheel.name:
        parser.error("expected a cp314-cp314 wheel")
    fork = Path(__file__).resolve().parents[1]
    tests = fork / "bindings/python/tests"

    with tempfile.TemporaryDirectory() as temp_dir:
        env = Path(temp_dir).resolve()
        venv.EnvBuilder(with_pip=True).create(env)
        python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        isolated = [python, "-I", "-B"]
        subprocess.run(
            [*isolated, "-m", "pip", "install", "--no-index", "--no-deps", wheel],
            check=True,
            cwd=env,
        )
        subprocess.run([*isolated, "-m", "pip", "check"], check=True, cwd=env)
        installed_path = subprocess.check_output(
            [*isolated, "-c", "from jam_explorer_jam_client import _native; print(_native.__file__)"],
            text=True,
            cwd=env,
        ).strip()
        extension = Path(installed_path).resolve(strict=True)
        if not extension.is_relative_to(env) or not extension.name.endswith(tuple(EXTENSION_SUFFIXES)):
            raise RuntimeError(f"Expected a native extension inside the fresh environment, found {extension}")
        with ZipFile(wheel) as archive:
            metadata_file, = (n for n in archive.namelist() if n.endswith(".dist-info/METADATA"))
            wheel_file, = (n for n in archive.namelist() if n.endswith(".dist-info/WHEEL"))
            metadata = BytesParser().parsebytes(archive.read(metadata_file))
            tags = BytesParser().parsebytes(archive.read(wheel_file)).get_all("Tag", [])
            if metadata["Requires-Python"] != "==3.14.*":
                raise RuntimeError("The package must require CPython 3.14")
            if not tags or any(not tag.startswith("cp314-cp314-") for tag in tags):
                raise RuntimeError(f"Unexpected platform wheel tags: {tags}")
            if archive.read(f"jam_explorer_jam_client/{extension.name}") != extension.read_bytes():
                raise RuntimeError("Installed native extension differs from the wheel")
            license_member, = (name for name in archive.namelist() if name.endswith(".dist-info/licenses/LICENSE"))
            if archive.read(license_member) != (fork / "LICENSE").read_bytes():
                raise RuntimeError("Packaged license differs from the fork license")
        subprocess.run(
            [*isolated, "-m", "unittest", "discover", "-s", tests, "-v"],
            check=True,
            cwd=env,
        )

    with wheel.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    print(f"Verified {wheel.name} (SHA-256 {digest}) with {sys.implementation.name} {platform.python_version()}")


if __name__ == "__main__":
    main()
