# USB ultrasonic scanner

[Download the whole kit](https://github.com/taylorrowser/ultrasonic-scanner/archive/refs/heads/main.zip). Unzip and upload Scanner/Scanner.ino to the Uno in Arduino IDE. Close Serial Monitor. Open index.html in desktop Chrome, select Connect USB and choose the Uno. No extra libraries or server required. Update both files together.

## Wiring

Unplug USB before changing wires. HC-SR04 trigger D9, echo D10. ULN2003 IN1–4 to D2–5 in order. Use the 5 V 28BYJ-48. Check supply capacity before sharing 5 V with the sensor. All grounds common. Optional ELEGOO IR module G ground, R 3.3 V, Y D8. [Receiver guide](https://wiki.elegoo.com/en/oshw-getting-started-%26-kits/irreceive-uno).

## Controls

1. Optional remote setup. Select Learn remote. Tap Previous, Next, 0, Play/Pause and FUNC/STOP once each when prompted. Verify each label with the motor locked. Pairing lives in RAM. Learn again after reset.
2. Select Align scanner. Tap Right once and watch the deck from above. If right moves the sensor left, use Swap left / right. Align by short taps with the −5° mark just left of center. Watch cable slack throughout. Do not force the deck or drive into a stop. No physical angle sensor is present.
3. Choose Set left or press 0. This assigns −5° at the current position. Start sweep or Play/Pause toggles automatic motion. Left and Right (Previous and Next) jog once per tap and repeat on hold. Release finishes the current small jog. Escape or FUNC/STOP stops. USB removal cuts power.
4. Watch both ends of the ±5° sweep. Pause and expand only after verifying travel against the marks and checking wire slack for the next range. Stages are ±5°, ±15°, ±30°, ±60°, ±90° and ±135°. Keep the sweep smaller if needed. Never run unattended.
5. Realign stops the sweep, clears the map and returns to −5° setup. Repeat alignment after reset or lost steps. Losing the browser heartbeat disarms motion after about 1.8 seconds.

## Reading the display

The line follows reported motor steps. The number is the current sensor-face distance. Select 1, 2 or 4 m to change the outer ring. Each new pass replaces the previous points it crosses. No echo clears the point. Angular mapping requires the sensor to rotate with the deck. Angles assume 2048 steps per revolution and can drift with gearing, missed steps and backlash. The plot omits the sensor-to-axis offset.

Designs.html is simulated. Radar.html supports only the previous three-reading test. For a hardware-free firmware logic check, run `c++ -std=c++17 tests/bench.cpp -o /tmp/scanner-test && /tmp/scanner-test`.
