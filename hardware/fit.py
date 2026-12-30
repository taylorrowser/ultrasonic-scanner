#!/usr/bin/env python3
"""Dry-fit the exported meshes, independent of the SCAD parameters. No slicer or I/O to hardware."""

from itertools import combinations, pairwise, product
from math import dist, hypot

import numpy as np
from manifold3d import Manifold as Solid
from manifold3d import Mesh

from build import LAYOUT, stl


def part(name):
    v, f = stl(name)
    m = Solid(Mesh(np.asarray(v, np.float32), np.asarray(f, np.uint32)))
    assert len(m.decompose()) == 1 and m.volume() > 0, name
    return m


def box(x, y, z, w, d, h):
    return Solid.cube((w, d, h)).translate((x - w / 2, y - d / 2, z))


def cyl(x, y, z, r, h):
    return Solid.cylinder(h, r, quality=144).translate((x, y, z))


def clear(label, a, b):
    overlap = (a ^ b).volume()
    assert abs(overlap) < 0.001, (label, overlap)


def layers():
    """Check successive 0.2 mm geometric sections, including sharp corners."""
    count = 0
    for name in sorted({name for items in LAYOUT.values() for name, _, _ in items}):
        solid = part(name)
        previous = None
        for layer in range(round(solid.bounding_box()[-1] / 0.2)):
            z = 0.2 * layer + 0.1
            section = solid.slice(z)
            assert not section.is_empty(), (name, z)
            if previous is not None:
                for island in section.decompose():
                    assert (previous ^ island).area() > 0.0001, (name, z, "floating")
                # Allow 2 microns for polygon approximation and rounding.
                excess = section - previous.offset(0.202, quality=40)
                assert excess.area() < 0.001, (name, z, "overhang", excess.area())
            previous = section
            count += 1
    print(f"{count} sections checked at 0.2 mm for floating islands and overhangs")


def track():
    base = part("base")
    deck = part("deck").translate((0, 0, 12.8))
    assert np.allclose(base.bounding_box(), [-54, -54, 0, 54, 41.3664, 12.8])
    assert np.allclose(deck.bounding_box(), [-37, -40, 12.8, 65, 35, 79.2])
    # All three pads must reach the same height. Seat their entire tops
    # within an unbroken annulus, including 0.8 mm of radial allowance.
    pads = base.slice(12.79).decompose()
    assert len(pads) == 3 and all(80 < pad.area() < 85 for pad in pads)
    band = cyl(0, 0, 12.8, 32, 0.3) - cyl(0, 0, 12, 27, 3)
    assert (band - deck).volume() < 0.001
    cap = base ^ box(0, 0, 12.7, 100, 100, 1)
    wide_cap = cap.slice(12.75).offset(0.8, quality=40)
    assert (wide_cap - band.slice(12.9)).area() < 0.001
    assert deck.min_gap(base, 1) < 0.001
    # Reserve the entire annulus during the sweep, including the wider
    # lower parts of the pads to 2 mm below the underside. The strap head
    # and cord knots must stay on top of the moving plate.
    swept = cyl(0, 0, 10.8, 32.5, 2) - cyl(0, 0, 10, 26.5, 4)
    upper_base = base ^ box(0, 0, 10.8, 100, 100, 3)
    assert (upper_base - swept - cyl(0, 0, 10, 13, 5)).volume() < 0.001
    keepout = swept + cyl(0, 0, 10.8, 13, 2)
    for x, y, w, d in [
        (0, -15.6, 33.4, 2.5),
        (32.6, -26.1, 1, 7.8),
        (59.4, 4.1, 1, 7.8),
        (-20, 31.8, 10, 1.2),
        (20, 31.8, 10, 1.2),
    ]:
        clear("underside cord or strap", keepout, box(x, y, 10.8, w, d, 2))
    print("Three integral glides, unbroken track and clear underside straps OK")


def drive():
    base = part("base")
    motor = cyl(0, 8, 4, 14, 19) + box(0, 23, 5, 14.8, 5, 16)
    for x in (-17.5, 17.5):
        motor += cyl(x, 8, 4, 3.5, 0.7) - cyl(x, 8, 3, 2.025, 3)
    motor += cyl(0, 0, 2.5, 4.5, 1.5)
    clear("tie lock", part("deck"), box(0, -15.6, 23, 25, 4, 4))
    for name, angle in (("gauge", 0), ("deck", 180)):
        m = part(name).rotate((0, 0, angle))
        clear("housing on " + name, motor, m)
        for x in (-16, 16):
            clear("tie slot", m, box(x, 15.6, -1, 1.2, 2.5, 8))
    # The unkeyed socket accommodates 2 mm drift in the hand test.
    clear("unkeyed shaft", base, cyl(0, 0, 6.3, 4.5, 10.5))
    # Measured from the ear seat. Check extremes of 10 +/-0.5 overall
    # projection and 6 +/-0.2 flat length at the largest shaft cross section.
    for i in (1, 2, 3):
        key = part("key" + str(i)).translate((0, 0, 3.2))
        clear("hex seat", key, base)
        assert key.min_gap(base, 1) < 0.001
        for length in (9.5, 10.5):
            for flats in (5.8, 6.2):
                tip = 16.8 - length
                shaft = cyl(0, 0, tip, 2.5, length)
                shaft -= box(0, 4.5, tip - 1, 8, 6, flats + 1)
                shaft -= box(0, -4.5, tip - 1, 8, 6, flats + 1)
                clear("shaft vs insert", key, shaft)
                clear("shaft vs base", base, shaft)
                assert 11.2 - 0.5 - tip >= 3.39
    print("Ear and shaft fit envelopes OK, >=3.4 mm engagement below lead-in")


def controller():
    deck = part("deck")
    # Map the standard R3 coordinates to the upright board. Check a
    # straight drop into both edge seats, including the header clearance.
    board = box(0, 19.2, 7, 53.34, 1.6, 68.58)
    for u, v in [(13.97, 2.54), (66.04, 7.62), (15.24, 50.8), (66.04, 35.56)]:
        x, z = v - 26.67, 75.58 - u
        board -= Solid.cylinder(6, 1.6).rotate((-90, 0, 0)).translate((x, 16, z))
    clear("upright Uno", deck, board)
    clear("vertical insertion", deck, box(0, 19.2, 7, 53.34, 1.6, 145))
    assert deck.min_gap(board, 1) < 0.001
    # Keep the bare edges clear of the digital and power header tails,
    # the barrel jack solder and the second ICSP header.
    for side, z in [(-1, 61.61), (1, 60.34)]:
        clear("header tails", deck, box(side * 24.13, 21.75, 11, 2.2, 3.5, 47))
        clear("front headers", deck, box(side * 24.13, 13.4, 10.5, 2.6, 10, 48))
        clear("upright thread", deck, box(side * 30.4, 21, z - 0.6, 1.4, 14, 1.2))
        clear("board thread", board, box(side * 24.13, 20, z - 0.6, 1.4, 16, 1.2))
        clear("thread behind board", deck, box(side * 24.13, 23, z - 0.6, 1.4, 10, 1.2))
    clear("ICSP solder", deck, box(19.56, 21.75, 53.7, 4.9, 3.5, 7.2))
    clear("barrel solder", deck, box(-23.37, 21.75, 64.5, 3, 3.5, 5))
    # Vertical plug and the first straight length of a 5 mm lead.
    clear("USB-B", deck, box(11.43, 12.65, 64, 17, 16, 55))
    clear("USB lead", deck, cyl(11.43, 12.65, 115, 2.5, 60))
    assert hypot(11.43, 12.65) < 17.1
    print("Upright Uno, edge seats, header clearance and vertical USB route OK")


def mounts():
    deck = part("deck")
    driver = box(46, -11, 10, 32, 29, 1.6)
    clear("driver", deck, driver)
    for x in (32.6, 59.4):
        for y in (-22.7, 0.7):
            # Only the two diagonally opposite lacing holes go through.
            z = -1 if (x < 46) == (y < -11) else 4
            clear("driver relief", deck, cyl(x, y, z, 0.9, 15))
            xx = x + (3 if x < 46 else -3)
            yy = y + (3 if y < -11 else -3)
            clear("driver solder tail", deck, cyl(xx, yy, 6, 1.0, 4))
    for x, y in [(32.6, -29.5), (59.4, 7.5)]:
        clear("return", deck, cyl(x, y, -1, 0.7, 16))
    # Both sides support a 45 x 35 mm mini. Check insertion at the upper
    # size limit, a continuous tie passage and the stepper plug feed.
    mini = box(0, -23, 32.6, 46, 36, 10)
    clear("breadboard and insertion", deck, box(0, -23, 32.6, 46, 36, 65))
    clear("breadboard vs driver", driver, mini)
    for x in (-20.5, 20.5):
        land = box(x, -23, 32.5, 4, 35, 0.1)
        assert (land ^ deck).volume() > 6
    clear("mini board cord", deck, box(0, -23, 27.6, 57, 1.2, 1.2))
    clear("motor plug before assembly", deck, box(23, -30.7, 5.2, 33, 8, 15))
    clear("motor wire exit", deck, box(18, -30.7, 13, 38, 4, 4))
    motor = cyl(0, -8, 4, 14.2, 19.5) + box(0, -23, 5, 15, 6, 16)
    clear("front ICSP pins to motor", motor, box(1.27, 13.25, 8, 8, 10.3, 7))
    clear("motor to mini board", motor, mini)
    # The pins point down into row 1, the barrels face out. There is no
    # separate transducer support and nothing printed in front of them.
    sensor = box(-1.27, -39.22, 42.45, 46, 1.6, 21)
    clear("sensor PCB", deck, sensor)
    for x in (-14.27, 11.73):
        face = Solid.cylinder(40, 8.3).rotate((90, 0, 0)).translate((x, -40.02, 52.45))
        clear("barrel and sound path", deck + mini, face)
    print("Driver, motor plug, mini rails, cord tunnel and forward sensor OK")


def jumper_routes():
    """Example centerlines in mm from one socket face to the other."""

    def arc(a, b, c, d):
        for t in np.linspace(0, 1, 25)[1:]:
            u = 1 - t
            yield np.array((u**3, 3 * t * u * u, 3 * u * t * t, t**3)) @ np.array([a, b, c, d])

    for pin, x, z, end, y, peak, offset, bend in [
        ("5V", -24.13, 37.48, -5.08, -29.35, 60, 0, -22),
        ("GND", -24.13, 34.94, 2.54, -26.81, 57, 1, -17),
        ("D9", 24.13, 36.464, -2.54, -29.35, 56, 1, -27),
        ("D10", 24.13, 39.004, 0, -31.89, 60, 0, -24),
    ]:
        a, b = (x, -0.1, z), (end, y, 51.2)
        top = (x * 0.65, -15, peak)
        yield (
            pin,
            [
                (x, 9.9, z),
                a,
                *arc(
                    a,
                    (x, -6 - 3 * offset, z),
                    (x * (1.04 + 0.12 * offset), -8 - 3 * offset, peak),
                    top,
                ),
                *arc(top, (x * 0.3, bend, peak), (end, y, peak), b),
                (end, y, 41.2),
            ],
        )


def leads():
    # Uno sockets face -Y, the breadboard sockets face up. Estimate a
    # relaxed path via 10 mm end housings and an arch above the mini.
    # Cover the 5V/GND readings and the D9/D10 bench configuration.
    deck = part("deck")
    mini = box(0, -23, 32.6, 46, 36, 10)
    for x, z, h in [(-24.13, 31.1, 7.7), (24.13, 35.1, 5.2), (24.13, 15.8, 10.3)]:
        plug = box(x, 2.9, z, 2.6, 14, h)
        clear("Uno jumper housing vs plastic", deck, plug)
        clear("Uno jumper housing vs mini", mini, plug)
    routes = list(jumper_routes())
    for pin, path in routes:
        a, b = path[0], path[-1]
        length = sum(dist(p, q) for p, q in pairwise(path))
        assert dist(a, b) < 49 and length < 78
        for x, y, z in path[1:-1]:
            # With a 1.4 mm wire, allow for the wide breadboard envelope.
            assert abs(x) > 23.7 or y > -4.3 or z > 43.3, (pin, x, y, z)
        print(f"{pin}: {dist(a, b):.1f} mm straight, {length:.1f} mm example route")
    for (pin, path), (other, neighbor) in combinations(routes, 2):
        spacing = np.linalg.norm(np.array(path)[:, None, :] - np.array(neighbor), axis=2)
        assert spacing.min() > 1.8, (pin, other)
    # Direct connector spacing from the digital row to the driver's IN pins.
    for i in range(4):
        a = (24.13, 9.9, 17.16 + 2.54 * i)
        b = (34.68, -1 - 2.54 * i, 20)
        assert dist(a, b) < 23
    print("D2-D5 to IN1-IN4 within 23 mm straight, check flexible leads at assembly")


def balance():
    """Static weight only, level deck, one reaction at each glide center."""
    # Use the centroids of the actual top contact patches. Take the distance
    # from the pivot to the closest side of their triangle. A load inside
    # that radius stays inside the triangle at *every* deck angle.
    pads = part("base").slice(12.799).decompose()
    centers = []
    for pad in pads:
        (p,) = pad.to_polygons()
        q = np.roll(p, -1, axis=0)
        areas = p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]
        centers.append(np.average((p + q) / 3, axis=0, weights=areas))
    assert len(centers) == 3
    a = np.array(centers)
    b = np.roll(a, -1, axis=0)
    cross = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
    assert np.all(cross > 0) or np.all(cross < 0), "pivot outside support triangle"
    radius = np.min(abs(cross) / np.linalg.norm(b - a, axis=1))

    # Reference grams, low/high trial grams, X and Y in deck mm.
    # Deck based on the X2D PLA Basic slice. Weight each deposited segment's
    # midpoint by its extrusion, with 1.75 mm filament at 1.26 g/cm³.
    # The other masses and locations are assumptions, not scale readings.
    loads = [
        (35.10, 30, 52, 6.97, -2.86),  # deck
        (34, 29, 40, 0, -8),  # stepper
        (25, 20, 30, 0, 15),  # upright Uno
        (7, 4, 12, 46, -11),  # ULN2003
        (12.75, 10, 17, 0, -23),  # breadboard
        (8.5, 7, 11, -1.27, -44),  # sensor
        (10, 5, 20, 11.43, 12.65),  # plug and supported stub
        (10, 6, 18, 10, 6),  # leads and ties
    ]
    values = np.array(loads)
    grams = values[:, 0]
    xy = values[:, 3:]
    center = np.average(xy, axis=0, weights=grams)
    nominal = np.linalg.norm(center)
    print(f"Static estimate {grams.sum():.1f} g at {center.round(2)} mm, {nominal:.1f} mm off-axis")
    # Test all mass extremes for four different wire placements. Pull on
    # the external cable can shift the reactions independently of gravity.
    trials = np.array(list(product(*values[:, 1:3])))
    worst = 0
    wire_positions = [xy[-1].copy(), (-10, 16), (25, 18), (30, -10)]
    for wire_position in wire_positions:
        xy[-1] = wire_position
        offsets = (trials @ xy) / trials.sum(axis=1)[:, None]
        worst = max(worst, np.linalg.norm(offsets, axis=1).max())
    assert max(nominal, worst) < radius
    print(
        f"Glide triangle radius {radius:.1f} mm, nominal reserve {radius - nominal:.1f} mm, "
        f"largest offset {worst:.1f} mm in {len(trials) * len(wire_positions)} trials"
    )


def sweep():
    base = part("base")
    deck = part("deck")
    for angle in range(-135, 136, 5):
        tick = cyl(0, -51, 2.45, 0.44, 0.75).rotate((0, 0, angle))
        clear("scale tick", tick, base)
        offset = 2 if angle <= 0 else -2
        mark = cyl(0, -51, 2.45, 0.44, 0.7).rotate((0, 0, angle + offset))
        assert (base ^ mark).volume() > 0.4
        if angle and angle % 45 == 0:
            n = abs(angle) // 45
            for i in range(n):
                dot = cyl((i - (n - 1) / 2) * 3, -42.8, 2.45, 0.8, 0.75)
                clear("angle dots", dot.rotate((0, 0, angle)), base)
    # Check the full range including both commanded endpoints. The
    # uninterrupted contact annulus is also checked analytically in track().
    for angle in range(-135, 136):
        clear("moving deck", deck.rotate((0, 0, angle)).translate((0, 0, 12.8)), base)
    clear("pointer notch", deck, cyl(0, -38.5, -1, 1, 6))
    assert max(hypot(x, y) for x, y, _ in stl("deck")[0]) < 73
    print("55 ticks, 12 recessed dots and 271 positions from -135 to +135 degrees OK")


if __name__ == "__main__":
    layers()
    track()
    drive()
    controller()
    mounts()
    leads()
    balance()
    sweep()
