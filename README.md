# EvoFox Phantom Air — Windows Control Panel

A lightweight, open-source Python control panel for the wired **EvoFox Phantom Air** gaming mouse. It allows you to configure RGB lighting, DPI stages, polling rate, and button mapping on Windows via `hidapi`—without installing the proprietary vendor executable.

---

## Hardware & Technical Specifications

| Parameter | Specification |
| :--- | :--- |
| **Device** | EvoFox Phantom Air (Wired) |
| **Sensor / MCU** | Instant A825 |
| **USB Vendor / Product ID** | `0x30FA` / `0x1440` |
| **Configuration Interface** | Interface `1`, Usage Page `0xFF01` |
| **Report Format** | 8-byte HID Feature Reports (`Report ID 0x07`) |
| **Platform** | Windows 10 / 11 with Python 3.10+ and `hidapi` |

---

## Features

| Feature | Details | Persistence |
| :--- | :--- | :--- |
| **RGB Lighting** | 15 built-in effects (including `Off`), static/accent color, brightness (`0–7`), speed (`0–5`), and direction (`0–1`) | Volatile (resets when unplugged) |
| **DPI Stages 1–6** | Fixed factory presets: `600`, `1200`, `2400`, `4800`, `7200`, `12800 DPI` | Persistent in onboard memory |
| **Stage 7 (Custom)** | Assign an unambiguous custom DPI (`200–5600 DPI`), automatically mapped onto the 6th hardware slot | Persistent in onboard memory |
| **Polling Rate** | `125 Hz`, `250 Hz`, `500 Hz`, `1000 Hz` | Persistent in onboard memory |
| **Button Customization** | Remap **Wheel Click (Middle)**, **Back (Side)**, and **Forward (Side)** | **Left**, **Right**, and **DPI** remain locked for safety |
| **Safety & Backup** | Auto-reads hardware state on launch; verifies writes | Saves original snapshot to `backup_original.json` |

---

## Setup & Usage Checklist

- [ ] **Step 1 — Remove conflicting HID package:**
  ```bash
  pip uninstall hid
  ```
- [ ] **Step 2 — Install `hidapi`:**
  ```bash
  pip install hidapi
  ```
- [ ] **Step 3 — Place files together:**
  Ensure `phantom_driver.py` and `phantom_gui.py` are in the same folder.
- [ ] **Step 4 — Launch the control panel:**
  ```bash
  python phantom_gui.py
  ```
  The application automatically reads the current mouse state on startup and creates a one-time backup at `backup_original.json`.
- [ ] **Step 5 — Configure settings:**
  - **RGB Lighting tab:** Choose effect/color/brightness/speed/direction and click **Apply Lighting**.
  - **DPI & Polling tab:** Adjust active stage, enabled stages, Stage 7 custom DPI, or polling rate, then click **Save to Mouse**.
  - **Buttons tab:** Remap **Wheel Click (Middle)**, **Back (Side)**, or **Forward (Side)** and click **Save Buttons** (unplug for 5 seconds and replug to apply).

---

## Button Mapping Reference

| Physical Button | Editable | Default Action |
| :--- | :--- | :--- |
| **Left Button** | Locked | Left Click (`0x21`) |
| **Wheel Click (Middle)** | Editable | Middle Click (`0x22`) |
| **Right Button** | Locked | Right Click (`0x23`) |
| **Back (Side)** | Editable | Back (`0x24`) |
| **Forward (Side)** | Editable | Forward (`0x25`) |
| **DPI Button** | Locked | DPI Up / Cycle (`0x26`) |

Available actions for editable buttons include: `Left Click`, `Middle Click`, `Right Click`, `Back`, `Forward`, `DPI Up (Cycle)`, `DPI Down (Cycle)`, `Next Profile`, `Next Lighting`, `Double Click`, `Rapid Fire`, and `Disabled`.

---

## Important Hardware Notes

1. **Volatile RGB:** The Instant A825 controller does not persist global RGB lighting commands (`0x13` / `0x14`) in flash memory or report them back on read. Lighting changes reset when the mouse is unplugged and may need to be re-applied.
2. **DPI Wraparound:** DPI values are stored as 4-bit scale nibbles, meaning values above `5600 DPI` share codes with lower values (e.g., `7200` / `400` and `12800` / `1600`). Stage 7 restricts custom values to `200–5600 DPI` to prevent ambiguity.
3. **Power-Cycle Reset for Buttons:** After clicking **Save Buttons** or **Restore Buttons**, unplug the mouse for 5 seconds and plug it back in so the firmware reloads the button table.

---

## Credits

The Instant A825 register map and command `0x18` memory transaction sequence were referenced from [evofox-phantom-air-linux](https://github.com/Navadeep-Reddy/evofox-phantom-air-linux) (MIT License).
