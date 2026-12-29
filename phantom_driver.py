"""
Standalone Windows HID driver for the EvoFox Phantom Air (Instant A825).
Targets VID 0x30FA, PID 0x1440 on Interface 1, Usage Page 0xFF01.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
import hid

VID = 0x30FA
PID = 0x1440
REPORT_ID = 0x07
REPORT_LEN = 8

SUPPORTED_DPI = (
    200, 400, 600, 800, 1000, 1200, 1400, 1600, 1800, 2000,
    2400, 3200, 4000, 4800, 5600, 6400, 7200, 8000, 8800,
    9600, 10400, 11200, 12800,
)
CUSTOM_DPI_CHOICES = SUPPORTED_DPI[:15]  # Unambiguous values: 200–5600 DPI
FACTORY_PRESETS = (600, 1200, 2400, 4800, 7200, 12800)

POLLING_TO_DIV = {125: 7, 250: 3, 500: 1, 1000: 0}
DIV_TO_POLLING = {v: k for k, v in POLLING_TO_DIV.items()}

LIGHTING_MODES: dict[str, tuple[int, bool]] = {
    "Off":               (0x0A, True),
    "DPI Static":        (0x0A, False),
    "DPI Breathing":     (0x08, False),
    "Single Breathing":  (0x08, True),
    "Cycle Breathing":   (0x01, False),
    "Flowing Water":     (0x03, False),
    "Mono Water":        (0x03, True),
    "Comet":             (0x04, True),
    "Neon":              (0x06, False),
    "Ambilight":         (0x07, False),
    "Cycle Color":       (0x09, False),
    "Flicker":           (0xB8, True),
    "Star Trek":         (0xB9, True),
    "Ripple / Reactive": (0xBA, True),
    "Enraptured":        (0xBB, True),
}

DEFAULT_BUTTONS = bytes((0x21, 0x22, 0x23, 0x24, 0x25, 0x26))

# Register order at 0x0008: [Left, Wheel/Middle, Right, Back, Forward, DPI]
BUTTON_LABELS = (
    "Left Button",
    "Wheel Click (Middle)",
    "Right Button",
    "Back (Side)",
    "Forward (Side)",
    "DPI Button",
)

BUTTON_ACTIONS: dict[str, int] = {
    "Left Click":       0x21,
    "Middle Click":     0x22,
    "Right Click":      0x23,
    "Back":             0x24,
    "Forward":          0x25,
    "DPI Up (Cycle)":   0x26,
    "DPI Down (Cycle)": 0x2C,
    "Next Profile":     0x2D,
    "Next Lighting":    0x35,
    "Double Click":     0x28,
    "Rapid Fire":       0x29,
    "Disabled":         0x3F,
}
CODE_TO_ACTION = {code: label for label, code in BUTTON_ACTIONS.items()}


def _inv_nibble(channel: int) -> int:
    """Invert a 0–255 RGB channel into a 4-bit hardware nibble (0x0F..0x00)."""
    return 0x0F - (max(0, min(255, channel)) // 16)


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """Convert a #RRGGBB hex string to an (R, G, B) integer tuple."""
    c = hex_color.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def _dpi_to_code(dpi: int) -> int:
    """Encode a supported DPI value into the A825 4-bit scale nibble (skips 9)."""
    idx = SUPPORTED_DPI.index(dpi)
    return (idx + 1 + int(idx >= 8)) & 0x0F


def _code_to_dpi(code: int, slot_index: int = 0) -> int:
    """Decode a 4-bit scale nibble, preserving factory high-DPI defaults for slots 4 and 5."""
    if slot_index == 4 and code == _dpi_to_code(7200):
        return 7200
    if slot_index == 5 and code == _dpi_to_code(12800):
        return 12800
    for idx, val in enumerate(SUPPORTED_DPI):
        if ((idx + 1 + int(idx >= 8)) & 0x0F) == code:
            return val
    return 800


def _mem_pkt(op: int, addr: int, offset: int = 0, val: int = 0, last: int = 0) -> bytes:
    """Build an 8-byte command 0x18 memory transaction packet."""
    return bytes((REPORT_ID, 0x18, op, offset, addr & 0xFF, (addr >> 8) & 0xFF, val, last))


class PhantomAirDriver:
    """Windows hidapi transport and protocol encoder for the EvoFox Phantom Air."""

    def __init__(self, backup_path: Path = Path("backup_original.json")):
        self.backup_path = backup_path
        matches = [
            d for d in hid.enumerate(VID, PID)
            if d.get("usage_page") == 0xFF01 and d.get("interface_number") == 1
        ]
        if not matches:
            raise RuntimeError("EvoFox Phantom Air (0x30FA:0x1440, 0xFF01) not found.")
        self.dev = hid.device()
        self.dev.open_path(matches[0]["path"])

    def close(self) -> None:
        self.dev.close()

    def __enter__(self) -> "PhantomAirDriver":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _send(self, packet: bytes) -> None:
        if len(packet) != REPORT_LEN or packet[0] != REPORT_ID:
            raise ValueError(f"Malformed 8-byte report: {packet.hex(' ')}")
        if self.dev.send_feature_report(packet) < 0:
            raise RuntimeError(f"HID write failed: {self.dev.error()}")

    def _read_report(self) -> bytes:
        data = bytes(self.dev.get_feature_report(REPORT_ID, REPORT_LEN + 1))
        if len(data) < 2 or data[0] != REPORT_ID:
            raise RuntimeError(f"Unexpected HID read: {data.hex(' ')}")
        return data[:REPORT_LEN]

    def read_memory(self, address: int, length: int = 8) -> bytes:
        """Read a persistent memory block without modifying onboard contents."""
        last = length - 1
        for i in range(length):
            self._send(_mem_pkt(0x03, address, i, 0, last))
            time.sleep(0.002)
        self._send(_mem_pkt(0x00, address))
        time.sleep(0.002)

        out = bytearray()
        try:
            for i in range(length):
                self._send(_mem_pkt(0x05, address, i, 0, last))
                time.sleep(0.002)
                out.append(self._read_report()[1])
            time.sleep(0.002)
            self._send(_mem_pkt(0x09, address, 0, 0, last))
            time.sleep(0.002)
        finally:
            self._send(_mem_pkt(0x00, address))
        return bytes(out)

    def write_memory(self, address: int, data: bytes, verify: bool = True) -> None:
        """Write a persistent memory block and verify it with a fresh read."""
        last = len(data) - 1
        for i, val in enumerate(data):
            self._send(_mem_pkt(0x03, address, i, val, last))
            time.sleep(0.002)
        self._send(_mem_pkt(0x09, address, 0, 0, last))
        time.sleep(0.002)
        self._send(_mem_pkt(0x00, address))
        time.sleep(0.002)

        if verify:
            check = self.read_memory(address, len(data))
            if check != data:
                raise RuntimeError(
                    f"Verify failed at 0x{address:04X}: wrote {data.hex()}, read {check.hex()}"
                )

    def finalize(self) -> None:
        """Commit pending memory writes to the active firmware runtime."""
        self._send(_mem_pkt(0x10, 0x0000))
        time.sleep(0.002)
        self._send(_mem_pkt(0x00, 0x0000))
        time.sleep(0.002)
        self._send(bytes((REPORT_ID, 0x20, 0, 0, 0, 0, 0, 0)))

    def read_state(self) -> dict:
        """Read onboard memory blocks, create a one-time backup, and decode state."""
        blocks = {addr: self.read_memory(addr, 8) for addr in (0x0008, 0x0010, 0x0018, 0x0020, 0x0028)}
        state_blk = blocks[0x0018]
        if state_blk[1] == 0x00:
            raise RuntimeError("Mouse returned an empty state block; wait a second and retry.")

        if not self.backup_path.exists():
            self.backup_path.write_text(
                json.dumps({f"0x{a:04X}": b.hex() for a, b in blocks.items()}, indent=2),
                encoding="utf-8",
            )

        dpi_blk = blocks[0x0010]
        nibbles = [
            dpi_blk[5] >> 4, dpi_blk[5] & 0x0F,
            dpi_blk[6] >> 4, dpi_blk[6] & 0x0F,
            dpi_blk[7] >> 4, dpi_blk[7] & 0x0F,
        ]
        decoded = [_code_to_dpi(n, i) for i, n in enumerate(nibbles)]
        mask = state_blk[1]
        hw_active = state_blk[0] - 0x18 if 0x18 <= state_blk[0] <= 0x1D else 0
        polling = DIV_TO_POLLING.get(state_blk[6], 1000)

        # Detect if slot 6 holds a custom DPI instead of factory 12800
        has_custom = decoded[5] != FACTORY_PRESETS[5]
        custom_dpi = decoded[5] if has_custom else 800
        enabled_7 = [bool(mask & (1 << i)) for i in range(6)] + [has_custom]
        active_7 = 6 if (has_custom and hw_active == 5) else hw_active

        btn_blk = blocks[0x0008]
        buttons = [CODE_TO_ACTION.get(btn_blk[i], "Disabled") for i in range(6)]

        return {
            "blocks": blocks,
            "enabled": enabled_7,
            "active_stage": active_7,
            "custom_dpi": custom_dpi,
            "polling_rate": polling,
            "buttons": buttons,
        }

    def set_lighting(
        self,
        mode_name: str,
        hex_color: str = "#00f0ff",
        brightness: int = 7,
        speed: int = 3,
        direction: int = 0,
    ) -> None:
        """Apply volatile RGB lighting mode/color immediately (resets on USB replug)."""
        mode_byte, uses_color = LIGHTING_MODES[mode_name]
        is_off = mode_name == "Off"
        color = "#000000" if is_off else hex_color
        r, g, b = _hex_to_rgb(color)

        if uses_color:
            rn, gn, bn = _inv_nibble(r), _inv_nibble(g), _inv_nibble(b)
            for slot in range(6):
                zone = slot * 2
                self._send(bytes((REPORT_ID, 0x14, (zone << 4) | gn, (rn << 4) | bn, 0, 0, 0, 0)))

        bright_val = 0 if is_off else max(0, min(7, brightness))
        spd_val = max(0, min(5, speed))
        dir_zone = ((direction & 1) << 4) | 0x0B
        inv_bright = 0x0F - bright_val

        pkt = bytes((
            REPORT_ID, 0x13, 0xFF,
            ((mode_byte << 4) & 0xF0) | spd_val,
            dir_zone,
            inv_bright,
            mode_byte & 0xF0,
            0x00,
        ))
        self._send(pkt)

    def apply_performance(
        self,
        enabled_7: list[bool],
        active_stage: int,
        custom_dpi: int,
        polling_rate: int,
    ) -> None:
        """
        Keep Stages 1–6 fixed on factory presets (600..12800).
        If Stage 7 (index 6) is active or enabled, map custom_dpi onto slot 6.
        """
        if not any(enabled_7):
            raise ValueError("Keep at least one DPI stage enabled.")

        use_stage_7 = (active_stage == 6) or enabled_7[6]
        hw_dpis = list(FACTORY_PRESETS)
        hw_enabled = list(enabled_7[:6])

        if use_stage_7:
            hw_dpis[5] = custom_dpi
            hw_enabled[5] = True

        hw_active = 5 if active_stage == 6 else active_stage
        if not hw_enabled[hw_active]:
            hw_enabled[hw_active] = True

        live_10 = bytearray(self.read_memory(0x0010, 8))
        live_18 = bytearray(self.read_memory(0x0018, 8))

        codes = [_dpi_to_code(v) for v in hw_dpis]
        live_10[5] = (codes[0] << 4) | codes[1]
        live_10[6] = (codes[2] << 4) | codes[3]
        live_10[7] = (codes[4] << 4) | codes[5]

        mask = sum(1 << i for i, on in enumerate(hw_enabled) if on)
        live_18[0] = 0x18 + max(0, min(5, hw_active))
        live_18[1] = mask
        live_18[6] = POLLING_TO_DIV[polling_rate]

        self.write_memory(0x0010, bytes(live_10))
        self.write_memory(0x0018, bytes(live_18))
        self.finalize()

    def apply_buttons(self, action_labels: list[str]) -> None:
        """Write custom button assignments to 0x0008, locking Left, Right, and DPI."""
        if len(action_labels) != 6:
            raise ValueError("Exactly 6 button assignments are required.")
        live_08 = bytearray(self.read_memory(0x0008, 8))
        codes = [BUTTON_ACTIONS[label] for label in action_labels]
        # Safety guard: only allow Wheel Click (1), Back (3), and Forward (4) to change
        for locked_idx in (0, 2, 5):
            codes[locked_idx] = DEFAULT_BUTTONS[locked_idx]
        live_08[:6] = bytes(codes)
        self.write_memory(0x0008, bytes(live_08))
        self.finalize()

    def restore_default_buttons(self) -> None:
        """Restore the default 6-button layout (Left, Middle, Right, Back, Forward, DPI)."""
        live_08 = bytearray(self.read_memory(0x0008, 8))
        live_08[:6] = DEFAULT_BUTTONS
        self.write_memory(0x0008, bytes(live_08))
        self.finalize()
