"""Capture a specific X11 application window without including other desktop apps."""
import os
from pathlib import Path
import re
import struct
import subprocess
from PIL import Image


def capture_window(title_pattern, destination):
    listing = subprocess.check_output(['xwininfo', '-root', '-tree'], text=True)
    candidates = []
    for line in listing.splitlines():
        if not re.search(title_pattern, line, re.I):
            continue
        match = re.search(r'(0x[0-9a-f]+).*?\s(\d+)x(\d+)[+-]', line)
        if match:
            wid, width, height = match.groups()
            if int(width) >= 640 and int(height) >= 400:
                # Prefer the app client over its window-manager frame.
                candidates.append(('mutter-x11-frames' not in line, int(width)*int(height), wid))
    if not candidates:
        raise RuntimeError(f'No visible application window matching {title_pattern!r} on {os.environ.get("DISPLAY")}')
    wid = max(candidates)[2]
    raw = subprocess.check_output(['xwd', '-silent', '-id', wid])
    header = struct.unpack('>25I', raw[:100])
    if header[1] != 7 or header[2] != 2 or header[11] not in (24, 32):
        raise RuntimeError(f'Unsupported XWD format: {header}')
    if header[14:17] != (0xff0000, 0xff00, 0xff) or header[7] != 0:
        raise RuntimeError('Unsupported screenshot channel masks/byte order')
    pixels = raw[header[0] + header[19]*12:]
    image = Image.frombytes('RGB', (header[4], header[5]), pixels, 'raw',
                            'BGRX' if header[11] == 32 else 'BGR', header[12], 1)
    image.save(Path(destination))
    return {'window_id': wid, 'width': image.width, 'height': image.height,
            'file': str(destination), 'method': 'X11 application-window capture'}
