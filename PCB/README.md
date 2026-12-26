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
| Bluetooth | Built in on every board, not an option. Off until commanded on. SBC first, then AAC for the best quality the board can receive. |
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

### MCU: one ESP32-WROOM-32E for mixing, Bluetooth and CAN (2026-12-25)

The original ESP32, not the S3 or C3, because those have no Bluetooth Classic and so can't receive
Bluetooth audio.

- **Audio ports:** two I2S controllers, each able to run full duplex. Two stereo inputs and one output
  fit, and Bluetooth audio arrives inside the chip.
- **CAN:** its TWAI controller is classic CAN, which is what the bus uses. PunderCAN already has an
  ESP32 TWAI driver.
- **Updates:** PunderCAN's ESP32 firmware updates over CAN, with rollback, need no custom bootloader.
- **Module: the 16 MB N16 version.** It leaves room for two firmware copies once AAC is added, for about
  $0.30 more than the 4 MB N4. Stock on 2026-12-25: 9,500 at Mouser ($5.88), 11,928 at JLCPCB.

Fallback, if one ESP32 can't keep up: **an ESP32-S3 for mixing and CAN, with a second chip for
Bluetooth.**

- The S3 keeps PunderCAN's CAN driver and updates, and Amidala already uses it. Its two I2S ports are
  enough: one takes all four ADC channels as TDM, and the other takes Bluetooth audio in and drives the
  DAC. That needs the Bluetooth chip to deliver 48 kHz on the board's clock.
- The first choice for the Bluetooth chip is an original ESP32 module running the Bluetooth firmware
  already written for the single-chip version, so SBC, AAC and resampling move over with it. The S3
  would have to update it too.
- About $12.50 for the pair at Mouser (2026-12-25: S3 N16R8 $6.90, original ESP32 N4 $5.60).
- It also removes two of the risks below: a Bluetooth crash no longer stops the wired audio, and the
  Bluetooth chip's power can be cut.

Rejected:

- **ESP32-C3 or C5 with a separate Bluetooth chip:** each has one I2S port, too few for four ADC
  channels, Bluetooth audio and the DAC without extra hardware or another kind of link. Both are also
  single-core.
- **STM32C092** (on DroidCANBridge): one I2S, 30 KB of RAM and no FPU.
- **STM32C562:** suitable, but no stock at Mouser, DigiKey, LCSC or JLCPCB, with the first due in March
  2027.
- **STM32H503 with a Microchip BM83 Bluetooth module:** about $18 for the pair. The current BM83 had
  one unit in stock, and it is configured with a tool Microchip describes as Windows-based, possibly
  for every board built. The STM32 would also need its own CAN driver and bootloader.
- **ESP32-S31:** has Bluetooth Classic, but the two modules checked weren't listed at any of the four
  distributors.

Accepted risks:

- Mixing and Bluetooth share one chip, so a Bluetooth crash also stops the wired audio until the
  watchdog restarts it.
- Bluetooth is turned off in firmware, not by cutting its power.
- The original ESP32's TWAI controller has errata. ESP-IDF has five software workarounds
  (`TWAI_ERRATA_FIX_*`), all on in the framework below.

Framework: Arduino on pioarduino 55.03.39, as on Amidala. Checked 2026-12-25: PunderCAN's
`esp32_node` example compiles for `esp32dev` with no warnings, and the prebuilt configuration has
firmware rollback and Bluetooth audio receive (A2DP) on. As shipped, it receives SBC only.

### Bluetooth codecs: SBC first, AAC planned (2026-12-25)

Every Bluetooth audio source supports SBC, so it comes first and stays as the fallback. AAC follows,
mainly for iPhones, which don't offer aptX or LDAC.

What AAC needs:

- **Our own framework configuration.** ESP-IDF's `CONFIG_BT_A2DP_USE_EXTERNAL_CODEC` hands the
  undecoded audio to our firmware. It is off in the prebuilt framework; pioarduino can rebuild it with
  `custom_sdkconfig`. SBC then has to be decoded by our firmware too.
- **A decoder.** Espressif's `esp_audio_codec` supports the original ESP32 and decodes both AAC and SBC.
  Its published figures for 48 kHz stereo AAC-LC are 51 KB of heap and 6.75 % CPU, measured on an
  ESP32-S3, so measure them again here. Its license is listed as "Custom": read it before depending on
  it.

So keep decoding behind an interface in the firmware, with SBC and AAC as two implementations, and leave
memory for AAC when setting budgets.

### CAN: PunderCAN, with settings through CapabilitiesAPI (2026-12-25)

The mixer core stays independent of the transport, so CAN and UART drive the same commands. Still
needed, each as a PR in its own repo:

- **PunderCAN:** a node ID, mixer messages (the audio block has free message IDs, but both of its
  service IDs are taken), and the original ESP32 added to its CI builds.
- **CapabilitiesAPI:** a mixer capability. v0.5.1 has none.

### Converters: PCM1865 in, PCM5102A out (2026-12-25, to be proven on the prototype)

- **PCM1865:** one 4-channel ADC takes both stereo inputs, at up to 2.1 Vrms per pin, and has its own
  signal detector. $8.35-8.48 at DigiKey and Mouser, both in stock.
- **PCM5102A:** the 2.1 Vrms DAC already on Amidala V2. Only Mouser had stock (2,446), so recheck
  before ordering.

### Clocking: the ADC is the audio clock master, at 48 kHz (2026-12-25, to be proven on the prototype)

The PCM1865 makes the I2S clocks from its own crystal, and the ESP32 and DAC follow it. Bluetooth audio
is usually 44.1 kHz and runs on the phone's clock, so firmware resamples it to 48 kHz and tracks the
drift between the two.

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

- [ ] ESP32: Bluetooth, two wired inputs, mixing and CAN together with no dropouts; CPU and RAM left over
- [ ] The same with AAC, after SBC works: heap and CPU on the original ESP32, and that an iPhone picks AAC
- [ ] PunderCAN on an original ESP32, on a real bus
- [ ] Hum with every ground shared, for each isolation option
- [ ] Bass response and distortion at 2 Vrms, if transformers are used
- [ ] End-to-end latency (no target set yet)
- [ ] XBee range while driving, with Bluetooth off, idle and streaming
