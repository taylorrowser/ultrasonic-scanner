# USB ultrasonic scanner

[Open scanner in desktop Chrome](https://taylorrowser.github.io/ultrasonic-scanner/) · [Download source ZIP](https://github.com/taylorrowser/ultrasonic-scanner/archive/refs/heads/main.zip)

Unzip and open Scanner/Scanner.ino in Arduino IDE. Upload to an Uno R3 and close Serial Monitor. Open index.html in Chrome or use the hosted scanner. Select Connect USB. No Arduino libraries required.

## Print the scanner

[Download the X2D project](https://raw.githubusercontent.com/taylorrowser/ultrasonic-scanner/661658083446af9e7736788b1fafccd0c349f48c/hardware/print/Scanner-X2D.3mf) · [Illustrated assembly guide](hardware/guide/Scanner-guide.pdf) · [Hardware, CAD and replacement parts](hardware/)

Open the 3MF as a Bambu Studio project. The deck, base and three alternate shaft keys share one plate and one PLA color. Choose your filament, confirm the actual plate and 0.4 mm nozzle, then slice. The base has a 270° scale. The bench sketch below tests a small arc with the motor shaft free.

## Bench wiring

Unplug USB before wiring. HC-SR04 trigger D9, echo D10. ULN2003 IN1–4 to D2–5 in order. Use the 5 V 28BYJ-48. Check supply capacity before sharing 5 V with the sensor. All grounds common. Optional ELEGOO IR module G ground, R 3.3 V, Y D8. [Receiver guide](https://wiki.elegoo.com/en/oshw-getting-started-%26-kits/irreceive-uno).

## First run

Keep the motor shaft free. Learn remote prompts for Previous, Next, 0, Play/Pause and FUNC/STOP using distinct NEC keys. Test them with motion locked. Pairing is held in RAM. Skip pairing to use just the screen.

Enable jogs. Each tap commands about one degree. Check direction visually. On the bench, set the current position as the left test reference with 0. Play/Pause starts and pauses a ±5° sweep. Stop cancels motion. Disconnect and realign if the motor slips. Browser heartbeat loss disarms motion after about 1.8 seconds. Unplug USB to remove power.

Position is estimated from steps. Alignment uses a visible mark, never a mechanical stop. The sensor stays fixed for this test. The simulated 270° display in Designs.html does not authorize that travel on hardware. Radar.html supports the earlier three-reading sketch.
