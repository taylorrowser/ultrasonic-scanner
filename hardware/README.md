# Compact 270° USB ultrasonic scanner

**[Download Scanner-X2D.3mf](https://raw.githubusercontent.com/taylorrowser/ultrasonic-scanner/661658083446af9e7736788b1fafccd0c349f48c/hardware/print/Scanner-X2D.3mf) · [Illustrated assembly guide](guide/Scanner-guide.pdf)**

One plate, one PLA color, no supports. The 102 × 75 mm deck carries the Uno R3, mini breadboard with the sensor already plugged in, stepper and ULN2003 driver. One loose USB data cable goes to the computer. The 108 × 95.4 mm base holds the shaft still while the motor case turns the deck. Use a reversing scan only.

The base has a recessed 270° scale and three curved glides. No paper scale, bearings or counterweight are required. The [bench sketch](../Scanner/Scanner.ino) uses a left reference and a free shaft for a ±5° test. The full arc is a mechanical design target. It requires suitable motion limits in firmware and a cable check on the assembled unit.

## Print one X2D plate

1. Open **[Scanner-X2D.3mf](print/Scanner-X2D.3mf)** in Bambu Studio as a project. Keep the five parts where they are. The broad undersides of the base and deck face the bed so the sliding surface is continuous. The scale, pegs and key dots face up.
2. Choose the PLA preset for your spool. Bambu PLA Basic is the placeholder. Teal is a preview color. Confirm **X2D, 0.4 mm Standard nozzles** and the actual bed surface. Textured PEI is preselected. Use one filament for every part.
3. Select **Slice Plate**. Check for five pieces on the first layer and no support, brim, raft or tower. Then select **Print Plate** and match the filament to the loaded spool. The file contains an editable layout and printer settings. You generate toolpaths for your own printer.
4. Use the deck, base and **one** key. Keep the other two as spares. Remove stray plastic from the sliding faces, notch, rail tunnel and cord holes.

![Bambu Studio plate with the deck on the left, base on the right and three keys in front](guide/plate.png)

Allow **about 2 h 24 min and 66.7 g** for PLA Basic or **2 h 45 min and 65.7 g** for Generic PLA. Those are total slicer estimates. Allow extra filament for startup and a little more time for calibration and cooling. Check your local estimate after choosing the spool.

The X2D project uses the 0.20 mm Standard preset with three walls, 15% gyroid and by-layer printing. Fixed layers keep the sliding faces, board seats and keys at their intended heights. The adaptive trial shifted the top surfaces and took longer.

### Other files

- [Portable plate 01](print/01-compact-270.3mf) has the same five pieces as geometry only. Import at 100% in millimeters if using another slicer.
- [Plate 00](print/00-motor-fit.3mf) is an optional small motor gauge and key test. Skip this to print the whole mechanism in one job.
- [Six individual STLs](stl/) cover replacements and the optional gauge. See page 6 of the guide for the estimated 26.8 × 23.4 mm driver hole spacing and 46.6 mm breadboard clearance.

## Assemble with USB disconnected

Gather a 2.5 × 150 mm nylon tie for the stepper, five pieces of soft nonconductive cord under 1 mm thick, an extra cord for slack, and a flexible USB-B data cable. A nonslip mat helps keep the base still. Keep the large breadboard, battery, barrel power module and servo aside.

Face the V notch toward you. Right and left below are from this position. The front of the motor has the blue wire cover.

1. **Test the shaft.** Starting with one dot, slide each key gently over the metal flats. Use the closest free fit. The three openings are nominally 5.15 × 3.15, 5.35 × 3.35 and 5.55 × 3.55 mm. Do not force a key. Remove it before installing the motor.
2. **Stepper motor.** Before the driver goes in, unplug the motor by gripping the white connector. Turn it so its long edge stands upright and feed it through the large pointed window from between the rails out to the right. If your connector is larger, loop the lead around the front of the right rail above the deck. Pre-thread the nylon tie under the deck between the narrow motor slots. Lower the inverted 5 V 28BYJ-48 onto the two pegs with its shaft through the big hole. Keep the wire cover toward the notch. Fasten over the can with the lock on top. Trim the tail.
3. **Driver.** Place the yellow ULN2003 on the four low corner posts, inputs to the left and LEDs to the right. Tie the front-left and back-right holes individually to the nearest outside slots. Tie on top and keep the solder tails clear. Reconnect the white motor plug. Leave the black jumper in place.
4. **Uno.** Slide the edge opposite the USB jack into the two shallow seats, component side facing you and USB up. Loop cord through each of the two upper board holes and its adjacent post. Keep the cord off the reset button and headers. Connect the longer control jumpers directly as below. Loop any slack loosely behind the Uno using the left rear slots when possible.
5. **Mini breadboard.** Feed a cord through both small side tunnels above the motor. Rest the 45 × 35 mm mini board across the rails with its long groove over the cord path. Keep the HC-SR04 plugged into four separate groups at the front edge, pins down and barrels pointing out. Secure the cord across the groove and tie outside the rail. If the sensor rocks, reseat it before moving. Keep both faces clear. Connect the short jumpers before tightening the cord if access is easier.
6. **USB.** Raise a relaxed loop from the top socket. Support the far end above the pivot with slack for the full arc. Keep the cable clear of the sensor and the rear wiring. Allow a clear circle of at least 180 mm around the pivot, plus extra room for the actual USB cable. No cable or lock may hang into the sliding track.

## Keep the test wiring

| Connection | Uno | Route |
| --- | --- | --- |
| HC-SR04 VCC / GND | 5V / GND | Short red / black leads to the corresponding five-hole groups |
| HC-SR04 TRIG / ECHO | D9 / D10 | Short yellow / green leads to the other two groups |
| ULN2003 IN1 / IN2 / IN3 / IN4 | D2 / D3 / D4 / D5 | Four longer male-to-female jumpers directly between boards, female ends on the driver |
| ULN2003 – / + | Common GND / regulated 5 V | Separate power pair, only after the power check below |

Follow the printed labels on your boards. On the mini breadboard each group of five on one side of the middle groove is connected. Keep VCC, GND, TRIG and ECHO in **four distinct groups**. You can move a jumper to a nearer unused hole in its own group. The opposite side of the groove is electrically separate.

The four sensor connections span about 44–48 mm straight between sockets. The sample routes curve up over the board and measure about 74–77 mm from socket face to socket face, allowing 10 mm at each end for the plug housings. Exclude the bare metal that disappears into the sockets when checking your leads. Leave slack and use a longer lead if one pulls. The eight signal and sensor jumpers are shown in the guide. Motor power leads are omitted in the drawings.

### Motor power check

Start with the electronics off the base, with the USB connection unplugged before any wiring change. For a one-cable trial, first verify your USB port or powered data hub, Uno and cable can carry the combined load. The [Uno USB protection limit](https://store.arduino.cc/products/arduino-uno-rev3/) does not establish available motor current. The [5 V motor data sheet](https://cdn.sparkfun.com/assets/8/e/0/8/e/step-motor-5v-28byj48-datasheet.pdf) specifies 50 Ω per winding ±7%. Two energized windings at the low-resistance limit would draw about 215 mA at 5 V before the driver voltage drop. Add the Uno, sensor and driver load. Actual current, voltage sag and motor torque have to be checked on the hardware.

For the USB-powered bench test, a free hole in the sensor's 5V group feeds the driver's marked + pin. Use the adjacent Uno GND socket for the marked – pin. Check polarity and use the two exposed supply pins. Keep 9 V away from this 5 V motor and never power it from a digital pin. Stop if the board resets, the motor struggles or components heat unexpectedly. If USB is insufficient, test the driver separately with regulated 5 V, its positive disconnected from Uno 5V and its ground shared with the Uno. Keep that two-cable test stationary.

## Center and sweep

1. **Leave the key out and disconnect USB at the computer.** Center the deck on the three glides on a hard, level surface. With the cable still attached at the Uno and loosely supported overhead, move the unkeyed deck gently through the intended arc. Keep the motor shaft centered in the empty socket. Check for a flat seat, free motion, slack cable and clear wiring. The unkeyed deck can lift or slide sideways, so steady it by hand.
2. Lift off the deck. Put the chosen key in the base dots up. Align its flats to the shaft above the base. Choose the nearest of six hex positions to center and lower the deck gently. All three glides must carry the weight. To remove a key, first lift off the deck and push through the base from below with a blunt stick.
3. **Never twist the keyed deck by hand.** With firmware that uses a center reference and limits both directions, jog the V notch over the center arrow and set software zero. The free-shaft bench sketch uses the left limit instead. View the notch from the front below the breadboard. The case turns opposite the direction of the free shaft on the bench. The scale has 5° marks and longer ticks every 15°. One, two and three dots mark 45°, 90° and 135° on both sides. There are no physical stops or automatic homing.
4. Try ±5° slowly. Check return to center after reversals from the same approach direction. If it lags, check backlash in the key and gearbox, glide friction and cable pull. Increase to ±30°, ±60°, ±90°, ±120° and finally **±135°** only if the USB loop stays relaxed, the base stays put and the notch returns reliably to zero. Use gentle starts and reversals. Stop for rocking, binding, cable pull, lost steps or drift. Re-center after a reset or stall. **Reverse at the endpoints. Never continue in one direction.**

For mapping, the model places the HC-SR04 faces about 52 mm ahead of the axis and their centers about 65 mm above the table. Measure the assembled offsets before calibrating. See the [bench instructions](../README.md#first-run) before applying power.

## Balance and travel

On a level surface the estimated 142 g moving assembly balances roughly 6.7 mm from the shaft, toward the driver and sensor. The triangle through the three glide centers reaches at least 14.2 mm from the shaft in every direction. That leaves about **7.6 mm of static margin** throughout the sweep. Gather spare wire toward the left rear. Start without a counterweight.

[The balance calculation](fit.py) uses the top contact patches from the base STL. The X2D PLA Basic slice estimates a 35.10 g deck centered at (+6.97, −2.86) mm relative to the shaft, weighting each deposited segment by extrusion. Reference weights are [34 g for the stepper](https://www.nettigo.eu/products/small-stepper-motor-64-steps-5v), [25 g for the Uno](https://store.arduino.cc/products/arduino-uno-rev3/), [12.75 g for a mini board](https://tinycircuits.com/products/mini-breadboard) and [8.5 g for the sensor](https://www.handsontec.com/dataspecs/sensor/SR-04-Ultrasonic.pdf). The driver is estimated at 7 g, the plug and short cable section at 10 g and wiring with ties at 10 g. None of these are scale readings of your components.

Across 1,024 combinations of trial masses and wire placements, the largest modeled offset was 12.4 mm. The most lopsided trial leaves about 1.8 mm of margin. This static check assumes a level base and no external force on the cable. USB stiffness, friction, stepper torque and backlash still need a bench test. The USB socket shifts about 31.5 mm in a straight line from its neutral position to either endpoint while turning 135°. Support the lead overhead and leave it free to bend and untwist. A long cable can still pull on the upright board.

## Rebuild and check

Run in this folder with Python 3.10 or later and assertions enabled. No build step is needed to print the supplied project.

```sh
python3 build.py --check
python3 fit.py
python3 x2d.py --check
```

The first checks the STLs and two portable plates with the Python standard library. The second needs NumPy and manifold3d. The last compares each embedded mesh with its STL, then uses Bambu Studio to reopen the project in a clean settings directory and slice it offline. Run `python3 -m unittest test_x2d` to test the mesh comparison without a slicer.

Reference dimensions in [fit.py](fit.py) are independent of the CAD parameters. The tests cover mesh integrity, 3MF content and placement, 0.2 mm sections, surface angles, mechanical clearances, lead routes, the track, static balance, 55 recessed ticks and 271 deck positions at 1° intervals from −135° to +135°. Board dimensions are based on the [Uno R3 reference](https://docs.arduino.cc/hardware/uno-rev3/), an [HC-SR04 drawing](https://akizukidenshi.com/goodsaffix/hc-sr04_v20.pdf) and photo estimates for the driver.

To rebuild from [scanner.scad](scanner.scad), run `python3 build.py` with OpenSCAD and its Manifold backend on your path. Follow with `python3 x2d.py` to regenerate the editable project. Use `--help` for executable and preset directory options. The X2D export script reads the installed Bambu presets, loads both standard nozzle definitions, and saves twice so Studio records all five plate assignments.

### Verification

Bambu Studio 2.9.1.70 reopened the saved project without external profile overrides. It sliced 332 layers with one filament, zero filament changes and no plate warnings. A separate test with automatic supports enabled at 45° generated no support paths. The CLI reported `T65279` and `T65535` in the stock X2D shutdown sequence on both this plate and a separate stock-settings test. The machine templates are unchanged. Review any warning shown by your local slicer before printing.

The CAD and slicing checks do not establish physical fit, print time, motor torque, USB power margin or cable freedom. Verify those on your hardware.
