"""Genera soul.png y soul.ico multi-resolución usando solo librería estándar."""
import math
import struct
import zlib
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def _encode_png(size: int, rgba: bytearray) -> bytes:
    raw = bytearray()
    stride = size * 4
    for y in range(size):
        raw.append(0)
        raw.extend(rgba[y * stride : (y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw), 9)
    return b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", idat) + _png_chunk(b"IEND", b"")


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * max(0.0, min(1.0, t))


def _render_icon(size: int) -> bytes:
    buf = bytearray(size * size * 4)
    cx = (size - 1) / 2.0
    cy = (size - 1) / 2.0
    r_outer = size * 0.46
    r_ring_in = size * 0.39

    for y in range(size):
        for x in range(size):
            nx = (x - cx) / (size * 0.5)
            ny = (y - cy) / (size * 0.5)
            dist = math.hypot(x - cx, y - cy)

            # Fondo circular con borde suave
            alpha_bg = max(0.0, min(1.0, r_outer + 0.8 - dist))
            if alpha_bg <= 0.0:
                continue

            # Gradiente de fondo oscuro (#0F172A -> #1E1B4B)
            t_bg = (x + y) / (2.0 * max(1, size - 1))
            r = _lerp(15, 30, t_bg)
            g = _lerp(23, 27, t_bg)
            b = _lerp(42, 75, t_bg)

            # Anillo brillante (#38BDF8 -> #A855F7)
            if dist >= r_ring_in:
                ring_alpha = min(alpha_bg, max(0.0, min(1.0, dist - r_ring_in + 0.8)))
                rr = _lerp(56, 168, t_bg)
                rg = _lerp(189, 85, t_bg)
                rb = _lerp(248, 247, t_bg)
                r = _lerp(r, rr, ring_alpha)
                g = _lerp(g, rg, ring_alpha)
                b = _lerp(b, rb, ring_alpha)

            # Silueta de micrófono blanco en el centro
            mic_capsule = (abs(nx) <= 0.14 and -0.26 <= ny <= 0.08) and (
                (-0.14 <= ny <= -0.04) or math.hypot(nx, ny + 0.14) <= 0.14 or math.hypot(nx, ny - 0.04) <= 0.14
            )
            # Arco inferior del micrófono
            arc_r = math.hypot(nx, ny - 0.04)
            mic_arc = (0.22 <= arc_r <= 0.28) and (ny >= 0.04)
            # Pie del micrófono
            mic_stem = (abs(nx) <= 0.035 and 0.26 <= ny <= 0.40)
            mic_base = (abs(nx) <= 0.16 and 0.38 <= ny <= 0.43)

            if mic_capsule or mic_arc or mic_stem or mic_base:
                r, g, b = 248.0, 250.0, 252.0

            idx = (y * size + x) * 4
            buf[idx] = int(r)
            buf[idx + 1] = int(g)
            buf[idx + 2] = int(b)
            buf[idx + 3] = int(alpha_bg * 255)

    return _encode_png(size, buf)


def generar() -> None:
    sizes = [16, 32, 48, 64, 128, 256]
    pngs = [_render_icon(s) for s in sizes]

    (BASE_DIR / "soul.png").write_bytes(pngs[4])  # 128x128 para la app

    # Formato ICO con PNGs embebidos (compatible con Windows Vista/10/11 y PyInstaller)
    header = struct.pack("<HHH", 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    entries = bytearray()
    for s, data in zip(sizes, pngs):
        dim = 0 if s == 256 else s
        entries.extend(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset))
        offset += len(data)

    (BASE_DIR / "soul.ico").write_bytes(header + bytes(entries) + b"".join(pngs))
    print("Generados soul.png y soul.ico")


if __name__ == "__main__":
    generar()
