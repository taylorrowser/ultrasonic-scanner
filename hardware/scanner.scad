// Compact USB scanner. Every export is in its bed orientation, in mm.
// The sensor plugs into the mini breadboard and points along -Y.
// Put the motor shaft at the origin. Its case rotates with the deck.
part = "assembly"; // [assembly,base,deck,key1,key2,key3,gauge]
explode = 0;
turn = 0; // [-135:5:135]
$fn = 72;
eps = 0.04;

// The three glide lands are part of the base. Their narrow tops slide
// against the continuous underside of the deck. Nothing is trapped inside.
floor_h = 3.2;
scale_r = 54;
half_sweep = 135;
race_r = 29.5;
plate = 4;
deck_z = 12.8;
key_h = 8;
key_af = 16;
key_z = deck_z + plate - 5.6 - key_h;
key_top = key_z + key_h;
hub_r = 12.4;
shaft_d = 5;
shaft_flats = 3;
key_deltas = [0.15, 0.35, 0.55];  // total, not per wall
ear_pitch = 35;
motor_offset = 8;
motor_pin = 3.5;

module at(x,y,z=0) { translate([x,y,z]) children(); }

module rr(w,d,r) {
    hull() for (i=[-1,1],j=[-1,1]) at(i*(w/2-r),j*(d/2-r)) circle(r=r,$fn=32);
}
module pad(w,d,h,r=1) { linear_extrude(h) rr(w,d,r); }
module bore(d,h) { at(0,0,-eps) cylinder(d=d,h=h+2*eps); }
module hex(af,h,flare=0) {
    cylinder(d1=af/cos(30),d2=(af+2*flare)/cos(30),h=h,$fn=6);
}

function arcpoint(r,a) = [r*sin(a),-r*cos(a)];
module index_foot() {
    // A straight chord across the unmarked rear makes a flat datum.
    // Make the arc and the foot a single profile, including the bevel.
    end = half_sweep + 5;
    module profile(r) {
        polygon([for (a=[-end:1:end]) arcpoint(r,a)]);
    }
    hull() {
        linear_extrude(0.2) profile(scale_r-0.4);
        at(0,0,0.6) linear_extrude(floor_h-0.6) profile(scale_r);
    }
}
module index_ticks() {
    for (a=[-half_sweep:5:half_sweep]) rotate([0,0,a]) {
        length = a==0 ? 10 : a%15==0 ? 7 : 3.8;
        width = a%45==0 ? 2 : a%15==0 ? 1.6 : 1.2;
        at(0,1.6-scale_r+length/2,floor_h-0.8) pad(width,length,1,0.4);
        // From either side of center, read one, two or three recessed
        // dots at 45, 90 and 135 degrees with a single filament.
        if (a!=0 && a%45==0) {
            n = abs(a)/45;
            for (i=[0:n-1]) at((i-(n-1)/2)*3,-42.8,floor_h-0.8)
                cylinder(d=2,h=1,$fn=36);
        }
    }
    at(0,-41.2,floor_h-0.8) linear_extrude(1)
        polygon([[0,0],[-3,-4.6],[3,-4.6]]);
}
module glide() {
    // Radiused ends and a broad foot under each 3 mm wide contact.
    // Hull only adjacent slices so the contact follows a circle.
    module node(a) {
        p = arcpoint(race_r,a);
        at(p.x,p.y,floor_h-eps)
            cylinder(d1=8,d2=3,h=deck_z-floor_h+eps,$fn=36);
    }
    for (a=[-24:4:20]) hull() { node(a); node(a+4); }
}
module base() {
    difference() {
        union() {
            index_foot();
            for (a=[60,180,300]) rotate([0,0,a]) glide();
            at(0,0,floor_h-eps) cylinder(r=hub_r,h=key_top-0.6-floor_h+eps);
        }
        index_ticks();
        at(0,0,key_z) hex(key_af+0.5,key_h);
        at(0,0,key_top-1.2) hex(key_af+0.5,0.64,0.64);
        bore(8,key_h); // push the insert out from underneath with a blunt stick
    }
}
module key(which) {
    delta = key_deltas[which-1];
    // The flatted bore has a short lead-in. The dot face goes up.
    module socket(h,flare=0) {
        d = shaft_d+delta;
        f = shaft_flats+delta;
        intersection() {
            cylinder(d1=d,d2=d+2*flare,h=h);
            linear_extrude(h,slices=1,scale=[1,1+2*flare/f]) square([10,f],center=true);
        }
    }
    difference() {
        union() {
            // Keep the radial growth at a vertex below the layer height.
            hex(key_af-0.64,0.4,0.32);
            at(0,0,0.4) hex(key_af,key_h-0.4);
        }
        at(0,0,-eps) socket(key_h+2*eps);
        at(0,0,key_h-0.5) socket(0.5+eps,0.5+eps);
        for (i=[0:which-1])
            at((i-(which-1)/2)*2.6,5.3,key_h-0.6) cylinder(d=1.6,h=1);
    }
}
// The same seat is printed on the fit gauge and on the live deck.
module motor_cuts() {
    bore(12.4,plate);
    // Ear lands stay flat while the rolled can edge hangs into this relief.
    at(0,motor_offset,plate-1.0) cylinder(r=14.8,h=1.2,$fn=96);
    for (s=[-1,1]) at(s*16,15.6,-eps) pad(2.8,5,plate+2*eps,0.8);
}
module ear_pegs() {
    for (s=[-1,1]) at(s*ear_pitch/2,motor_offset,plate-eps) {
        cylinder(d=motor_pin,h=2.6+eps);
        at(0,0,2.6+eps) cylinder(d1=motor_pin,d2=motor_pin-1,h=0.6);
    }
}
module gauge() {
    difference() {
        at(0,6) pad(45,32,plate,5);
        motor_cuts();
    }
    ear_pegs();
}

// The USB socket faces up. Its cable can rise directly from the board.
// Place the two keyed recesses under the short edge opposite the USB.
uno_y = 20; // back of the PCB
uno_z = 7;  // ledge height
driver_x = 46;
driver_y = -11;
driver_dx = 13.4;
driver_dy = 11.7;
board_lift = 6;
mini_y = -23;
mini_z = 32.6;
mini_width = 46.6; // clear between raised side guides

// Support-free transverse passage. The two roof slopes are steeper
// than 45 degrees. No unsupported horizontal ceiling or flat bridge.
module thread_eye(length,width=3.6,stem=2.6) {
    a = width/2;
    rotate([90,0,0]) linear_extrude(length,center=true)
        polygon([[-a,0],[a,0],[a,stem],[0,stem+1.3*a],[-a,stem]]);
}
module uno_cradle() {
    for (x=[-17.3,8]) at(x,uno_y-1.2,plate-eps) difference() {
        pad(5.2,8,uno_z+1.8-plate+eps,1.2);
        at(-3.5,-1.2,uno_z-plate+eps) cube([7,2.4,5]);
    }
    // Two straight L-shaped uprights bear on the bare board edges.
    // Their middle stays open for connector tails, including the ICSP
    // row next to the right-hand hole. Cord loops through the PCB and
    // the neighbouring upright. The shallow feet hold the lower edge.
    for (side=[-1,1]) {
        z = round((uno_z+68.58-(side<0 ? 13.97 : 15.24))*5)/5;
        at(side*29.8,uno_y,plate-eps) difference() {
            linear_extrude(z+4.8-plate+eps) union() {
                at(0,3.2) rr(8.2,6.4,0.5);
                at(side*1,0) rr(7,6.8,1.0);
            }
            at(side*0.6,1.5,z-plate+eps-1.6) thread_eye(13,3.4,2.6);
        }
    }
}
module driver_posts() {
    // Keep the two outer edges under each corner. Recess the inboard
    // quadrant so nearby header and LED solder tails can hang freely.
    for (sx=[-1,1],sy=[-1,1])
        at(driver_x+sx*driver_dx,driver_y+sy*driver_dy,plate-eps) difference() {
            pad(7.4,6.8,board_lift+eps,1.6);
            at(-sx*2.5,-sy*2.5,1.6+eps) pad(5.8,5.8,board_lift,0.6);
        }
}

module driver_holes() {
    // Only the front left and back right cords pass through the deck.
    // The two unused posts are relieved above a solid running surface.
    for (a=[-1,1]) {
        at(driver_x+a*driver_dx,driver_y+a*driver_dy,-eps)
            pad(4.6,4,plate+board_lift+2*eps,1.4);
        at(driver_x+a*driver_dx,driver_y+a*18.5,-eps)
            pad(6,2.6,plate+2*eps,1);
        at(driver_x-a*driver_dx,driver_y+a*driver_dy,plate)
            pad(4.6,4,board_lift+eps,1.4);
    }
}

// The breadboard itself spans the motor. There is no printed ceiling.
// Scallops admit the motor ears from above. Pass one soft cord across
// the central breadboard trench and back through both pointed tunnels.
module mini_rails() {
    for (side=[-1,1]) difference() {
        union() {
            // Stop short of the Uno so the plug housings have room.
            at(side*22.3,mini_y+0.6,plate-eps) pad(8.2,30.8,mini_z-plate+eps,1.8);
            at(side*(mini_width/2+1.5),mini_y-2,mini_z-eps)
                pad(3,18,3.2+eps,0.9);
        }
        at(side*ear_pitch/2,-motor_offset,plate-0.5)
            cylinder(r=5.1,h=mini_z+4);
        at(side*16,-15.6,plate-0.5) pad(7.6,9,mini_z+4,1.8);
        at(side*22,mini_y,mini_z-5.6) rotate([0,0,90]) thread_eye(14,3.4,2.0);
        // Feed the motor plug through the right rail before seating the motor.
        if (side>0) at(22,-30.7,4.6) rotate([0,0,90]) thread_eye(14,10,15.6);
    }
}

// A continuous 27–32 mm radius band under the deck rides on the base.
module outline(inset=0) {
    hull() for (p=[[-24,-29,11],[-26,24,11],[25,24,11],[54,6,11],
                   [54,-25,11],[37,-28,12]])
        at(p.x,p.y) circle(r=p.z-inset);
}
module blank() {
    hull() {
        linear_extrude(0.2) outline(0.4);
        at(0,0,0.6) linear_extrude(plate-1.2) outline();
        at(0,0,plate-0.2) linear_extrude(0.2) outline(0.4);
    }
}
module deck() {
    difference() {
        union() {
            difference() { blank(); rotate([0,0,180]) motor_cuts(); }
            rotate([0,0,180]) ear_pegs();
            uno_cradle();
            driver_posts();
            mini_rails();
        }
        driver_holes();
        // Rear cord anchors for surplus wiring, outside the glide path.
        for (side=[-1,1],x=[16,24])
            at(side*x,31.8,-eps) pad(4.4,2.6,plate+2*eps,1);
        at(0,-40.2,-eps) linear_extrude(plate+2*eps)
            polygon([[-3,0],[3,0],[0,4.2]]);
    }
}
module assembly() {
    base();
    at(0,0,key_z+explode*0.48) key(2);
    rotate([0,0,turn]) at(0,0,deck_z+explode) deck();
}

if (part=="assembly") assembly();
else if (part=="base") base();
else if (part=="gauge") gauge();
else if (part=="key1") key(1);
else if (part=="key2") key(2);
else if (part=="key3") key(3);
else if (part=="deck") deck();
else assert(false,str("Unknown scanner part: ",part));
