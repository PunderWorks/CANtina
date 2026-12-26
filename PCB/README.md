# CANtina hardware

The electrical design will be Stackup KDL in `stackup/`, with the KiCad project (`CANtina.*`) laid out
from it. Manufacturer datasheets go in `datasheets/`, with their source URLs in
`datasheets/manifest.json`.

## Requirements

What is known so far. Fill in each open row before designing the circuit it affects.

| Area | Requirement |
|---|---|
| Function | Hardware audio mixer, controllable over UART or CAN bus. |
| Audio inputs | Open: count, mono/stereo, levels, connectors. |
| Audio outputs | Open: count, mono/stereo, line level or amplified, connectors. |
| Mixing | Open: analog or digital, per-channel controls (gain, mute, routing). |
| MCU | Open. |
| CAN | Open. |
| UART | Open. |
| Power | Open. |
| Programming | Open. |
| Size and assembly | Open. |

## Starting points from the other boards

Not decisions yet. These are already worked out on sibling boards, so consider them first.

- **CAN:** the PunderWorks CAN connector standard, as on DroidCANBridge and Vocalizer CAN: two 3-pin
  JST-XH connectors (`GND, CANL, CANH`) in parallel for daisy-chaining, a TCAN334G transceiver, and a
  jumper for the 120 Ω termination.
- **UART:** DroidCANBridge's JST-XH connector with a jumper-selected 3.3 V / 5 V logic level.
- **Power:** 5 V in on a WAGO lever terminal with reverse-polarity protection.
- **Audio output:** Vocalizer CAN's DRV632 line driver (2 Vrms, ground-referenced).

## Decisions

None yet. Record each one here with its reasoning.
