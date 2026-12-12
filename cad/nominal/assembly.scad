// Units mm. Back at z=0. The front face is the positive z side.
$fn=96;
total=34.756;
module cell(n,d,t,h,w) {
  ht=total-t;
  color([0.77,0.80,0.83]) difference() {
    cube([24,24,ht]);
    translate([w,w,ht-h]) cube([24-2*w,24-2*w,h+0.01]);
  }
  color([0.28,0.50,0.56]) translate([0,0,ht]) difference() {
    cube([24,24,t]);
    for (u=[0:n-1],v=[0:n-1])
      translate([24*(u+0.5)/n,24*(v+0.5)/n,-0.01]) cylinder(d=d,h=t+0.02);
  }
}
translate([0,0,0]) cell(3,0.650,1.000,31.756,0.800);
translate([24,0,0]) cell(3,0.650,1.000,31.756,0.800);
translate([48,0,0]) cell(3,0.650,1.000,31.756,0.800);
translate([72,0,0]) cell(3,0.650,1.000,31.756,0.800);
translate([0,24,0]) cell(6,0.450,1.000,31.756,0.800);
translate([24,24,0]) cell(10,0.350,1.000,31.756,0.800);
translate([48,24,0]) cell(6,0.450,1.000,31.756,0.800);
translate([72,24,0]) cell(10,0.350,1.000,31.756,0.800);
translate([0,48,0]) cell(3,0.650,1.000,31.756,0.800);
translate([24,48,0]) cell(3,0.650,1.000,31.756,0.800);
translate([48,48,0]) cell(3,0.650,1.000,31.756,0.800);
translate([72,48,0]) cell(3,0.650,1.000,31.756,0.800);
translate([0,72,0]) cell(6,0.450,1.000,31.756,0.800);
translate([24,72,0]) cell(10,0.350,1.000,31.756,0.800);
translate([48,72,0]) cell(6,0.450,1.000,31.756,0.800);
translate([72,72,0]) cell(10,0.350,1.000,31.756,0.800);
