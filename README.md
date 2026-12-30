# USB ultrasonic scanner

[Download the whole kit](https://github.com/taylorrowser/ultrasonic-scanner/archive/refs/heads/main.zip). Unzip and upload Scanner/Scanner.ino to the Uno in Arduino IDE. Close Serial Monitor. Open index.html in desktop Chrome, select Connect USB and choose the Uno. No extra libraries or server required. Update both files together.

## Wiring

Unplug USB before changing wires. HC-SR04 trigger D9, echo D10. ULN2003 IN1–4 to D2–5 in order. Use the 5 V 28BYJ-48. Check supply capacity before sharing 5 V with the sensor. All grounds common. Optional ELEGOO IR module G ground, R 3.3 V, Y D8. [Receiver guide](https://wiki.elegoo.com/en/oshw-getting-started-%26-kits/irreceive-uno).

## Controls

1. With the motor locked, try Previous, Next, 0, Play/Pause and FUNC/STOP. Verify the screen shows Left, Right, Set left, Play/Pause and Stop. If labels differ or show Unassigned, choose Learn remote and tap each requested button once. Learning pauses motion and preserves alignment. Custom keys last until reset. The screen and remote share one set of controls.
2. Select Align scanner. Watch the USB cable throughout. Tap Right and check the deck from above. Use Swap left / right if needed. Hold Left or Right to move freely during calibration. There is no angle limit until you set the reference. Never force the mechanism or drive into a stop.
3. Align visually at the far left −135° mark. Select Set left or press 0. Verify slack over the full path before starting. Play/Pause or Start sweep moves back and forth between −135° and +135°. Watch the first pass and stop if wiring pulls. Escape or FUNC/STOP stops. Removing USB cuts power.
4. Realign stops motion, clears the map and restores free alignment. Repeat after reset or lost steps. Losing the browser heartbeat disarms motion after about 1.8 seconds.

## Reading the display

The line follows reported motor steps. The number is the current sensor-face distance. Select 1, 2 or 4 m to change the outer ring. Each new pass replaces the previous points it crosses. No echo clears the point. Angular mapping requires the sensor to rotate with the deck. Angles assume 2048 steps per revolution and can drift with gearing, missed steps and backlash. The plot omits the sensor-to-axis offset.

Designs.html is simulated. Radar.html supports only the previous three-reading test. For a hardware-free firmware logic check, run `c++ -std=c++17 tests/bench.cpp -o /tmp/scanner-test && /tmp/scanner-test`.
