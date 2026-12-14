// Wyze Cam v4 top-down stand for the Snapmaker U1 (clear top cover)
// The camera sits lens-down in a sleeve and looks straight down through
// the clear lid at the bed. The lens is held a few mm above the lid so
// vibration can't rub it on the plastic. Only the base plate (or the
// stick-on bumpers under it) touches the lid.
//
// Print flat, base plate down. No supports needed.
// All sizes in mm.

/* ---------- Camera (Wyze Cam v4) ---------- */
// Wyze lists the v4 as 2 x 2 x 2 3/8 in. Front face (lens face) = 2 x 2 in.
cam_w          = 50.8;   // front face width  (measure!)
cam_h          = 50.8;   // front face height (measure!)
cam_depth      = 60.3;   // front-to-back depth, 2 3/8 in
cam_corner_r   = 5;      // rounding of the body's vertical edges
lens_protrusion= 1.5;    // how far the lens sticks out past the front face (measure!)

/* ---------- Fit and clearances ---------- */
fit            = 0.4;    // clearance per side between camera and sleeve
lens_gap       = 3;      // air gap between lens and lid (Kevin: "small space")

/* ---------- Stand ---------- */
wall           = 2.4;    // sleeve wall thickness (6 perimeters at 0.4 nozzle)
sleeve_h       = 38;     // sleeve height above the plate; leaves the back (USB end) free
base_size      = 95;     // square footprint on the lid; bigger = steadier
base_corner_r  = 8;
window         = 40;     // opening under the lens; camera face rests on the ledge around it
window_r       = 4;

// Optional open side: set true if you keep the folding stand attached
// to the camera; that side of the sleeve is left open for it.
open_side      = false;
open_w         = 36;     // width of the opening on that side

// Recesses under the plate for stick-on bumpers (silicone or felt).
// Bumpers add their height to the lens gap.
bumper_d       = 10.5;
bumper_depth   = 1.0;    // set 0 for none
bumper_inset   = 12;     // from the plate edge to the bumper centre

// Small notches on the plate edges that line up with the lens centre,
// to help you put the lens over the bed centre.
align_notch    = 3;

$fn = 64;

/* ---------- Derived ---------- */
plate_t  = lens_gap + lens_protrusion;   // lens bottom sits lens_gap above the lid
in_w     = cam_w + 2*fit;
in_h     = cam_h + 2*fit;
out_w    = in_w + 2*wall;
out_h    = in_h + 2*wall;

module rrect(x, y, r, h) {
    linear_extrude(h)
        offset(r) square([x - 2*r, y - 2*r], center = true);
}

module plate() {
    difference() {
        rrect(base_size, base_size, base_corner_r, plate_t);
        // lens window
        translate([0, 0, -1]) rrect(window, window, window_r, plate_t + 2);
        // bumper recesses
        if (bumper_depth > 0)
            for (sx = [-1, 1], sy = [-1, 1])
                translate([sx*(base_size/2 - bumper_inset),
                           sy*(base_size/2 - bumper_inset), -0.01])
                    cylinder(d = bumper_d, h = bumper_depth + 0.01);
        // alignment notches on all four edges
        for (a = [0, 90, 180, 270])
            rotate(a) translate([base_size/2, 0, -1])
                rotate(45) cube([align_notch*1.414, align_notch*1.414, plate_t + 2], center = true);
    }
}

module sleeve() {
    translate([0, 0, plate_t])
    difference() {
        rrect(out_w, out_h, cam_corner_r + wall, sleeve_h);
        translate([0, 0, -1]) rrect(in_w, in_h, cam_corner_r, sleeve_h + 2);
        if (open_side)
            translate([out_w/2 - wall - 1, -open_w/2, -1])
                cube([wall + 2, open_w, sleeve_h + 2]);
    }
}

union() {
    plate();
    sleeve();
}
