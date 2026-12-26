# CANtina

An integrated stereo audio mixer for astromechs and other droids. It combines two wired sources, such
as an HCR vocalizer and Amidala V2's built-in audio, with Bluetooth audio, and feeds one amplifier. It
is controlled over UART or CAN bus.

- **Inputs:** two stereo 3.5 mm jacks, plus Bluetooth audio
- **Output:** one stereo 3.5 mm jack to the amplifier
- **Mixing:** level, mute and automatic ducking for each source; reports when each source is playing
- **Control:** the PunderWorks CAN bus (DroneCAN) or UART. It also works on its own, with neither
  connected
- **Processor:** ESP32-S3, with a separate Bluetooth audio module

CANtina only mixes. It doesn't store or trigger sounds.

Status: the circuit is designed and simulated, but not laid out or built. The requirements, decisions
and results are in [PCB/README.md](PCB/README.md). There is no firmware yet.

## License

MIT. See [LICENSE](LICENSE).
