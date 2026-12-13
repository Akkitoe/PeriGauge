"""Build the native multi-resolution shortcut icon with no build dependencies."""

import struct
from pathlib import Path


def tile(size):
    # ICO bitmap rows are bottom-up. Supersample the three diagonal cells.
    pixels = bytearray()
    for row in reversed(range(size)):
        for col in range(size):
            hits = 0
            for sy in range(4):
                y = (row + (sy + 0.5) / 4) / size
                for sx in range(4):
                    x = (col + (sx + 0.5) / 4) / size
                    u = (x - 0.13 - 0.067 * (0.5 - y)) / 0.26
                    if 0 <= u < 3 and (t := u % 1) < 0.86 and 0.29 <= y + 0.13 * t <= 0.84:
                        hits += 1
            pixels.extend((0, round(255 * (16 - hits) / 16), round(207 * (16 - hits) / 16), 255))
    header = struct.pack("<IIIHHIIIIII", 40, size, size * 2, 1, 32, 0, len(pixels), 0, 0, 0, 0)
    return header + pixels + bytes(4 * ((size + 31) // 32) * size)


def build():
    sizes = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)
    directory = bytearray(struct.pack("<HHH", 0, 1, len(sizes)))
    data = bytearray()
    for size in sizes:
        page = tile(size)
        offset = 6 + len(sizes) * 16 + len(data)
        directory.extend(
            struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(page), offset)
        )
        data.extend(page)
    target = Path(__file__).resolve().parents[1] / "perigauge" / "perigauge.ico"
    target.write_bytes(directory + data)


if __name__ == "__main__":
    build()
