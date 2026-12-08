from __future__ import annotations

import base64
from typing import Any

from .segments import parse_color

MAX_LED_COLORS = 77  # 1-byte record length: 23 + 3*N <= 255
MAX_LED_SPAN = 255
DEFAULT_ACTIVATION_CODE = 12402  # Festival · Easter; proven type-2 carrier
DEFAULT_TRAILER = bytes(7)  # 00000000000000 = static (Easter's 1000fc... trailer flashes)
RGBIC_SCENE_TYPE = 2


def build_led_layer(
    colors: list[str | None],
    *,
    span: int = 0,
    pattern: int = 1,
    speed: int = 0,
    mode: int = 0,
    direction: int = 1,
) -> bytes:
    """Build one type-2 RGBIC layer record (without the outer length byte).

    ``span = 0`` tells the firmware to render across the entire LED string.
    With ``pattern = 1`` and ``speed = 0``, each palette entry maps to one
    individual LED and repeats across the string.
    """
    if not 1 <= len(colors) <= MAX_LED_COLORS:
        raise ValueError(f"Between 1 and {MAX_LED_COLORS} LED colors are supported")
    for name, value in (
        ("span", span),
        ("pattern", pattern),
        ("speed", speed),
        ("mode", mode),
        ("direction", direction),
    ):
        if not 0 <= int(value) <= 255:
            raise ValueError(f"{name} must be between 0 and 255")

    triples = b"".join(bytes(parse_color(color)) for color in colors)
    header = bytes(
        [
            int(span),  # 0: LED span (0 = full string)
            int(mode),  # 1: animation mode
            0x00,  # 2: unknown
            int(direction),  # 3: direction
            0x02,  # 4: layer type
            0x01,  # 5: brightness block count
            0xFF,  # 6: brightness max
            0xFF,  # 7: brightness min
            0x00,  # 8: brightness kind (0 = constant)
            0x00,  # 9: brightness rate
            0x14,  # 10: brightness block tail
            0x14,  # 11: brightness block tail
            int(pattern),  # 12: pattern (1 = discrete per-LED cycling)
            int(speed),  # 13: speed (0 = static)
            0x14,  # 14: spacing
            len(colors),  # 15: color count
        ]
    )
    return header + triples + DEFAULT_TRAILER


def led_param(
    colors: list[str | None],
    *,
    span: int = 0,
    pattern: int = 1,
    speed: int = 0,
) -> str:
    """Encode a single-layer per-LED pattern as a base64 ``scenceParam``."""
    record = build_led_layer(colors, span=span, pattern=pattern, speed=speed)
    payload = bytes([1, len(record)]) + record
    return base64.b64encode(payload).decode()


def led_scene(
    colors: list[str | None],
    *,
    span: int = 0,
    pattern: int = 1,
    speed: int = 0,
    code: int = DEFAULT_ACTIVATION_CODE,
) -> dict[str, Any]:
    """Build a scene dict ready for ``scene_library.send_scene()``."""
    return {
        "code": int(code),
        "param": led_param(colors, span=span, pattern=pattern, speed=speed),
        "type": RGBIC_SCENE_TYPE,
    }
