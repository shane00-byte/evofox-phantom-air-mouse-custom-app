# EvoFox Phantom Air — Windows Control Panel

**Document Type:** Printable Quick-Reference & Setup Guide  
**Target Hardware:** EvoFox Phantom Air Wired Gaming Mouse (Instant A825 Sensor)  
**USB Identifiers:** `VID: 0x30FA` | `PID: 0x1440` | Interface `1` | Usage Page `0xFF01`  
**Platform:** Windows 10 / 11 (Python 3.10+)

---

## 1. Overview

A lightweight, open-source Python control panel for the wired **EvoFox Phantom Air** gaming mouse. It allows you to configure RGB lighting, DPI stages, polling rate, and default button recovery on Windows via `hidapi`—without installing the proprietary vendor executable.

---

## 2. Features Summary

| Category | Capability | Notes |
| :--- | :--- | :--- |
| **RGB Lighting** | 15 built-in effects (including `Off`), custom static/accent color, brightness (`0–7`), speed (`0–5`), direction (`0–1`) | Volatile RAM only; resets on USB replug |
| **DPI Stages 1–6** | Fixed factory presets: `600`, `1200`, `2400`, `4800`, `7200`, `12800 DPI` | Persistent in onboard memory |
| **DPI Stage 7** | Custom unambiguous DPI (`200–5600 DPI`) | Mapped onto hardware Slot 6 when active/enabled |
| **Polling Rate** | `125 Hz`, `250 Hz`, `500 Hz`, `1000 Hz` | Persistent in onboard memory |
| **Safety & Backup** | Auto-reads hardware state on launch; verifies writes | Saves original snapshot to `backup_original.json` |
| **Button Recovery** | **Restore Buttons** resets default 6-button layout | `Left`, `Middle`, `Right`, `Back`, `Forward`, `DPI` |

---

## 3. Requirements

- **OS:** Windows 10 or Windows 11
- **Python:** Version 3.10 or newer
- **Dependency:** `hidapi` (must not conflict with the `hid` package)
- **Project Files:** `phantom_driver.py` and `phantom_gui.py` in the same directory

---

## 4. Setup & Usage Checklist

- [ ] **Step 1 — Remove conflicting library and install `hidapi`:**
  Run in Command Prompt or PowerShell:
  `pip uninstall hid`  
  `pip install hidapi`

- [ ] **Step 2 — Verify folder contents:**
  Confirm both `phantom_driver.py` and `phantom_gui.py` are saved in the same folder.

- [ ] **Step 3 — Launch the Control Panel:**
  Run: `python phantom_gui.py`

- [ ] **Step 4 — Verify automatic backup:**
  On launch, the app automatically reads your mouse state and creates `backup_original.json` (original registers `0x0008–0x0028`).

- [ ] **Step 5 — Configure settings:**
  - **RGB Lighting tab:** Choose effect/color/brightness/speed/direction and click **Apply Lighting**.
  - **DPI & Polling tab:** Adjust active stage, enabled stages, Stage 7 custom DPI, or polling rate, then click **Save to Mouse**.

---

## 5. Hardware & Protocol Reference

| Parameter | Value / Detail |
| :--- | :--- |
| **USB Vendor / Product ID** | `0x30FA` / `0x1440` |
| **Configuration Interface** | Interface `1`, Usage Page `0xFF01` |
| **HID Report Format** | 8-byte Feature Report (`Report ID 0x07`) |
| **Lighting Registers** | `0x13` (mode/speed/brightness/direction), `0x14` (inverted 4-bit GRB color nibbles) |
| **Persistent Memory Blocks** | `0x0008` (buttons), `0x0010` (DPI nibbles), `0x0018` (active/mask/polling), `0x0020–0x0028` (stage colors) |

### Important Hardware Notes
1. **Volatile RGB:** The Instant A825 controller does not store global RGB modes in flash memory or report them back on read. Re-apply your preferred lighting mode after unplugging the mouse.
2. **DPI Wraparound:** DPI values are stored as 4-bit scale nibbles, meaning values above `5600 DPI` share codes with lower values (e.g., `7200` / `400` and `12800` / `1600`). Stage 7 restricts custom values to `200–5600 DPI` to prevent ambiguity.
3. **Power-Cycle Reset for Buttons:** After clicking **Restore Buttons**, unplug the mouse for 5 seconds and plug it back in.

---

## 6. Credits

The Instant A825 register map and command `0x18` memory transaction sequence were referenced from **evofox-phantom-air-linux** (MIT License):  
`https://github.com/Navadeep-Reddy/evofox-phantom-air-linux`
