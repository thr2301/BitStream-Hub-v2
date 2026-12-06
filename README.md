# BitStream Hub v2

BitStream Hub is a distance and sound monitor built around a Raspberry Pi Pico 2 W. Two buttons select what to measure; a 128 × 64 OLED shows the readings, and a status LED identifies the active sensor. The same messages are printed to the MicroPython USB serial console.

Unlike the original **BitStream Hub** web dashboard, this version runs on the Pico itself. It does not use Wi-Fi, serve a JSON API, or require FastAPI or Chart.js.

<details>
<summary>Original web dashboard (previous version)</summary>

![Original BitStream Hub dashboard for selecting and plotting sound or distance readings](https://github.com/user-attachments/assets/4969ad1e-03c7-4dcd-afad-9da380a123d1)

</details>

[Firmware](./main.py) · [KiCad project](./beatStreamHub.kicad_pro) · [Schematic](./beatStreamHub.kicad_sch) · [PCB layout](./beatStreamHub.kicad_pcb) · [Fabrication ZIP](./gerbers.zip)

## Run it on the Pico

1. Check the module socket pinouts below **before applying USB power**. The firmware expects a 128 × 64 SSD1306-compatible I²C display.
2. Install [MicroPython for the Raspberry Pi Pico 2 W](https://micropython.org/download/RPI_PICO2_W/). Make sure the `ssd1306` module is available on the device. If `import ssd1306` fails, copy the [MicroPython SSD1306 driver](https://github.com/micropython/micropython-lib/tree/master/micropython/drivers/display/ssd1306) to the Pico as `ssd1306.py`.
3. Copy [main.py](./main.py) to the **root of the Pico’s filesystem**, then reset the board. The startup logo appears for two seconds. Press and release **Confirm** when prompted to open the menu.
4. The files for the KiCad are included in the folder bitStreamHub

If startup reports `OLED not found at I2C address 0x3C or 0x3D`, check the OLED’s power, ground, SDA, and SCL. The program scans I²C0 at 400 kHz and requires a display at one of those two addresses; it does not fall back to serial-only operation.

## Controls and indicators

| State | Controls and feedback |
| --- | --- |
| **Menu** | **Select** cycles through **Distance → Sound → Quit**. **Confirm** activates the highlighted choice. Both sensor LEDs are lit while waiting in the menu; neither sensor is sampling. |
| **Distance or Sound** | Only the active sensor’s LED is lit. Readings scroll on the OLED and print to USB serial. Press **Confirm** to stop sampling and return to the menu before choosing a different sensor. |
| **Quit selected** | The **Idle** LED lights. **Select** cancels and returns to the menu; **Confirm** stops the program and turns all three LEDs off. |
| **Stopped** | **Select** restarts the menu. **Confirm** halts the software until reset. The display prompt says “power off,” but the board and sensors remain powered. |

## What the readings mean

- **Distance (cm):** The firmware sends a 10 µs trigger on GP15, then switches the same pin to input and times the echo. It converts the round-trip time to distance assuming a sound speed of 343 m/s. A missing or overlong echo produces a timeout message, not a zero-distance reading.
- **Sound (dB and Hz):** Each reading uses 250 ADC samples from GP26. The displayed dB value is calculated from the **peak sampled voltage relative to 6 mV**; it is **not calibrated sound-pressure level (dB SPL)**. The Hz value is estimated from crossings of the sample mean and is most useful for a steady tone. The sensor’s DOUT pin is wired to GP22 but is not used by this firmware.

## Hardware setup

With USB power disconnected, fit the Pico 2 W to U1 and check each module against the socket table. U2, U3, and DS1 are **1×4, 2.54 mm carrier sockets**. The Grove cable needs a pin-matched adapter; its keyed plug does not mate directly with U2.

| Carrier socket | Pad 1 (square) | Pad 2 | Pad 3 | Pad 4 |
| --- | --- | --- | --- | --- |
| U2 · Grove Ultrasonic Ranger | GND | 3.3 V | NC | SIG |
| U3 · Waveshare Sound Sensor | 3.3 V | GND | AOUT | DOUT |
| DS1 · 0.96-inch I²C OLED | 3.3 V | GND | SCL | SDA |

**Check the labels on the actual modules before powering up.** Some four-pin OLEDs swap VCC and GND. Use 3.3 V-compatible modules and keep I²C pull-ups at 3.3 V. USB powers the Pico; `3V3(OUT)` on physical pin 36 supplies the peripherals.

<img width="1075" height="490" alt="image" src="https://github.com/user-attachments/assets/43cfd14b-45a7-4e72-a922-6acaab67746b" />

### Pico pin map

Use the **GPIO** column in MicroPython. The **header pin** column is for checking the physical board.

| Function | GPIO | Pico header pin |
| --- | --- | ---: |
| OLED data (I²C0 SDA) | GP0 | 1 |
| OLED clock (I²C0 SCL) | GP1 | 2 |
| Ranger signal (trigger and echo share one pin) | GP15 | 20 |
| Sound analog output (ADC0) | GP26 | 31 |
| Sound digital threshold output (wired, not read by firmware) | GP22 | 29 |
| Select button (SW1) | GP14 | 19 |
| Confirm button (SW2) | GP18 | 24 |
| Distance LED (D1) | GP17 | 22 |
| Sound LED (D2) | GP16 | 21 |
| Idle LED (D3) | GP13 | 17 |

The buttons are **active low**: enable the Pico’s internal pull-ups and read a low input as a press. The three 5 mm LEDs are **active high**, each with its own 330 Ω series resistor.

## PCB and fabrication

The board is **84 × 56 mm**. It has one copper layers, with **all traces and the ground pour on B.Cu and no vias**. 
Open the [project](./beatStreamHub.kicad_pro) in KiCad 10 to inspect or edit the design. For bare-board fabrication, use the [Gerber and drill ZIP](./gerbers.zip); the same outputs are available [unpacked](./gerbers/).

<img width="1063" height="659" alt="image" src="https://github.com/user-attachments/assets/464adbcf-90b1-4605-8fa4-e79d39cd6f48" />

## Testing
It is tested and worked perfectly on breadboard.

## Hardware references

- [Raspberry Pi Pico 2 W specifications](https://www.raspberrypi.com/documentation/microcontrollers/pico-series.html#pico2w-technical-specification)
- [Grove Ultrasonic Ranger](https://wiki.seeedstudio.com/Grove-Ultrasonic_Ranger/)
- [Waveshare Sound Sensor](https://www.waveshare.com/wiki/Sound_Sensor)
- [OLED screen](https://grobotronics.com/oled-module-0.96-128x64-i2c-white.html?sl=en&srsltid=AY6E960BEr5WqKFAH7z3HrmlUFCY1OTpXP9lkMmjrbuO7FibJvhG6NUc)

## TODO
Assembly the PCB and test it.

