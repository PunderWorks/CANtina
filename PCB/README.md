# CANtina hardware

The electrical design will be Stackup KDL in `stackup/`, with the KiCad project (`CANtina.*`) laid out
from it. Manufacturer datasheets go in `datasheets/`, with their source URLs in
`datasheets/manifest.json`.

Status (2026-12-25): requirements and main decisions recorded. Nothing has been prototyped, simulated
or drawn.

## Requirements

| Area | Requirement |
|---|---|
| Function | Mix two wired stereo sources and Bluetooth audio into one stereo output. True stereo throughout. It doesn't store or trigger sounds. |
| Wired inputs | Two 3.5 mm stereo jacks. Typical sources: an HCR vocalizer and Amidala V2 (both about 2 Vrms full scale). Useful with either one missing, since V2 Lite has no audio. |
| Bluetooth | Built in on every board, not an option. Off until commanded on, with its power cut when off. SBC and AAC. |
| Output | One 3.5 mm stereo jack at line level. Builders use many different amplifiers. |
| Grounding | Assume the sources, the amplifier and this board all share the droid's ground. Ground-loop noise must be handled on the inputs and the output. |
| Activity | Know when audio is playing on each source, and report start, stop and level. |
| CAN | The PunderWorks CAN bus: DroneCAN through PunderCAN, classic CAN at 1 Mbit/s, never CAN FD. |
| UART | The same control as CAN. Connector and logic levels: open. |
| Power | Regulated 5 V in on a WAGO lever terminal, through a reverse-polarity diode, as on the other boards. |
| Firmware updates | Over CAN, from Amidala. |
| 2.4 GHz | As little noise as possible: droid controllers use XBee on the same band. Wi-Fi stays off. |
| Cost and assembly | Sold at cost through PCBWay. Prefer common parts that several distributors stock. |
| Programming, size, mounting | Open. |

## Default behavior

Proposed, to be tuned on the prototype:

1. Vocalizer activity ducks Amidala V2 and Bluetooth by about 12 dB, fading down fast and recovering
   slowly.
2. Amidala V2 activity ducks Bluetooth only.
3. Activity is measured before gain, so a ducked or muted source still registers.
4. The board mixes from power-up with no CAN or UART connected.
5. CAN and UART can set levels, mutes, priorities and ducking depth. Settings persist.
6. The board reports start, stop and level for each source, so the body controller knows when a sound
   really ends.
7. Bluetooth is off until commanded on.
8. A watchdog restarts the board quickly, because a firmware crash silences every source.

## Decisions

### MCU: ESP32-S3-WROOM-1-N16R8 for mixing, CAN and UART (2026-12-25)

The same module as Amidala, with a separate module for Bluetooth, since the S3 has no Bluetooth Classic.

- **Wired audio is protected:** Bluetooth can crash, restart or be updated without stopping the mixer.
- **Audio ports:** two I2S controllers. One takes all four ADC channels as TDM; the other takes
  Bluetooth audio in and drives the DAC.
- **CAN and updates:** classic CAN, which is what the bus uses. PunderCAN's ESP32 driver and firmware
  updates over CAN, with rollback, work as they are. PunderCAN's CI already builds for the S3.
- **Framework:** Arduino on pioarduino 55.03.39, as on Amidala.
- **Supply (2026-12-25):** 24,309 at Mouser ($6.90), 3,137 at DigiKey, 28,606 at JLCPCB.

Rejected:

- **One original ESP32 for everything:** about $13 cheaper than the S3 and BM83 and possible on paper,
  but a Bluetooth crash would stop the wired audio, Bluetooth couldn't be powered off, and it might not
  keep up with mixing, AAC and CAN together. AAC would also need our own framework build and decoder.
- **ESP32-S3 with an original ESP32 for Bluetooth:** workable, but we don't want two ESP32s on the board.
- **ESP32-C3 or C5:** one I2S port each, too few for four ADC channels, Bluetooth audio and the DAC.
- **STM32C092** (on DroidCANBridge): one I2S, 30 KB of RAM and no FPU.
- **STM32C562 and STM32H503:** both have enough I2S, but need their own CAN driver and bootloader. The
  C562 also had no stock at Mouser, DigiKey, LCSC or JLCPCB, with the first due in March 2027.
- **ESP32-S31:** has Bluetooth Classic, but the two modules checked weren't listed at any of the four
  distributors.

### Bluetooth: Microchip BM83SM1-00TB (2026-12-25, to be proven on the prototype)

- **Audio:** receives SBC and AAC, and sends I2S to the S3.
- **Clock:** Microchip's AN3118, Appendix C, documents running it as an I2S client at 48 kHz, with its
  own conversion from 44.1 kHz. So it can follow the board's audio clock, and our firmware doesn't
  decode or resample.
- **Control:** UART from the S3.
- **Power:** its supply pin (BAT_IN) takes 3.2-4.2 V, 3.8 V typical, so it needs its own regulator from
  the 5 V input, switched on and off by the S3. When it is off, the S3 must not drive any of its pins.
- **Certified** as a module: FCC `2ADHKBM83SM1`, IC `20266-BM83SM1`, CE, Japan, Korea, Taiwan, Brazil
  and Argentina, plus Bluetooth QDID 134083 (Class 1) or 134099 (Class 2)
  ([DS70005402H](https://onlinedocs.microchip.com/oxy/GUID-414904F5-364E-4377-B959-9226AD29D6A9-en-US-8/GUID-F0102862-F208-4A05-9884-4B5B0FEC7C1B.html),
  Appendix A). They cover the BM83SM1 hardware, and Microchip's change notice CAAN-28MQYD939 lists the
  `-00TB` as that same module, although the datasheet's ordering table leaves it out.
- **Supply (2026-12-25):** 4,679 at Mouser and 505 at DigiKey, $12.20; none at LCSC or JLCPCB. Order the
  `-00TB`: `-00AB` had one unit across all four, and `-00TA` is marked not recommended for new designs
  at Mouser.

**Factory firmware.** The `-00TB` ships with Microchip's Audio Transceiver (AT) firmware v1.0.1, waiting
for a host processor over UART
([release notes](https://ww1.microchip.com/downloads/aemDocuments/documents/WSG/ProductDocuments/ReleaseNotes/BM83-AT-v1.0.1-Release-Notes.pdf)).
It can send or receive Bluetooth audio, and **starts up set to send**. By UART command the S3 can:

- switch it to receive: `Change_APP_Mode`, `0x44 0x03` (AN3118, 3.5 and 3.7);
- turn AAC on or off, which the module remembers: `BTM_Parameter_Setting`, `0x07 0x01` (DS50002896A, 5.6.7).

**The factory settings need changing.** Microchip's IS2083 Turnkey package 1.3.1 (the "AT v1.0.1" folder)
has the host-mode settings image that goes with this firmware. Decoded with the header files from the
Config Tool in the same folder, it says:

| Setting | Factory value | We need |
|---|---|---|
| Audio output | External codec on I2S1 | The same |
| Received codecs | SBC and AAC | The same |
| 44.1 to 48 kHz conversion ("Audio SRC") | **Off** | On: module `03`, key `1B`, `2E` becomes `2F` |
| I2S clock | Not decoded; probably master | Client ("Slave mode" in the tool) |

The image stores only what differs from the tool's defaults, so the first three rows are defaults. That a
new `-00TB` holds exactly this image is an assumption: the release notes give only the firmware version
and Host Mode.

**The S3 can load new settings itself.** No UART command in the v2.10 command set changes these
settings directly, but `DFU` (`0x49`, section 5.2.66) can replace the settings image alone and leave the
firmware as it is. Microchip's v2.10 command table marks it as supported on the AT firmware. The image
is about 335 bytes, and the document gives the image layout and the CRC code. The module must be in
standby, and it restarts afterwards. So builders never need Microchip's
Windows tools, and we don't need to ship Microchip's firmware.

**Conditions of the FCC approval** (DS70005402H, 12.1):

- Follow the datasheet's antenna placement and keep-out rules, and use only the module's own antenna.
- If the module's label is hidden in the finished product, the outside needs "Contains FCC ID:
  2ADHKBM83SM1".
- It must not operate together with another transmitter in the same product, except under the FCC's
  multi-transmitter procedures. The ESP32-S3 module has its own radio, so its Wi-Fi and Bluetooth LE
  stay off for this reason too.
- The approval covers only the module's transmitter. The board still has to meet the ordinary
  emissions rules (Part 15 Subpart B).

Alternative: **Feasycom FSC-BT1026C.** It is set up with plain UART commands and needs no tool, but
DigiKey had none ($12.36), the other three don't list it, and its conversion from 44.1 kHz and FCC
coverage aren't confirmed.

Check before layout:

- [ ] Which byte selects I2S client mode. The headers name the field but not its position, so export the
      settings from Microchip's tool twice, as "Master mode" and "Slave mode", and compare them
- [ ] A real `-00TB` accepts a settings-only `DFU` and keeps the result after a power cycle
- [ ] Whether we may distribute the settings image inside our firmware. The Turnkey headers and sample
      code are licensed only for use on Microchip parts, so don't copy them into this repo

### CAN: PunderCAN, with settings through CapabilitiesAPI (2026-12-25)

The mixer core stays independent of the transport, so CAN and UART drive the same commands. Still
needed, each as a PR in its own repo:

- **PunderCAN:** a node ID, mixer messages (the audio block has free message IDs, but both of its
  service IDs are taken).
- **CapabilitiesAPI:** a mixer capability. v0.5.1 has none.

### Converters: PCM1865 in, PCM5102A out (2026-12-25, to be proven on the prototype)

- **PCM1865:** one 4-channel ADC takes both stereo inputs, at up to 2.1 Vrms per pin, and has its own
  signal detector. $8.35-8.48 at DigiKey and Mouser, both in stock.
- **PCM5102A:** the 2.1 Vrms DAC already on Amidala V2. Only Mouser had stock (2,446), so recheck
  before ordering.

### Clocking: the ADC is the audio clock master, at 48 kHz (2026-12-25, to be proven on the prototype)

The PCM1865 makes the I2S clocks from its own crystal, and the ESP32-S3, BM83 and DAC follow it.
Bluetooth audio is timed by the phone and is usually 44.1 kHz, so the BM83 has to convert it and absorb
the drift between the two clocks.

### Connectors: 3.5 mm jacks only (2026-12-25)

No JST-XH audio headers. Start from the PJ-327A used on Amidala V2 and Vocalizer CAN. Nothing locks the
plug in a moving droid, so check the jack's grip and mounting strength.

### License: MIT (2026-12-25)

The same as PunderCAN, CapabilitiesAPI and WirelessCAN.

## Open: ground-loop isolation

With a shared ground, every audio cable closes a loop. Compare these on the prototype:

| Where | Option | For | Against |
|---|---|---|---|
| Inputs | Differential: the ADC senses each jack's ground | Almost free | Rejection is limited by the source's output resistance. Amidala V2's 470 Ω into the ADC's 10 kΩ pins gives an estimated 27 dB, against the ADC's own 56 dB typical. |
| Inputs | Transformers (e.g. Triad TY-250P) | Real isolation | Four at $6.50 each, about 18 x 23 mm apiece. The datasheet gives no distortion figure. |
| Output | Ground-sensing driver | Cheap, small | Not designed yet |
| Output | Transformers | Real isolation | Two, about $13; same size and distortion concerns |

## What the prototype must answer

- [ ] Both wired inputs, Bluetooth, mixing and CAN together with no dropouts
- [ ] The ADC's TDM output and the shared Bluetooth/DAC port, with the S3 following the ADC's clock
- [ ] BM83 on the board's clock for hours, from 44.1 and 48 kHz sources, with no clicks
- [ ] An iPhone picks AAC
- [ ] The S3 switches the BM83 to receive after every power-up, and AAC is on
- [ ] The S3 loads the BM83's settings image and recovers from an interrupted load
- [ ] Hum with every ground shared, for each isolation option
- [ ] Bass response and distortion at 2 Vrms, if transformers are used
- [ ] End-to-end latency (no target set yet)
- [ ] XBee range while driving, with Bluetooth powered off, idle and streaming
