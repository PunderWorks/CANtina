# CANtina — Agent Notes

## Design principles

CANtina is an integrated stereo audio mixer for droids: two wired sources and Bluetooth audio into one
amplifier, controlled over UART or CAN bus. An ESP32-S3 does the mixing, CAN and UART; a separate BM83
module receives Bluetooth audio.

- It only mixes. It doesn't store or trigger sounds.
- Amidala's web UI is the only user interface. Don't build one here.
- It must mix from power-up with nothing on CAN or UART.
- Never turn on the ESP32-S3's Wi-Fi or Bluetooth LE, and keep the BM83 unpowered until commanded: droid
  controllers use XBee on 2.4 GHz, and the BM83's FCC approval doesn't cover operating alongside
  another transmitter.

Requirements and the decisions behind them are recorded in [PCB/README.md](PCB/README.md). Read it
before changing the hardware, and add to it rather than re-deciding something already settled there.
Anything marked open there has not been decided: ask rather than assume.

## Repository layout

- `PCB/` — hardware. `PCB/stackup/` holds the Stackup design, `PCB/datasheets/` the manufacturer
  datasheets (fetched with the `pcb-design` skill's `datasheet.py`), and the KiCad project
  (`CANtina.*`) beside them. `PCB/libraries/` holds the project's own footprints.
- `scripts/pcb/` — `export_production.py` regenerates the PCBWay and JLCPCB files. Run it after any change to
  the board or the KDL, and commit the files with that change.
- `scripts/spice/` — circuit simulations. Rerun them after changing a value they copy from `board.kdl`.
- `ci/` — the Cargo-locked Stackup CLI (`ci/stackup/`), the PCB sync check (`check_pcb_sync.py`) and
  the KiCad installer for GitHub runners (`install_kicad.sh`). `.github/workflows/ci.yml`
  runs both, plus the simulations and the script tests. Add every new job to `CI Result`, the one required check.
- `src/`, `test/`, `platformio.ini` — firmware (PlatformIO, C++, ESP32-S3). Not started yet.

## Git workflow

**All changes go through pull requests — never push directly to `main`.** History is linear: rebase,
never merge. Land PRs with `gh pr merge --rebase`. The remote is `thePunderWoman`
(`PunderWorks/CANtina`).

Because PRs land by rebase, `git branch -d` and `--merged` won't recognize a landed branch. Confirm
via `git log --oneline` or `gh pr view <branch> --json state`, then `git branch -D <branch>`.

## Hardware design (Stackup)

The electrical design is Stackup KDL — `PCB/stackup/board.kdl` and `PCB/stackup/parts.kdl` — not
KiCad schematics (there are none). Hardware work follows the `pcb-design` skill.

- Check the design with `stackup check PCB/stackup/board.kdl --locked` (CLI 0.3.0; the Cargo-locked
  copy in `ci/stackup/` is the reference version). The parts library is pinned by commit in
  `manifest.kdl`.
- After any change to the KDL, sync `PCB/CANtina.kicad_pcb` from it with the Stackup KiCad plugin
  (never edit footprint nets by hand) and commit the PCB with the KDL. Footprints record their
  `board.kdl` line, so even reordering lines needs a resync.
- Name the Stackup design `cantina` and don't rename it later: footprint UUIDs derive from the design
  name, so a rename makes the sync delete and re-place every part.
- Give every hand-soldered part `hand=#true` in `board.kdl`: the sync then sets its *Exclude from
  position files* and *Exclude from BOM* attributes. Don't set those attributes by hand.

## Firmware (once it exists)

**Test coverage**
- All new logic gets unit tests in `test/`, running on the native PlatformIO environment
  (`pio test -e native`) with no hardware. Do not add test dependencies that need Arduino or
  physical hardware.
- Keep hardware-touching code thin (`src/hw/`); put the real logic in plain, hardware-agnostic code
  (`src/core/`) that is compiled and covered natively. The mixer, activity detection, ducking and
  limiter belong in `src/core/`, and know nothing about CAN or UART.
- DroneCAN code comes from [PunderCAN](https://github.com/PunderWorks/PunderCAN) and capabilities from
  [CapabilitiesAPI](https://github.com/PunderWorks/CapabilitiesAPI), pinned to release tags. New
  message types and driver fixes go there, not here.
- Every bug fix gets a regression test that would have caught it.

**Build verification**
- Verify the real firmware build locally (`pio run`) before pushing. Fix a broken build before
  opening or merging a PR.
