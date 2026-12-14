"""Checksum run artifacts for accidental corruption. Checksums do not prove authorship."""

from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile

_FILES = ("spec.yaml", "grade", "verdict", "scorecard.md", "equity_curve.png")
_MANIFEST = "SHA256SUMS"


def _manifest(files: dict[str, bytes]) -> bytes:
    return "".join(f"{sha256(files[name]).hexdigest()}  {name}\n" for name in _FILES).encode()


def export_bundle(run_dir: Path, destination: Path | None = None) -> Path:
    # Only include known artifacts. Leave private notes and local files behind.
    files = {}
    for name in _FILES:
        path = run_dir / name
        if path.is_symlink():
            raise ValueError(f"cannot export a symbolic link: {name}")
        files[name] = path.read_bytes()
    output = destination or run_dir.with_suffix(".zip")
    with ZipFile(output, "x", compression=ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
        archive.writestr(_MANIFEST, _manifest(files))
    return output


def verify_bundle(path: Path) -> bool:
    try:
        with ZipFile(path) as archive:
            if sorted(archive.namelist()) != sorted((*_FILES, _MANIFEST)):
                return False
            if sum(item.file_size for item in archive.infolist()) > 64 * 1024 * 1024:
                return False
            files = {name: archive.read(name) for name in _FILES}
            return archive.read(_MANIFEST) == _manifest(files)
    except (BadZipFile, OSError, RuntimeError, EOFError):
        return False
