# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Unpack the two Sketchfab downloads into sources/ and check them.

Run: uv run scripts/fetch_sources.py <harbin zip> <penghu zip>   (either order)

Download the zips by hand first: sources/README.md has the links, and the checksums that identify
each scan. Nothing is written unless both scans are found.
"""
import hashlib
import io
import logging
import re
import sys
import zipfile
from collections.abc import Iterator
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("fetch_sources")
SOURCES = Path(__file__).resolve().parent.parent / "sources"


class SourceError(Exception):
    """A download is unreadable, or isn't the version this project was built from."""


def stls(archive: Path | io.BytesIO) -> Iterator[bytes]:
    """Every STL in a zip, including those in zips inside it."""
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if name.lower().endswith(".stl"):
                yield z.read(name)
            elif name.lower().endswith(".zip"):
                yield from stls(io.BytesIO(z.read(name)))


def main(paths: list[Path]) -> None:
    wanted = dict(re.findall(r"^([0-9a-f]{64})  (\w+\.stl)$", (SOURCES / "README.md").read_text(), re.MULTILINE))
    assert len(wanted) == 2, f"expected two checksums in sources/README.md, found {wanted}"
    found = {}
    for path in paths:
        try:
            found |= {hashlib.sha256(data).hexdigest(): data for data in stls(path)}
        except (OSError, zipfile.BadZipFile) as e:
            raise SourceError(f"can't unpack {path}: {e}") from e
    if missing := [name for digest, name in wanted.items() if digest not in found]:
        raise SourceError(f"no STL matches the checksum for {', '.join(missing)}. Checksums found: "
                          f"{', '.join(found) or 'none'}\n"
                          "usage: uv run scripts/fetch_sources.py <harbin zip> <penghu zip>")
    for digest, name in wanted.items():
        (SOURCES / name).write_bytes(found[digest])
        log.info("%s: checksum matches, saved %d bytes", name, len(found[digest]))


if __name__ == "__main__":
    try:
        main([Path(a) for a in sys.argv[1:]])
    except SourceError as e:
        sys.exit(str(e))
