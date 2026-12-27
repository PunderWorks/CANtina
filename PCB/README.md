# CANtina hardware

The electrical design is Stackup KDL in [stackup/](stackup/). The KiCad board (`CANtina.kicad_pcb`) is synced
from it and never wired by hand. Manufacturer datasheets go in `datasheets/`, with their source URLs in
`datasheets/manifest.json`.

Status (2026-12-26): the circuit is designed, and its input, output and Bluetooth supply are simulated.
The KiCad board is placed and routed, with no DRC errors. Its production files are ready, and it hasn't been
ordered. The first board is the
prototype, and firmware starts once it exists.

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
| UART | The same control as CAN, on a 3-pin JST-XH (1 GND, 2 RX in, 3 TX out) with a 3.3 V / 5 V jumper. |
| Power | Regulated 5 V in on a WAGO lever terminal, through a reverse-polarity diode, as on the other boards. |
| Firmware updates | Over CAN, from Amidala. |
| 2.4 GHz | As little noise as possible: droid controllers use XBee on the same band. Wi-Fi stays off. |
| Cost and assembly | Sold at cost through PCBWay. Prefer common parts that several distributors stock. |
| Programming | USB-C to the S3's own USB, which can also power the board on the bench. |
| Size and mounting | As small as the layout comfortably allows, never over 100 x 100 mm. M3 holes. |
| Assembly | PCBWay fits everything except the through-hole connectors. |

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

### MCU: ESP32-S3-WROOM-1U-N16R8 for mixing, CAN and UART (2026-12-25)

The same module as Amidala except for its antenna, with a separate module for Bluetooth, since the S3 has
no Bluetooth Classic.

- **WROOM-1U (2026-12-26):** a U.FL connector instead of a PCB antenna. We never use its radio, so nothing
  is plugged in. It needs no antenna keepout and no board edge, and it is 6 mm shorter. The pads are the
  same as the WROOM-1's.

- **Wired audio is protected:** Bluetooth can crash, restart or be updated without stopping the mixer.
- **Audio ports:** two I2S controllers. One takes all four ADC channels as TDM; the other takes
  Bluetooth audio in and drives the DAC.
- **CAN and updates:** classic CAN, which is what the bus uses. PunderCAN's ESP32 driver and firmware
  updates over CAN, with rollback, work as they are. PunderCAN's CI already builds for the S3.
- **Framework:** Arduino on pioarduino 55.03.39, as on Amidala.
- **Supply (2026-12-26):** 4,123 at Mouser and 6,111 at DigiKey ($6.76), 15,699 at LCSC, 18,475 at JLCPCB.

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

### Clocking: one 24.576 MHz oscillator, two bit clocks, 48 kHz (2026-12-25, to be proven on the prototype)

This replaces the first plan, where every chip shared the ADC's clocks. That can't work: the PCM1865's
4-channel TDM is fixed at 256 bit clocks per sample (SLAS831D, 9.3.16.4), and the PCM5102A takes 64 at
most.

- **Oscillator:** 24.576 MHz (512 x 48 kHz), 3.3 V CMOS, into the ADC's SCKI pin and one S3 pin.
- **ADC to S3 (I2S port 0):** the ADC is master at 256 fs, 12.288 MHz. The S3 follows.
- **S3 to the DAC and BM83 (I2S port 1):** the S3 is master at 64 fs, 3.072 MHz, running from the
  oscillator (`I2S_CLK_SRC_EXTERNAL`, supported for the S3 in ESP-IDF 5.5.1) instead of its own PLL.

Both bit clocks come from the same oscillator, so they can't drift apart and nothing needs resampling
here. The BM83 still converts the phone's audio, which has its own clock.

The PCM1865's master timing table (7.12) lists a 150 ns minimum bit clock period, against 81 ns here,
but gives 64 fs as typical. Its TDM text allows 25 MHz even with 1.8 V I/O, so we take the table to be for
the 64 fs formats. Check the waveform on the prototype. Fallback ADC: TLV320ADC5140, whose datasheet is
specified at 256 fs TDM.

### Connectors: 3.5 mm jacks only (2026-12-25)

No JST-XH audio headers. Start from the PJ-327A used on Amidala V2 and Vocalizer CAN. Nothing locks the
plug in a moving droid, so check the jack's grip and mounting strength.

### Board: 4 layers (2026-12-26)

Signal, ground, power, signal, 1.6 mm, ENIG, blue solder mask with white silkscreen: Amidala V2's layer stack
and design rules for PCBWay. Gerbers don't carry the mask color, so choose blue when ordering. The
solid ground plane matters for the audio and is required under the BM83.

### Placement: audio left to right, 90 x 80 mm (2026-12-26)

The first placement, 80 x 70 mm, was too tight to route.

- **Left edge:** both input jacks, with their filters and the ADC behind them. IN1 is the upper jack.
- **Right edge:** the output jack, with the line driver and DAC behind it.
- **Bottom edge:** USB-C, CAN, CAN, UART, 5 V. The regulators are above the 5 V connector.
- **Top edge:** the BM83, with its antenna hanging 10 mm off the board, as Microchip recommends
  (DS70005402H, Figure 7-5). The board is 90 x 90 mm overall. The mount must protect the overhang and keep
  metal 15 mm away from it.
- **Under the BM83:** solid ground on layer 2, and no traces on the top layer (DS70005402H, 7.2). The one
  gap is a 5 x 4 mm cutout in every layer under the module's RF test pad (Figures 7-6 and 8-2).
- **BM83 footprint:** a project copy of KiCad's that allows vias under the module. Pads 56 and 57 are ground.
  Their vias sit beside the pads, under solder mask, on short ground traces through notches in the top
  layer's trace keep-out. So the board needs no filled or capped vias.
- **Fiducials:** three on the top (1 mm copper, 2 mm mask opening), added in KiCad like the logo. They aren't in
  the Stackup design.
- **QR code:** 9 mm, on the top beside the BM83, linking to github.com/PunderWorks/CANtina. It's a KiCad barcode
  object. Keep vias and parts 1 mm away from it.
- **Jumpers:** each sits by the connector it belongs to. TERM (J8) is between the two CAN connectors and the UART
  level (J10) is above the UART connector.
- All parts are on the top. The mounting holes are M3, 4 mm in from each edge (82 x 72 mm apart).

### Routing (2026-12-26)

- **Ground:** inner layer 1 is unbroken ground, with no traces. Traces cut the top pour into pieces, so every
  ground pad has its own via to that layer close by.
- **Power layer:** inner layer 2 is split between +3V3, +3V3_A, +3V7_BT and VSYS. VSYS is two pours. The gap
  between them, below U1, carries nearly all the +3V3 current, so keep it open.
- **USB:** D- uses channel 1 of the ESD chip (U3) and D+ channel 2, so the pair reaches the S3 without crossing.
  The S3's USB pins are fixed and can't be swapped to help the layout.
- **USB power:** VSYS from USB runs through about 60 mm of 0.8 mm trace on inner layer 2. That's fine for the
  bench, and loses about 0.08 V at 1 A.

### Fewer small parts, no test pads (2026-12-26)

- Resistors and capacitors went from 123 to 110: one ground-sense network per jack instead of one per channel,
  and no separate capacitor for the ADC's IOVDD (it shares DVDD's), no second 10 µF on the DAC's 3.3 V_A pins
  (TI's figure shows one each), and no 10 µF at the line driver (TI calls it optional).
- Test pads were removed. Probe at component pads instead. Changing the BM83's settings goes through the S3:
  the module's UART, mode and reset lines can be reached at their 1 kΩ resistors, but its 5 V input can't.

### License: MIT (2026-12-25)

The same as PunderCAN, CapabilitiesAPI and WirelessCAN.

### UART: 3 pins, with ground (2026-12-25)

DroidCANBridge's UART has no ground pin because its device is powered from the bridge. This board and its
controller have separate 5 V feeds, so without a ground wire the signal return would share wiring with
servo and amplifier current. The pin order and the PTC in the ground pin are DroidPowerSense's. The CAN
connectors are also 3-pin JST-XH, so label them clearly.

### Ground loops: differential inputs and a ground-sensing output (2026-12-25)

No transformers on the board. If hum remains on the prototype, try an inline isolator on the cable before
adding any.

- **Inputs:** each channel goes to the ADC as a pair, the signal and the jack's own sleeve. The sleeve
  reaches our ground through **1 kΩ** and 10 nF. The first plan was 10 Ω, which the simulation showed to
  be nearly useless with Amidala V2: V2 has 10 Ω in its own output ground, so the noise would split
  between the two and only 6 dB would be rejected.
- **One sleeve leg per jack (2026-12-26):** left and right share it. It drives both channels, 5 kΩ instead of
  10 kΩ, so 604 Ω, 2.2 nF and 22 µF in it match 1.2 kΩ, 1 nF and 10 µF on one channel. That sits between a
  source with no output resistance and Amidala V2's 470 Ω, so both get at least 29 dB.
- **Output:** a DRV632 as a difference amplifier. It adds the output jack's ground to our signal, so the
  amplifier hears the signal alone. One 10 kΩ and 10.5 kΩ pair senses that ground for both channels. Its sleeve reaches our ground through 100 Ω and 100 nF.
- **DC blocking capacitors** on the DRV632 inputs. The PCM5102A has no DC offset to block, but TI calls
  them required (SLOS681C, 9.3.5).
- **Firmware notes:** a 2 Vrms source fills half of the ADC's differential range, so set its gain to
  +6 dB. The output stage inverts both channels. The limiter must hold the output to -0.5 dBFS or less: the
  DAC's gain can be 6 % high (7 % for the automotive substitute; SLAS859C, 8.5), which at full scale would
  reach the DRV632's clipping limit.

### Power (2026-12-26)

VSYS is the higher of the 5 V input and USB, less one SS14 (0.55 V at most).

| Rail | Part | Output | Worst-case headroom, 4.75 V input | On USB at 4.4 V |
|---|---|---|---|---|
| +3V3 | TLV1117LV33 | 3.3 V | 0.85 V, needs 0.25 V at most at 0.35 A | 0.50 V |
| +3V3_A | AP2112K-3.3 | 3.3 V, about 95 mA of 600 mA | 0.85 V, needs 0.2 V at most at 300 mA | 0.50 V |
| +3V7_BT | TLV75801P, 47 kΩ / 8.2 kΩ | 3.59-3.82 V | 0.38 V, needs 0.13 V at most at 500 mA | 0.03 V: it follows the input down to about 3.7 V |

+3V3_A was going to be an LP5907, which is quieter. But it is specified for at most 10 µF on its output,
and the audio chips put about 45 µF there. The AP2112K does the same job on Amidala V2.

The BM83 accepts 3.2-4.2 V, so it still runs on weak USB. Microchip recommends a 2.93 V open-drain reset
chip when it isn't run from a battery (DS70005402H, 6.2): TLV803S.

### ESP32-S3 pins (2026-12-26)

| Use | GPIO | Note |
|---|---|---|
| ADC: I2C SDA, SCL, interrupt | 8, 9, 44 | |
| 24.576 MHz clock in | 11 | |
| ADC: bit clock, frame clock, data in | 16, 17, 15 | S3 is slave |
| DAC: bit clock, frame clock, data out | 14, 12, 13 | S3 is master |
| DAC mute, line driver mute | 38, 21 | Pull-downs: silent until firmware starts |
| BM83: bit clock, frame clock, data in | 5, 6, 4 | Separate from the DAC's, see below |
| BM83: UART out, UART in | 7, 10 | |
| BM83: reset, power button | 1, 2 | |
| BM83: boot mode (P3_4), supply enable | 42, 41 | Enable has a pull-down: off at power-up |
| CAN TX, RX | 48, 47 | |
| UART TX, RX | 39, 40 | |
| USB | 19, 20 | Fixed |
| Status LED | 18 | Pulses high for about 60 µs at power-up, harmless on an LED |
| Not usable | 35, 36, 37 | Used by the module's PSRAM |
| Left alone | 0, 3, 45, 46, 43 | Boot settings; 43 prints the boot log. 0 gets the boot button. |

- **The BM83 gets its own copies of the audio clocks.** Shared with the DAC, they would drive current into
  the BM83 while it is switched off. Firmware must release every BM83 pin, or hold it low, before cutting
  its power.
- GPIO 1-20 pulse at power-up (ESP32-S3 datasheet, Table 2-2), so mutes, CAN and the BM83's supply
  enable avoid them.

### Parts checked (2026-12-25)

| Part | Mouser | DigiKey | LCSC | JLCPCB |
|---|---|---|---|---|
| PCM1865DBTR | 8,002 | 1,856 | 518 | 518 |
| TLV320ADC5140IRTWR (fallback) | 4,021 | 0 | 636 | 636 |
| PCM5102APWR | 1,951 (2026-12-26) | 0 | 0 | 2 |
| DRV632PWR | 95 | 3,922 | 1,160 | 1,163 |
| ASFL1-24.576MHZ-EC-T oscillator | 3,698 | 4,210 | 59 | 72 |
| AP2112K-3.3TRG1 | 196,369 | 164,785 | not checked | 50,532 |
| NUP2105LT1G (jack ESD) | 2,213 | not listed | 181,050 | 181,835 |
| TLV75801PDBVR | 0 | 95,525 | 67,130 | 67,975 |
| TLV1117LV33DCYR | 29,264 | 101,502 | 88,975 | 89,154 |
| TLV803SDBZR | 12,214 | 20,219 | 18,990 | 18,990 |

Order by the full part number and the LCSC number in the BOM. LCSC and JLCPCB also list clones of the
AP2112K, TLV1117LV33, USBLC6-2SC6 and NUP2105L under the same part numbers.

**The PCM5102A is the supply risk.** Mouser's stock fell from 2,446 to 1,951 in a day, and only 1,113 of the
same chip in tubes (PCM5102APW) were at Mouser and DigiKey. Buy the prototype's early.

These substitutes are approved, in this order. They share its datasheet (SLAS859C), package, pinout, output
level and logic levels, so nothing else changes. U6's Value in the BOM lists them for the fab.

| Substitute | Difference | Mouser | DigiKey | LCSC |
|---|---|---|---|---|
| PCM5102APW | The same chip in tubes | 144 | 961 | 0 |
| PCM5102AQPWRQ1 | Automotive grade, 112 dB, gain error ±7 % instead of ±6 % | 660 | 375 | 0 |
| PCM5100APWR | 100 dB instead of 112 dB | 2,861 | 0 | 496 |
| PCM5100APW | The same, in tubes | 232 | 7,345 | 110 |

Stock is from 2026-12-26. For a larger run, recheck it and consider the PCM5100A, after comparing the two by
ear on a prototype.

The purchasing BOM is [production/bom/CANtina-bom.csv](production/bom/CANtina-bom.csv), exported with
`stackup bom PCB/stackup/board.kdl --locked -o PCB/production/bom/CANtina-bom.csv`. That command exits 1
because the 4 mounting holes have no part number. They aren't parts to buy. Every other line has one.

## Production files

Upload one set, for whichever fab makes the board:

| Fab | File | Use |
|---|---|---|
| PCBWay | [`CANtina.kicad_pcb.zip`](CANtina.kicad_pcb.zip) | The whole order in one file, as PCBWay's KiCad plugin makes it: Gerbers, drills, netlist, `PCBWay_bom.csv` and `PCBWay_positions.csv` |
| JLCPCB | `production/jlcpcb/CANtina_1_0.zip` | Gerbers and drills from the Fabrication Toolkit plugin |
| JLCPCB | `production/jlcpcb/CANtina_1_0_bom.csv`, `CANtina_1_0_positions.csv` | Assembly BOM (LCSC numbers) and placement file, with parts turned to match JLCPCB's library. Upload these, not `placement/`, to JLCPCB |
| Any other | `production/gerbers/CANtina-gerbers.zip` | Gerbers (Protel extensions; the inner layers are `GND.g1` and `PWR.g2`), drills, the job file and an IPC-D-356 netlist |
| Any other | `production/bom/CANtina-bom-assembly.csv`, `production/placement/CANtina-pos.csv` | BOM and placement for the 140 parts the assembler fits |

`production/bom/CANtina-bom.csv` is the full purchasing BOM, with the hand-fitted parts and mounting holes.
`production/misc/` (the STEP model, without the jacks, and the DRC report) stays local.

**Order settings:** 90 x 80 mm, 4 layers, 1.6 mm, ENIG, blue solder mask, white silkscreen, tented vias, assembly
on the top only. No filled or capped vias. Tell the assembler that parts overhang the edges, with the BM83 10 mm
past the top, so the rails must allow for them.

**JLCPCB has no stock (2026-12-26)** of the BM83SM1-00TB or the PCM5102APWR, and 1 of the SMAJ6.0A-13-F. Order
those in ahead, or supply them. JLCPCB does stock two substitutes: PCM5100APWR (C131154) for U6 and Vishay's
SMAJ6.0A-E3/61 (C553972) for D3.

**Check in the placement preview:** pin 1 on U1-U11 and X1, the bands on D1-D3 and D8's polarity, and the
position of J2-J5, U4 and U9.

**Fitted by hand:** the WAGO (J1), the JST-XHs (J6, J7, J9), the jumper headers (J8, J10) and their shunts (SH1,
SH2).

Regenerate everything after any board or KDL change, with KiCad 10 and both fabs' plugins installed:

```sh
python3 scripts/pcb/export_production.py
```

It reads the saved board and never changes it. It stops if DRC finds an error or an unrouted pad, if a zip lacks
a layer or a drill file, if an assembled part has no part number, or if the BOMs and placement files don't all
list the same parts. It also turns U6 for JLCPCB, because the Fabrication Toolkit's TSSOP rule misses U6's
footprint name. PCBWay's file is packaged by the plugin's own code, without its upload.

## Voltages that matter

| Node | Value | Limit | Source |
|---|---|---|---|
| ADC pin, 2.1 Vrms source plus 0.3 V of ground noise | -1.33 to 4.62 V | -1.7 to 5.0 V | Simulated; PCM1865 7.1 |
| DRV632 output at DAC full scale | ±2.84 V, ±2.94 V with 0.1 V of ground noise | -3.0 / +3.1 V | Simulated with exact DAC gain; DRV632 7.5 |
| DRV632 output at -0.5 dBFS, DAC gain 7 % high, 0.1 V of ground noise | -2.96 to 2.97 V | -3.0 / +3.1 V | Simulated; DRV632 7.5 |
| BM83 supply | 3.59-3.82 V | 3.2-4.2 V, 4.3 V absolute maximum | 0.55 V reference, 1 % resistors |
| Bluetooth enable, S3 in reset | 0 V through 10 kΩ | off below 0.3 V | TLV758P 5.5 |
| Mutes, S3 in reset | 0 V through 10 kΩ | DAC low below 0.99 V, DRV632 below 1.32 V | Datasheets |
| UART "5 V" level | 4.2-5.25 V | | VSYS, after the input diode |

## Simulations (2026-12-26)

From [scripts/spice/](../scripts/spice/), worst case over part tolerances. All checks pass. The DRV632, the
regulators and the diode are generic models built from datasheet limits.

| Check | Result |
|---|---|
| Input, 20 Hz to 20 kHz | Within 0.12 dB |
| Input ground-noise rejection, source with no output resistance | 33 dB at 60 Hz, 34 dB at 1 kHz, 29 dB at 10 kHz |
| Input ground-noise rejection, Amidala V2 | 37 dB at 60 Hz, 38 dB at 1 kHz, 36 dB at 10 kHz (6 dB with the first plan) |
| Output, 20 Hz to 20 kHz | Within 0.1 dB, gain -0.43 dB |
| Output ground-noise rejection | 38 dB at 60 Hz, 58 dB at 1 kHz, 36 dB at 10 kHz |
| VSYS while Bluetooth switches on, 4.75 V input | 3.79 V at the lowest, with an unrealistically instant start (4.12 V with the typical 0.5 ms); +3V3 needs 3.59 V |
| Bluetooth supply fall time after switch-off | 0.94 ms or more with up to 50 mA of load; Microchip asks for more than 0.64 ms |

**Not covered:** pulling the 5 V plug while Bluetooth is streaming. The supply can then fall faster than
Microchip's 0.64 ms, which is there to protect a flash write. The reset chip holds the module in reset
below 2.93 V. Firmware should send the module's power-off command before switching its supply off.

## Ground-loop options compared

With a shared ground, every audio cable closes a loop. The options behind the decision above:

| Where | Option | For | Against |
|---|---|---|---|
| Inputs | Differential: the ADC senses each jack's ground | Almost free | Rejection is limited by the source's output resistance. Simulated at 29-38 dB, against the ADC's own 56 dB typical. |
| Inputs | Transformers (e.g. Triad TY-250P) | Real isolation | Four at $6.50 each, about 18 x 23 mm apiece. The datasheet gives no distortion figure. |
| Output | Ground-sensing driver | Cheap, small. Simulated at 36 dB or more | Depends on 1 % resistors |
| Output | Transformers | Real isolation | Two, about $13; same size and distortion concerns |

## What the prototype must answer

Bring the board up in this order, on a current-limited 5 V supply:

- [ ] Unpowered: no shorts from VSYS, +3V3, +3V3_A or +3V7_BT to ground
- [ ] Reversed input: no current
- [ ] First power, 200 mA limit: +3V3 and +3V3_A at 3.25-3.35 V, +3V7_BT at 0 V. Note the idle current
- [ ] 24.576 MHz at R7 (`R_MCLK_MCU`), clean edges
- [ ] USB: the S3 enumerates and takes firmware
- [ ] Mutes stay low, with no pop on the output, through power-up, reset and power-down
- [ ] Bluetooth on: +3V7_BT at 3.59-3.82 V, and its reset released 120-280 ms later. Scope VSYS for the dip
- [ ] Bluetooth off: +3V7_BT takes more than 0.64 ms to fall, and stays near 0 V with the S3 running
- [ ] Input noise rejection with Amidala V2 and with an HCR vocalizer, against the simulated 29-38 dB
- [ ] 5 V pulled during Bluetooth playback, 50 times: the module still starts and remembers its phones

Then the questions behind the design:

- [ ] Both wired inputs, Bluetooth, mixing and CAN together with no dropouts
- [ ] The ADC's TDM output at 12.288 MHz: clean edges, and no slipped or swapped channels over hours
- [ ] The S3's second I2S port running from the external oscillator, in step with the ADC
- [ ] BM83 on the board's clock for hours, from 44.1 and 48 kHz sources, with no clicks
- [ ] An iPhone picks AAC
- [ ] The S3 switches the BM83 to receive after every power-up, and AAC is on
- [ ] The S3 loads the BM83's settings image and recovers from an interrupted load
- [ ] Hum with every ground shared, then with an inline isolator if needed
- [ ] End-to-end latency (no target set yet)
- [ ] XBee range while driving, with Bluetooth powered off, idle and streaming
