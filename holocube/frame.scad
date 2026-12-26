// Printed frame for six 160 x 160 mm P2.5 panels. Needs a 220 mm print bed and supports.
// Measure your panels first and change these two numbers if they differ.
panel = 160;       // panel width and height
depth = 15;        // panel thickness

fit = 0.4;         // clearance around each panel
ledge_w = 4;       // lip the panel back sits on (stick it there with foam tape)
ledge_t = 3;
bar = depth + ledge_t;
outer = panel + 2 * bar;   // 196 mm; matches HALF = 98 in cube.py
open = panel + fit;

module along_axes() {
  children();
  rotate([0, 90, 0]) children();
  rotate([90, 0, 0]) children();
}

union() {
  difference() {
    cube(outer, center = true);
    along_axes() cube([open, open, outer + 1], center = true);
  }
  along_axes() for (side = [-1, 1])
    translate([0, 0, side * (outer / 2 - depth - ledge_t / 2)])
      difference() {
        cube([open + 1, open + 1, ledge_t], center = true);
        cube([open - 2 * ledge_w, open - 2 * ledge_w, ledge_t + 1], center = true);
      }
}
