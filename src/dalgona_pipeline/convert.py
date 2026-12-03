"""Photo -> PNG conversion. Host-side, light dependencies only (Pillow, optional pillow-heif)."""
from pathlib import Path
from PIL import Image, ImageOps


def png_path(path, role):
    """PNG used by the pipeline for a configured photo: the file itself if PNG, else <folder>/<role>.png."""
    path = Path(path)
    return path if path.suffix.lower() == '.png' else path.with_name(f'{role}.png')


def convert_to_png(path, role):
    """Always work from PNG: convert HEIC/JPEG (EXIF orientation applied) next to the original.

    Runs on the host (needs pillow-heif for HEIC). Skips when the PNG is newer than the original.
    Returns the PNG path.
    """
    path = Path(path); out = png_path(path, role)
    if out == path:
        return out
    if out.exists() and out.stat().st_mtime >= path.stat().st_mtime:
        return out
    if path.suffix.lower() in {'.heic', '.heif'}:
        try:
            import pillow_heif
        except ImportError as exc:
            raise RuntimeError('HEIC needs pillow-heif: run with ~/zedenv/bin/python or pip install pillow-heif') from exc
        pillow_heif.register_heif_opener()
    with Image.open(path) as source:
        ImageOps.exif_transpose(source).convert('RGB').save(out, format='PNG')
    return out
