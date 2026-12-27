# CANtina

An integrated stereo audio mixer for astromechs and other droids. It combines two wired sources, such
as an HCR vocalizer and Amidala V2's built-in audio, with Bluetooth audio, and feeds one amplifier. It
is controlled over UART or CAN bus.

<p align="center">
  <img src="PCB/assets/CANtina-v1.0-angle.png" alt="Render of the CANtina v1.0 board from the front at an angle, blue solder mask: USB-C, two CAN connectors, a UART connector and an orange-levered 5 V terminal along the front edge, two input jacks on the left, the output jack on the right, and the Bluetooth module at the back with its antenna past the board edge" width="54%">
  <img src="PCB/assets/CANtina-v1.0-front.png" alt="Render of the CANtina v1.0 board from above: IN 1 and IN 2 jacks on the left, OUT on the right, the Bluetooth module at the top, the ESP32-S3 in the middle, a QR code linking to this repository, and the PunderWorks logo" width="44%">
</p>

- **Inputs:** two stereo 3.5 mm jacks, plus Bluetooth audio
- **Output:** one stereo 3.5 mm jack to the amplifier
- **Mixing:** level, mute and automatic ducking for each source; reports when each source is playing
- **Control:** the PunderWorks CAN bus (DroneCAN) or UART. It also works on its own, with neither
  connected
- **Processor:** ESP32-S3, with a separate Bluetooth audio module

CANtina only mixes. It doesn't store or trigger sounds.

Status: the v1.0 board is designed, simulated and routed, and its production files are ready. It hasn't been
ordered or built, so the pictures above are renders. The requirements, decisions and results are in [PCB/README.md](PCB/README.md). There is no firmware yet.

## License

MIT. See [LICENSE](LICENSE).
