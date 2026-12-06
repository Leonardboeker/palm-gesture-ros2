# What I want to sense, and what data I need

Task point 5: *Define what you want to sense and what kind of data you want. What do you need a point cloud for? Be explicit.*

## Context: my thesis in one paragraph

I build free-form timber parts from flat boards. Each board is read first (outline, grain direction, end-grain rings, knots),
a finite-element analysis of the target form gives its stress lines, and plates are cut from the boards so that their grain
runs along those stress lines. A robot cuts the plates with mitered edges, they are folded and glued into a body, and the
robot then mills the body's surface to the target shape ("levelling").

So the sensing has two moments: **reading the raw board** before cutting, and **reading the glued body** before levelling.

## What I sense, which sensor, which data

| What | Why I need it | Sensor | Data type | Point cloud? |
|---|---|---|---|---|
| Board outline (length, width, wane edge) | where plates can be placed on the board (nesting) | RGB camera from above, with printed scale markers | 2D image → closed polygon in mm (board frame) | no |
| Grain direction on the face | the core rule: grain along the stress lines (deviation ≤ 10° inside a plate) | RGB camera, raking light helps | image → grid of tiles `[x_mm, y_mm, angle_deg, coherence]`, 25 mm tiles | no: grain is a texture, depth does not see it |
| End-grain rings and pith | whether the rings stand or lie across the plate, which sets the stiffness across the grain (E_R vs E_T) | RGB photo of each end face | ring angle (deg), pith position (x, y mm), class quarter/rift/flat | no |
| Knots, cracks | a knot on a joint edge or in a tension zone rejects that plate position | RGB camera | list of circles / polylines `[x_mm, y_mm, dia_mm, face]` | no |
| Board thickness and its variation | wall thickness after levelling must stay ≥ 25 mm; one board measured 56.1 mm at one end against a mean of 49.5 mm | today: end photo; better: depth | single numbers per position along the board, or a height map | **yes** (or a height map), see below |
| Board warp (cup, bow, twist) | a warped board does not lie flat on the saw table; the cut and the miter angle depend on it | depth sensor / laser line | point cloud → fitted surface, deviation from plane in mm | **yes** |
| Board position on the robot table | the robot must cut where the plan says, in the robot's frame | depth sensor or touch-probing of known points | 6-DoF pose (x, y, z, rx, ry, rz) of the board frame | **yes** (or probing) |
| Glued body, as built, before levelling | the milling path removes the difference between as-built and target surface; folding and glue add error | depth sensor / laser line on the robot | point cloud registered in the robot frame → mesh → deviation map to the target | **yes, this is the main one** |
| Moisture content | wood moves about ±4 % with moisture; the shell model checks that swing | handheld moisture meter | one number (%) per board | no |
| Species | sets the stiffness values for the FEA | by hand (I know what I bought) | label | no |

## Where I need a point cloud, explicitly

1. **The glued body before levelling.** This is the clearest case. After folding and gluing, the real body differs from the
   model by some millimetres. To mill it to the target surface with a constant, safe depth of cut, I need its real 3D
   surface in the robot frame. A 2D image cannot give that. Data: point cloud → mesh → per-point deviation from the target
   surface → milling depth map.
2. **Board warp and thickness.** A rough-sawn board is not a flat box. Its top surface is needed in 3D to know thickness
   along the board and how far it is from a plane. Data: point cloud of the top face (and the table plane below it) →
   height map in mm on a grid.
3. **Board pose on the table.** To cut in the right place, the board frame must be known in the robot frame. A point cloud
   of the board on the table gives that pose (fit the top plane and the outline). Alternative without a point cloud: touch
   three or more known points with the tool (5-point calibration as in the lab workshop).

## Where I do NOT need a point cloud

- **Grain, rings, knots, cracks.** These are colour and texture features on a surface that is nearly flat. A sharp RGB image
  at about 0.5 mm/px with known scale gives them; a depth sensor would not see them at all.
- **Outline.** A top-view RGB image with scale markers gives the polygon to within a few millimetres; the point cloud only
  confirms it.

## What is there today, and what is assumed

- **Measured today:** outline, grain tiles, ring angle at the ends, knot candidates and thickness come from RGB photos
  (a Canon camera, printed 150 mm markers for scale) of five development boards. Nothing has been checked against a hand
  measurement yet; the grain accuracy is not known.
- **Not built yet:** every point-cloud step above. The depth sensor is open: the earlier plan (a Kinect v2 on the robot head)
  was dropped in the October scope freeze. **Assumption:** a laser line scanner or a structured-light camera on the robot,
  registered by the robot's forward kinematics, would give the as-built body; the choice and its accuracy are not tested.

## How this links to this repo

The palm detector here is a small exercise of the same chain I need for the boards: **sensor → ROS 2 node that turns raw
data into a few meaningful numbers → topic → another node that acts on them**. For the boards, the "palm state" becomes
`grain angle per tile`, `board pose`, or `deviation map`, and the listener becomes the planner or the robot program.
