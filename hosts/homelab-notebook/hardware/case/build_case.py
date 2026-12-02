"""10-inch rack, 1U case for the homelab notebook board. 3D-printable.

Run headless (needs board/out/board.glb from board/build_board.py first):
    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
        --python case/build_case.py -- case/out

Coordinates are the board's (mm): X = west edge of the board's wide section,
Y = south edge of the board, Z = bottom of the case. North (ports) faces the
front of the rack.

Layout:
  * Board on 7 standoffs (its 7 mounting holes), pushed against the west wall.
    No screws: each standoff ends in a pin that the hole presses over (size it
    with pin_gauge.stl) -- except H1/H2 by the front panel, plain standoffs (NO_PIN).
  * 2.5" drive flat on the floor, diagonal (DRIVE_ANGLE) between standoffs H4
    and H5, connector end pointing south-east toward the SATA ribbon header on
    the tab's south edge (east-west it was out of the ribbon's reach).
  * Stock blower fan (fan/, traced from photos) lives in the SW notch, its
    ear tabs on the board-top level, on two posts pinned through its holes, outlet against the
    west wall. Forced air path, as in the
    laptop: intake grill in the lid above the CPU block -> CPU block -> fan ->
    exhaust grill in the west wall beside the notch. No other vents, so the
    fan pulls everything through the CPU block. The SW lid-screw post would hit
    the fan, so both west posts float: each hangs off its corner walls, only
    FLOAT_POST_H tall, its underside a 45 deg wedge so it prints without support.
  * Ethernet: USB Ethernet adapter on the loose child board, cable through the
    rear wall. No hood for the board's drop-jaw RJ45: the front panel just has
    an opening around the jack (housing under the board up to its top-side frame).
Parts to print: tray (floor + walls + front panel with rack ears) and lid; for the
Lab Rax printable rack, rear_bracket_left/right.stl (ledges on the rear posts the
case rests on).
Test first: pin_gauge.stl, a row of pins around the hole size to pick a snug
PIN_D;
fit_test.stl (panel strip + the H1/H2 board mounts on a light frame, lowered) to
check the port openings against the real board (H1/H2 have no pins now, so it no longer locates the board: superseded by tray_rig);
tray_rig.stl, the whole tray at full height cut to a skeleton (all board, fan and
drive mounts, the port/button panel strip, the SW fan corner on a bar frame): the
fast full-fit check before printing the real tray;
fan_rig.stl (fan posts + pins and board standoffs H4/H7 on a bar frame) to check the
fan's pins and its position under the board's SW notch;
The I/O child board (USB-A, audio) is not mounted: it lies loose inside, fixed by
hand, with a USB Ethernet adapter on it (cable through the rear wall).
"""

import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "board"))
import build_board as brd  # noqa: E402

# ---------------------------------------------------------------- rack
U = 44.45
PANEL_H = 43.66            # 1U panel, EIA gap
PANEL_W = 254.0            # 10" rack panel
PANEL_T = 3.0
EAR_HOLE_SPACING = 236.525  # 10" rack horizontal hole pitch
EAR_HOLE_Z = (6.35, 38.1)   # outer holes of the U, from U boundary
EAR_SLOT_D, EAR_SLOT_L = 6.5, 10.0

# ---------------------------------------------------------------- case
BODY_W = 220.0             # max between 10" rails is ~222
WALL = 2.5
FLOOR = 2.5
LID_T = 2.0
LID_CLEAR = 0.3            # lid north edge short of the front panel's inner face, so it drops in
GAP_SOUTH = 15.0           # room south of the board for cable loops

# ---------------------------------------------------------------- drive (SFF-8201)
# Diagonal, squeezed between standoffs H4 and H5 (~1.3 mm each side), connector end
# pointing south-east toward the SATA ribbon header on the tab's south edge. Flat
# east-west (first tray print) left the connector out of the ribbon's reach; the user
# got it working by setting the drive at this angle by hand.
DRIVE_SX, DRIVE_SY, DRIVE_T = 100.0, 69.85, 9.5  # along the long axis, across it; 9.5 covers 7 mm drives too
DRIVE_ANGLE = -40.0        # long axis (back end -> connector end), deg from +X
DRIVE_SLIDE = 7.5          # centre along the axis from the H4-H5 midline; 17.5 touches H6
# bottom holes: 14.0 / 90.6 from the connector end, 4.07 / 65.79 from a long side
DRIVE_HOLES = [(DRIVE_SX - a, b) for a in (14.0, 90.6) for b in (4.07, 65.79)]  # drive frame, from the corner
                                                                                # at the back end, right side
SCREW_CLEAR = 3.4          # M3 clearance
SCREW_CBORE_D, SCREW_CBORE_H = 6.5, 1.5

# ---------------------------------------------------------------- board mount
BOARD_TOP_CLEAR = 15.6     # board top surface -> lid underside (halfway between 8.5 and the original 22.7): CPU block near the
                           # lid intake, roomy intake plenum for the fan
BOARD_Z = PANEL_H - LID_T - BOARD_TOP_CLEAR - brd.PCB_T   # board bottom
STANDOFF_D = 7.5          # tall standoffs now (~30 mm), so thicker
PILOT = 2.5                # M3 self-tapping into the print (lid screws)
PIN_D = 3.40               # standoff pin through the board's 3.56 mm holes; pick from pin_gauge.stl
PIN_ABOVE = 2.0            # pin length above the board top
PIN_CHAMFER = 0.4          # lead-in at the pin tip
NO_PIN = {0, 1}            # H1/H2 (north-most): standoff only, no pin -- the board was awkward
                           # to drop in with pins that close to the front panel (first tray print)
GAUGE_PINS = [3.20 + 0.05 * i for i in range(9)]   # 3.20 .. 3.60

# ---------------------------------------------------------------- lid
POST = 7.0                 # corner posts for lid screws
FLOAT_POST_H = 10.0        # west lid posts hang this far below the lid (wedge 7 + 3 straight)
VENT_W, VENT_PITCH = 3.0, 6.0
PORT_MARGIN = 1.0
# Fit test 1: board 3.5 mm north, ports into the panel. Port fronts end this far
# behind its outer face; the board edge and RJ45 jack get pockets in its inner face.
PORT_RECESS = 1.0
EDGE_CLEAR = 0.5           # board edge / RJ45 jack -> pocket walls

# Rear-wall pass-through for an Ethernet cable to a USB Ethernet adapter inside (not
# modelled; it plugs into the loose child board). Fits a plug with its boot.
CABLE_HOLE_W, CABLE_HOLE_H = 16.0, 14.0
CABLE_HOLE_EAST = 17.1     # hole centre west of the SE post
# Power button: 12 mm momentary (self-reset, 1NO) metal push button through the front
# panel, wired to the keyboard FFC's power pins via a breakout. Body behind the panel
# ~25 mm, nut ~17 mm across corners (estimates until the part is measured).
BUTTON_HOLE_D = 12.3
BUTTON_NUT_D, BUTTON_DEPTH = 17.0, 25.0
# ---------------------------------------------------------------- rear support brackets
# For the printable "Lab Rax" 10" rack (its 5U Vertical Post STL): each post is an L,
# a 30 x 6 mm flange with the rail holes (7.6 mm, 22.86 mm from the post's outer
# side, the usual 6.35 / 22.225 / 38.1 per U) and a 7 mm side web; a 7 x 5 mm lip
# stands off the flange next to the web. Front flange -> rear flange ~235.5 mm, so
# the case ends about level with the rear posts. A bracket bolts to the front face of
# each rear post's flange (M6 + nut behind) and gives the case floor a ledge to rest
# on, so the front ears only locate it. Bracket coordinates: X from the post's outer
# side inward, Y forward from the rear flange's inner face, Z from the case's U bottom.
RACK_POST_W = 30.0          # post inner edge, from its outer side
RACK_HOLE_X = 22.86
RACK_LIP_X = 14.0           # lip next to the web ends here
BRK_X0 = RACK_LIP_X + 0.5
BRK_PLATE_T, BRK_PLATE_TOP = 5.0, 30.0
BRK_LEDGE_T, BRK_LEDGE_D = 4.0, 30.0
BRK_LEDGE_X1 = RACK_POST_W + 20.0   # case side is 1 mm in from the post; ~19 mm under its floor
BRK_GAP = 0.1               # ledge top -> case bottom
BRK_GUSSET_T = 2.0
BRK_HOLE_D = 6.6            # M6 clearance
# ---------------------------------------------------------------- derived
_xs = [x for x, _ in brd.outline_mm()]
_ys = [y for _, y in brd.outline_mm()]
BOARD_NORTH = max(_ys)
BOARD_EAST = max(_xs)
NOTCH_X = brd.px2mm(780, 1150)[0]   # tab west edge
NOTCH_Y = brd.px2mm(780, 1126)[1]   # wide section south edge

_DU = (math.cos(math.radians(DRIVE_ANGLE)), math.sin(math.radians(DRIVE_ANGLE)))   # long axis
_DV = (-_DU[1], _DU[0])                                                              # across it
_dmid = [(brd.HOLES_MM[3][k] + brd.HOLES_MM[4][k]) / 2 for k in (0, 1)]               # H4-H5 midpoint
_dlat = _dmid[0] * _DV[0] + _dmid[1] * _DV[1]
DRIVE_C = (DRIVE_SLIDE * _DU[0] + _dlat * _DV[0], DRIVE_SLIDE * _DU[1] + _dlat * _DV[1])


def drive_xy(dx, dy):
    """Drive frame (from its back-end corner, X along the long axis to the connector)
    -> case XY."""
    lx, ly = dx - DRIVE_SX / 2, dy - DRIVE_SY / 2
    return (DRIVE_C[0] + lx * _DU[0] + ly * _DV[0], DRIVE_C[1] + lx * _DU[1] + ly * _DV[1])


def drive_clearance(x, y):
    """Distance from (x, y) to the drive's footprint (0 inside)."""
    dx, dy = x - DRIVE_C[0], y - DRIVE_C[1]
    a, c = dx * _DU[0] + dy * _DU[1], dx * _DV[0] + dy * _DV[1]
    return math.hypot(max(abs(a) - DRIVE_SX / 2, 0), max(abs(c) - DRIVE_SY / 2, 0))


# ---------------------------------------------------------------- fan (from fan/out/fan.json)
# Where the fan sat in the laptop: its two screw holes triangulated against H4 and
# H7 (caliper, near edge to near edge; fan holes 2.7 mm): F1-H7 55.8, F1-H4 13.0,
# F2-H4 90.74, F2-H7 76.5, F1-F2 77.2. Least-squares centres, residuals <= 0.02 mm.
# The fan body goes on their midpoint; it sits ~0.8 deg turned there, ignored
# (<= 0.5 mm at its corners). The west wall goes against the fan's outlet.
# Solved in the photo frame; levelled with the board (brd.level).
FAN = json.load(open(os.path.join(HERE, "..", "fan", "out", "fan.json")))
FAN_HOLES = [brd.level(*p) for p in [(60.26, 52.12), (11.36, -11.08)]]   # F1 (screw ear), F2
FAN_GAP = 0.5                                        # outlet face -> inner west wall
FAN_X0, FAN_Y0 = (sum(m[i] - f[i] for m, f in zip(FAN_HOLES, FAN["holes"])) / 2 for i in (0, 1))

X_IN0 = FAN_X0 - FAN_GAP
X_OUT0 = X_IN0 - WALL
X_OUT1 = X_OUT0 + BODY_W
X_IN1 = X_OUT1 - WALL
Y_IN0 = -GAP_SOUTH
Y_OUT0 = Y_IN0 - WALL
Y_FRONT = brd.PORT_FRONT_Y + PORT_RECESS - PANEL_T   # panel inner face
Z_TOP = PANEL_H - LID_T                            # top of walls / bottom of lid
CX = (X_OUT0 + X_OUT1) / 2

RJ45_CX = brd.rj45_center_x()
RJ45_FRAME_TOP = BOARD_Z + brd.PCB_T + brd.RJ45_TOP_H   # top-side frame around the cutout
BUTTON_X = (BOARD_EAST + X_IN1 - POST) / 2
_cpu = next(r for n, r, _, _ in brd.PARTS if n == "cpu_heatplate")
CPU_RECT = brd.rect_mm(*_cpu)
TALLEST = max([p[3] for p in brd.PORTS] + [p[2] for p in brd.PARTS])

FAN_POST_TOP = BOARD_Z + brd.PCB_T                   # fan ears rest here (board top): fan posts end, pins start
# The fan's screw holes are in ears at its top, so the body hangs below the post tops.
# Measured on the tray_rig print: fan bottom 22.0 mm above the case bottom.
FAN_Z0 = 22.0                                        # fan body bottom
assert FAN_Z0 <= FAN_POST_TOP <= FAN_Z0 + FAN["thickness"], "fan ears outside the fan body"
# Posts were 7.0: too fat under the fan's ears (first tray print). Halved their excess
# over the pin: 2.55 + (7.0 - 2.55) / 2.
FAN_POST_D = 4.8
# Fan drops onto pins in its two 2.7 mm holes (no screws), like the board: same
# 0.16 under the hole as the board's PIN_D. Check on fan_rig.stl.
FAN_PIN_D, FAN_PIN_H = 2.55, 4.0
assert FAN_X0 + FAN["width_x"] <= NOTCH_X - 0.5, "fan does not fit the notch"
assert FAN_Y0 >= Y_IN0 + 0.3, "fan hits the rear wall"
assert FAN_Y0 + FAN["depth_y"] <= NOTCH_Y - 0.3, "fan hits the board's south edge"
assert min(_xs) >= X_IN0 + 1.0, "board hits the west wall"
for _n, (_x, _y) in [(f"H{i + 1}", h[:2]) for i, h in enumerate(brd.HOLES_MM)] + [("F1", FAN_HOLES[0]), ("F2", FAN_HOLES[1])]:
    assert drive_clearance(_x, _y) >= (STANDOFF_D if _n[0] == "H" else FAN_POST_D) / 2 + 0.5, f"drive hits {_n}"
for _dx, _dy in [(0, 0), (DRIVE_SX, 0), (0, DRIVE_SY), (DRIVE_SX, DRIVE_SY)]:
    _x, _y = drive_xy(_dx, _dy)
    assert X_IN0 + 0.5 <= _x <= X_IN1 - POST - 0.5 and Y_IN0 + 0.5 <= _y, "drive hits a wall"
FLOAT_POST_Z0 = Z_TOP - FLOAT_POST_H                  # wedge tip, at the west wall
assert FLOAT_POST_Z0 >= FAN_Z0 + FAN["thickness"] + 1, "floating SW post hits the fan"
assert FLOAT_POST_Z0 >= BOARD_Z + brd.PCB_T + TALLEST + 1, "floating NW post hits the board's parts"
assert FLOAT_POST_H >= POST + 2, "floating post too short for its wedge"
assert BUTTON_X - BUTTON_NUT_D / 2 >= BOARD_EAST + 3, "power button nut hits the board"
assert BUTTON_X + BUTTON_NUT_D / 2 <= X_IN1 - POST - 3, "power button nut hits the NE post"
assert PANEL_H / 2 + BUTTON_NUT_D / 2 <= Z_TOP - 1, "power button nut hits the lid"




# ---------------------------------------------------------------- helpers
def new_coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def mesh_obj(name, bm, coll):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    coll.objects.link(obj)
    return obj


def box(name, x0, y0, z0, x1, y1, z1, coll):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=bm.verts)
    bmesh.ops.translate(bm, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), verts=bm.verts)
    return mesh_obj(name, bm, coll)


def cyl(name, x, y, z, d, h, coll, axis="Z", seg=48):
    """Cylinder centered on (x, y, z) along axis, length h."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=d / 2, radius2=d / 2, depth=h)
    if axis == "Y":
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(1.5708, 3, "X"))
    bmesh.ops.translate(bm, vec=(x, y, z), verts=bm.verts)
    return mesh_obj(name, bm, coll)


def pin(name, x, y, z0, d, h, coll):
    """Pin standing on z0, chamfered tip (one closed solid)."""
    bm = bmesh.new()
    body = h - PIN_CHAMFER
    bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=d / 2, radius2=d / 2, depth=body)
    top = max(bm.faces, key=lambda f: f.calc_center_median().z)
    ext = bmesh.ops.extrude_face_region(bm, geom=[top])
    tip = [v for v in ext["geom"] if isinstance(v, bmesh.types.BMVert)]
    s = 1 - 2 * PIN_CHAMFER / d
    bmesh.ops.scale(bm, vec=(s, s, 1), verts=tip)
    bmesh.ops.translate(bm, vec=(0, 0, PIN_CHAMFER), verts=tip)
    bmesh.ops.delete(bm, geom=[top], context="FACES_ONLY")
    bmesh.ops.translate(bm, vec=(x, y, z0 + body / 2), verts=bm.verts)
    return mesh_obj(name, bm, coll)


def boolean(target, operation, coll):
    mod = target.modifiers.new(f"{operation}_{coll.name}", "BOOLEAN")
    mod.operation = operation
    mod.solver = "EXACT"
    mod.operand_type = "COLLECTION"
    mod.collection = coll
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    for o in list(coll.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def material(name, rgba, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgba[:3], alpha)
    return m


def vent_slots(prefix, coll, along, lo, hi, fixed, span, z0=None, z1=None):
    """Parallel slots. along='X': slots step in X, run in Y over span (y0, y1).
    along='Y' (west wall): slots step in Y, run in Z over (z0, z1); fixed=(x0, x1)."""
    n = 0
    p = lo
    while p + VENT_W <= hi:
        if along == "X":
            box(f"{prefix}{n}", p, span[0], fixed[0], p + VENT_W, span[1], fixed[1], coll)
        else:
            box(f"{prefix}{n}", fixed[0], p, z0, fixed[1], p + VENT_W, z1, coll)
        p += VENT_PITCH
        n += 1


def post_xy():
    return [
        (X_IN0, Y_IN0), (X_IN1 - POST, Y_IN0),
        (X_IN0, Y_FRONT - POST), (X_IN1 - POST, Y_FRONT - POST),
    ]


def _clip(p, q, x0, y0, x1, y1):
    """Segment p-q clipped to a rectangle (Liang-Barsky): its end points, or []."""
    t0, t1 = 0.0, 1.0
    dx, dy = q[0] - p[0], q[1] - p[1]
    for d, e in ((-dx, p[0] - x0), (dx, x1 - p[0]), (-dy, p[1] - y0), (dy, y1 - p[1])):
        if d == 0:
            if e < 0:
                return []
        elif d < 0:
            t0 = max(t0, e / d)
        else:
            t1 = min(t1, e / d)
    return [] if t0 > t1 else [(p[0] + t * dx, p[1] + t * dy) for t in (t0, t1)]


def post_notch(px, py):
    """(x0, y0, x1, y1): the part of a corner post the board outline (+ EDGE_CLEAR)
    reaches, out to the post's inner sides; None if clear."""
    c, ol = EDGE_CLEAR, brd.outline_mm()
    pts = [v for a, b in zip(ol, ol[1:] + ol[:1])
           for v in _clip(a, b, px - c, py - c, px + POST + c, py + POST + c)]
    if not pts:
        return None
    xs, ys = [x for x, _ in pts], [y for _, y in pts]
    x0, x1 = (min(xs) - c, px + POST + 0.01) if px < CX else (px - 0.01, max(xs) + c)
    y0, y1 = (py - 0.01, max(ys) + c) if py > 0 else (min(ys) - c, py + POST + 0.01)
    return x0, y0, x1, y1


def floating_post(name, py, coll):
    """West lid-screw post (SW over the fan, NW to match), floating: a POST x POST
    column hung off the west wall and the south wall / front panel, FLOAT_POST_H
    tall, its underside a 45 deg wedge rising east from the west wall (prints
    without support)."""
    x0, x1 = X_IN0 - 0.01, X_IN0 + POST
    y0, y1 = py - (0.01 if py < 0 else 0), py + POST + (0.01 if py > 0 else 0)
    z0, z1 = FLOAT_POST_Z0, Z_TOP
    bm = bmesh.new()
    prof = [(x0, z0), (x1, z0 + POST), (x1, z1), (x0, z1)]
    vs = [bm.verts.new((x, y, z)) for y in (y0, y1) for x, z in prof]
    bm.faces.new(vs[:4][::-1])
    bm.faces.new(vs[4:])
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([vs[i], vs[j], vs[4 + j], vs[4 + i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, coll)


# ---------------------------------------------------------------- parts
def build_tray(root, pin_d=PIN_D):
    work = new_coll("_work", root)
    tray = box("Tray", X_OUT0, Y_OUT0, 0, X_OUT1, Y_FRONT, Z_TOP, root)

    cavity = new_coll("_cavity", work)
    box("cavity", X_IN0, Y_IN0, FLOOR, X_IN1, Y_FRONT + 1, Z_TOP + 1, cavity)
    boolean(tray, "DIFFERENCE", cavity)

    adds = new_coll("_adds", work)
    box("front_panel", CX - PANEL_W / 2, Y_FRONT, 0, CX + PANEL_W / 2, Y_FRONT + PANEL_T, PANEL_H, adds)
    for i, (x, y, _) in enumerate(brd.HOLES_MM):
        cyl(f"standoff_{i}", x, y, (FLOOR + BOARD_Z) / 2, STANDOFF_D, BOARD_Z - FLOOR + 0.01, adds)
        if i not in NO_PIN:
            pin(f"pin_{i}", x, y, BOARD_Z - 0.01, pin_d, brd.PCB_T + PIN_ABOVE + 0.01, adds)
    for i, (px, py) in enumerate(post_xy()):
        if px == X_IN0:
            floating_post(f"post_{i}_floating", py, adds)
        else:
            box(f"post_{i}", px, py, FLOOR - 0.01, px + POST, py + POST, Z_TOP, adds)
    for i, (hx, hy) in enumerate(FAN_HOLES):
        cyl(f"fan_post_{i}", hx, hy, (FLOOR + FAN_POST_TOP) / 2, FAN_POST_D, FAN_POST_TOP - FLOOR + 0.01, adds)
        pin(f"fan_pin_{i}", hx, hy, FAN_POST_TOP - 0.01, FAN_PIN_D, FAN_PIN_H + 0.01, adds)
    boolean(tray, "UNION", adds)

    cuts = new_coll("_cuts", work)
    # ports through the front panel
    top = BOARD_Z + brd.PCB_T
    for name, _, below, above, _ in brd.PORTS:
        ax, _, bx, _ = brd.port_rect(name)
        box(f"cut_{name}", ax - PORT_MARGIN, Y_FRONT - 1, BOARD_Z - below - PORT_MARGIN,
            bx + PORT_MARGIN, Y_FRONT + PANEL_T + 1, top + above + PORT_MARGIN, cuts)
    # pockets in the panel's inner face: board north edge where it reaches in, and
    # the RJ45 jack (under the board, and its top-side frame)
    north = brd.outline_mm()[:6]
    for i, ((ax, ay), (bx, by)) in enumerate(zip(north, north[1:])):
        if ay == by and ay + EDGE_CLEAR > Y_FRONT:
            box(f"edge_pocket_{i}", ax - EDGE_CLEAR, Y_FRONT - 1, BOARD_Z - EDGE_CLEAR,
                bx + EDGE_CLEAR, ay + EDGE_CLEAR, top + EDGE_CLEAR, cuts)
    jx0, jx1 = brd.PORT_X["rj45"]
    box("rj45_jack_pocket", jx0 - EDGE_CLEAR, Y_FRONT - 1, BOARD_Z - brd.RJ45_JACK_BELOW - EDGE_CLEAR,
        jx1 + EDGE_CLEAR, Y_FRONT + PANEL_T + 1, RJ45_FRAME_TOP + 0.3, cuts)   # open through the panel
    # power button: east of the board, midway to the NE post, panel mid-height
    cyl("button_hole", BUTTON_X, Y_FRONT + PANEL_T / 2, PANEL_H / 2, BUTTON_HOLE_D, PANEL_T + 2, cuts, axis="Y")
    # rack ear slots
    z_off = (U - PANEL_H) / 2
    for sx in (-1, 1):
        ex = CX + sx * EAR_HOLE_SPACING / 2
        for hz in EAR_HOLE_Z:
            z = hz - z_off
            yc, ly = Y_FRONT + PANEL_T / 2, PANEL_T + 2
            for dx in (-1, 1):
                cyl(f"ear_{sx}_{hz}_{dx}", ex + dx * (EAR_SLOT_L - EAR_SLOT_D) / 2, yc, z, EAR_SLOT_D, ly, cuts, axis="Y")
            box(f"ear_{sx}_{hz}_mid", ex - (EAR_SLOT_L - EAR_SLOT_D) / 2, Y_FRONT - 1, z - EAR_SLOT_D / 2,
                ex + (EAR_SLOT_L - EAR_SLOT_D) / 2, Y_FRONT + PANEL_T + 1, z + EAR_SLOT_D / 2, cuts)
    # drive screws from below, counterbored; the drive sits flat on the floor
    for i, (dx, dy) in enumerate(DRIVE_HOLES):
        x, y = drive_xy(dx, dy)
        cyl(f"drive_hole_{i}", x, y, FLOOR, SCREW_CLEAR, 2 * FLOOR + 2, cuts)
        cyl(f"drive_cbore_{i}", x, y, 0, SCREW_CBORE_D, 2 * SCREW_CBORE_H, cuts)
    # lid screw pilots in corner posts
    for i, (px, py) in enumerate(post_xy()):
        cyl(f"post_pilot_{i}", px + POST / 2, py + POST / 2, Z_TOP, PILOT, 24, cuts)
        # notch where the board outline reaches the post, open upward so the board drops in
        n = post_notch(px, py)
        if n:
            box(f"post_notch_{i}", *n[:2], BOARD_Z - EDGE_CLEAR, *n[2:], Z_TOP + 1, cuts)
    # Ethernet cable pass-through: rear wall, beside the SE post
    hx = X_IN1 - POST - CABLE_HOLE_EAST
    hz = (FLOOR + Z_TOP) / 2
    box("cable_hole", hx - CABLE_HOLE_W / 2, Y_OUT0 - 1, hz - CABLE_HOLE_H / 2,
        hx + CABLE_HOLE_W / 2, Y_IN0 + 1, hz + CABLE_HOLE_H / 2, cuts)
    # fan exhaust: west wall, sized to the fan's outlet only so all air takes the CPU path
    oy0, oy1 = FAN["outlet"]["y"]
    vent_slots("west_vent_", cuts, "Y", FAN_Y0 + oy0 + 1, FAN_Y0 + oy1 - 1,
               (X_OUT0 - 1, X_IN0 + 1), None, z0=FAN_Z0 + 0.8, z1=FAN_Z0 + FAN["thickness"] - 0.8)
    boolean(tray, "DIFFERENCE", cuts)

    bpy.data.collections.remove(work)
    return tray


def build_lid(root):
    work = new_coll("_work", root)
    lid = box("Lid", X_OUT0, Y_OUT0, Z_TOP, X_OUT1, Y_FRONT - LID_CLEAR, PANEL_H, root)
    cuts = new_coll("_cuts", work)
    for i, (px, py) in enumerate(post_xy()):
        cyl(f"lid_hole_{i}", px + POST / 2, py + POST / 2, Z_TOP + LID_T / 2, SCREW_CLEAR, LID_T + 2, cuts)
    # intake: lid above the CPU block (air path CPU block -> fan -> west grill)
    x0, y0, x1, y1 = CPU_RECT
    vent_slots("top_vent_", cuts, "X", x0 + 3, x1 - 3,
               (Z_TOP - 1, PANEL_H + 1), (y0 + 3, y1 - 3))
    boolean(lid, "DIFFERENCE", cuts)
    bpy.data.collections.remove(work)
    return lid


def import_glb(path, root, offset):
    units = bpy.context.scene.unit_settings
    scale, units.scale_length = units.scale_length, 1.0   # glTF importer rescales by this
    bpy.ops.import_scene.gltf(filepath=path)
    units.scale_length = scale
    objs = list(bpy.context.selected_objects)
    for o in objs:
        for c in o.users_collection:
            c.objects.unlink(o)
        root.objects.link(o)
        if o.parent is None:
            o.location += Vector(offset)
    return objs


def build_context(root, board_glb, fan_glb):
    """Board, drive and fan: assembly/preview only, not printed."""
    board_objs = import_glb(board_glb, root, (0, 0, BOARD_Z))
    fan_objs = import_glb(fan_glb, root, (FAN_X0, FAN_Y0, FAN_Z0))
    # built in the drive frame, then turned and moved into place
    drive = box("drive_2_5in", 0, 0, FLOOR, DRIVE_SX, DRIVE_SY, FLOOR + DRIVE_T, root)
    drive.data.materials.append(material("drive", (0.25, 0.27, 0.3)))
    sata = box("drive_sata_connector", DRIVE_SX - 4, 8, FLOOR + 1,   # SATA data+power, connector end (visual only)
               DRIVE_SX + 0.5, 8 + 40, FLOOR + DRIVE_T - 1.5, root)
    sata.data.materials.append(material("sata", (0.95, 0.85, 0.2)))
    x0, y0 = drive_xy(0, 0)
    for o in (drive, sata):
        o.data.transform(Matrix.Translation((x0, y0, 0)) @ Matrix.Rotation(math.radians(DRIVE_ANGLE), 4, "Z"))
    return board_objs + fan_objs + [drive, sata]


# ---------------------------------------------------------------- fit tests
FIT_STANDOFF = 8.0        # standoff height in the fit test (board keeps its height vs the panel)
FIT_BASE_T, FIT_BAR_W = 2.0, 6.0


def bar(name, p, q, z0, z1, coll, w=FIT_BAR_W):
    """Flat bar from p to q (XY), rounded off by overlapping the posts at each end."""
    (x0, y0), (x1, y1) = p, q
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(math.dist(p, q) + w, w, z1 - z0), verts=bm.verts)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0),
                     matrix=Matrix.Rotation(math.atan2(y1 - y0, x1 - x0), 3, "Z"))
    bmesh.ops.translate(bm, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), verts=bm.verts)
    return mesh_obj(name, bm, coll)


def build_fit_test(tray, root, name="Fit_test", ports=None, label=None):
    """Tray cut down to the front panel strip (ports) and the two north
    board mounts (H1, H2; the rest checked out in fit test 1), re-based on a light
    bar frame. Everything drops by the same amount, so board-to-panel alignment is
    exact; only the standoffs get shorter. ports: keep only these ports' strip of
    the panel (default all); label: text raised on the H1-H2 bar."""
    zb = BOARD_Z - FIT_STANDOFF - FIT_BASE_T          # bottom of the frame
    holes = {f"H{i + 1}": (x, y) for i, (x, y, _) in enumerate(brd.HOLES_MM[:2])}
    cut_x = [x for n in (ports or brd.PORT_X) for x in brd.PORT_X[n]]
    px0, px1 = min(cut_x) - 8, max(cut_x) + 8

    me = tray.data.copy()
    fit = bpy.data.objects.new(name, me)
    root.objects.link(fit)
    work = new_coll("_work", root)
    keep_parts = new_coll("_keep_parts", work)
    keep = box("keep_panel", px0, Y_FRONT - 18, zb, px1, Y_FRONT + PANEL_T + 1, BOARD_Z + 14, work)
    for n, (x, y) in holes.items():
        # from inside the frame (no face coplanar with its bottom) to above the pin tips
        cyl(f"keep_{n}", x, y, (zb + 1 + BOARD_Z + 4) / 2, STANDOFF_D + 0.5, BOARD_Z + 3 - zb, keep_parts)
    boolean(keep, "UNION", keep_parts)          # one keep volume: a collection INTERSECT would AND them all
    only = new_coll("_keep", work)
    work.objects.unlink(keep)
    only.objects.link(keep)
    boolean(fit, "INTERSECT", only)

    frame = new_coll("_frame", work)
    P = {**holes,
         "P1": (holes["H1"][0], Y_FRONT + 1), "P2": (holes["H2"][0], Y_FRONT + 1), "P3": (RJ45_CX, Y_FRONT + 1)}
    links = [("H1", "H2"), ("P1", "H1"), ("P2", "H2"), ("P3", "H1"), ("P1", "P2")]
    if ports:                                             # strip ends west of the pins: brace it to both
        links = [("H1", "H2"), ("P3", "H1"), ("P3", "H2")]
    for a, b in links:
        bar(f"bar_{a}_{b}", P[a], P[b], zb, zb + FIT_BASE_T, frame)
    if label:
        (x0, y0), (x1, y1) = holes["H1"], holes["H2"]
        text_mesh(f"label_{name}", label, (x0 + x1) / 2, (y0 + y1) / 2 - 1.5, zb + FIT_BASE_T - 0.01, 4.0, frame)
    for n, (x, y) in holes.items():                       # pads so posts sit on solid base
        cyl(f"pad_{n}", x, y, zb + FIT_BASE_T / 2, STANDOFF_D + 3, FIT_BASE_T, frame)
    boolean(fit, "UNION", frame)
    bpy.data.collections.remove(work)
    bm = bmesh.new()                                      # drop zero-area slivers from coincident faces
    bm.from_mesh(fit.data)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-6], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(fit.data)
    bm.free()
    fit.location.z = -zb                                  # sit it on the print bed
    return fit


FAN_RIG_POST = 3.0        # fan post height in fan_rig (board standoffs keep their offset)
# tray_rig: as little plastic as still stands (fit check only, not structural)
RIG_BAR_W = 4.0           # floor bars
RIG_PAD = 1.0             # floor pad around a standoff / post, beyond its diameter
RIG_TUBE_WALL = 1.2       # board standoffs printed as tubes, open underneath
RIG_TUBE_ROOF = 1.5       # solid under the pin


def build_fan_rig(root):
    """fan_rig.stl: the two fan posts + pins and the board's H4/H7 standoffs + pins
    (the holes the fan was triangulated against) on a light bar frame, everything
    lowered by the same amount. Drop the board on H4/H7 and the fan on its pins:
    checks fan pin fit and fan position against the board."""
    zf = FAN_POST_TOP - FAN_RIG_POST                         # posts start here
    zb = zf - FIT_BASE_T                               # bottom of the frame
    P = {"F1": FAN_HOLES[0], "F2": FAN_HOLES[1],
         "H4": brd.HOLES_MM[3][:2], "H7": brd.HOLES_MM[6][:2]}
    work = new_coll("_work", root)
    a, b = P["F1"], P["F2"]
    rig = bar("Fan_rig", a, b, zb, zb + FIT_BASE_T, root)
    add = new_coll("_add", work)
    for a, b in [("F1", "H4"), ("H4", "H7"), ("H7", "F2"), ("F1", "H7")]:
        bar(f"bar_{a}_{b}", P[a], P[b], zb, zb + FIT_BASE_T, add)
    for n, (x, y) in P.items():
        cyl(f"pad_{n}", x, y, zb + FIT_BASE_T / 2, (FAN_POST_D if n[0] == "F" else STANDOFF_D) + 3, FIT_BASE_T, add)
        if n[0] == "F":
            cyl(f"post_{n}", x, y, (zb + FIT_BASE_T + FAN_POST_TOP) / 2 - 0.01, FAN_POST_D, FAN_POST_TOP - zb - FIT_BASE_T + 0.02, add)
            pin(f"pin_{n}", x, y, FAN_POST_TOP - 0.01, FAN_PIN_D, FAN_PIN_H + 0.01, add)
        else:
            cyl(f"post_{n}", x, y, (zb + FIT_BASE_T + BOARD_Z) / 2 - 0.01, STANDOFF_D, BOARD_Z - zb - FIT_BASE_T + 0.02, add)
            pin(f"pin_{n}", x, y, BOARD_Z - 0.01, PIN_D, brd.PCB_T + PIN_ABOVE + 0.01, add)
    boolean(rig, "UNION", add)
    bpy.data.collections.remove(work)
    rig.location.z = -zb
    return rig


def build_tray_rig(tray, root):
    """tray_rig.stl: the whole tray at full height, cut down to what touches the
    parts: all 7 board standoffs + pins, the fan posts + pins, the drive screw
    holes (floor discs, counterbored), the front panel strip with the ports, RJ45
    jack pocket and power button hole, and the SW corner (west wall with the fan
    exhaust grill, south wall, floating post), tied together by thin strips of the
    floor (one spanning tree); board standoffs are tubes. Minimum plastic: it only
    has to stand. Board, fan and drive all go in at once, exactly where the tray
    puts them."""
    work = new_coll("_work", root)
    me = tray.data.copy()
    rig = bpy.data.objects.new("Tray_rig", me)
    root.objects.link(rig)
    keep_parts = new_coll("_keep_parts", work)
    holes = [(x, y) for x, y, _ in brd.HOLES_MM]
    drive = [drive_xy(dx, dy) for dx, dy in DRIVE_HOLES]
    for i, (x, y) in enumerate(holes):
        cyl(f"keep_h{i}", x, y, Z_TOP / 2, STANDOFF_D + RIG_PAD, Z_TOP + 2, keep_parts)
    for i, (x, y) in enumerate(FAN_HOLES):
        cyl(f"keep_f{i}", x, y, Z_TOP / 2, FAN_POST_D + RIG_PAD, Z_TOP + 2, keep_parts)
    for i, (x, y) in enumerate(drive):
        cyl(f"keep_d{i}", x, y, Z_TOP / 2, SCREW_CBORE_D + 4, Z_TOP + 2, keep_parts)
    zp = max([BOARD_Z + brd.PCB_T + p[3] + PORT_MARGIN for p in brd.PORTS]
             + [PANEL_H / 2 + BUTTON_HOLE_D / 2]) + 3
    px1 = BUTTON_X + BUTTON_HOLE_D / 2 + 5
    # front panel: full height only around the ports and the button, a low strip between
    yk0, yk1 = Y_FRONT - RIG_BAR_W, Y_FRONT + PANEL_T + 1
    keep = box("keep_panel", X_OUT0 - 1, yk0, -1, px1, yk1, FLOOR + 4, work)
    port_x = [x for xs in brd.PORT_X.values() for x in xs]
    box("keep_ports", min(port_x) - 4, yk0, -1, max(port_x) + 4, yk1, zp, keep_parts)
    box("keep_button", BUTTON_X - BUTTON_HOLE_D / 2 - 4, yk0, -1, px1, yk1, zp, keep_parts)
    box("keep_sw", X_OUT0 - 1, Y_OUT0 - 1, -1, X_IN0 + POST + 1, FAN_Y0 + FAN["depth_y"] + 2, PANEL_H + 1, keep_parts)

    # frame: the tray's own floor along a spanning tree over the kept pieces (kept by
    # the same intersect: no coplanar unions). Floppy, but it stands.
    pts = holes + list(FAN_HOLES) + drive
    pts += [(x, Y_FRONT - 3) for x in (X_IN0 + 4, (X_IN0 + px1) / 2, px1 - 4)]
    pts += [(X_IN0 + 4, Y_IN0 + 4), (X_IN0 + 4, FAN_Y0 + FAN["depth_y"] - 2)]
    n = len(pts)
    d = lambda i, j: math.dist(pts[i], pts[j])
    edges, inside = set(), {0}
    while len(inside) < n:
        i, j = min(((i, j) for i in inside for j in range(n) if j not in inside), key=lambda e: d(*e))
        edges.add((min(i, j), max(i, j)))
        inside.add(j)
    for i, j in sorted(edges):
        bar(f"bar_{i}_{j}", pts[i], pts[j], -1, FLOOR + 0.3, keep_parts, w=RIG_BAR_W)
    boolean(keep, "UNION", keep_parts)
    only = new_coll("_keep", work)
    work.objects.unlink(keep)
    only.objects.link(keep)
    boolean(rig, "INTERSECT", only)
    tubes = new_coll("_tubes", work)                      # hollow the board standoffs
    zt = BOARD_Z - RIG_TUBE_ROOF
    for i, (x, y) in enumerate(holes):
        cyl(f"tube_{i}", x, y, (zt - 1) / 2, STANDOFF_D - 2 * RIG_TUBE_WALL, zt + 1, tubes)
    boolean(rig, "DIFFERENCE", tubes)
    bpy.data.collections.remove(work)
    bm = bmesh.new()                                      # drop zero-area slivers from coincident faces
    bm.from_mesh(rig.data)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-6], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(rig.data)
    bm.free()
    return rig


def text_mesh(name, body, x, y, z0, size, coll, depth=0.6):
    """Raised text, centred on x, its baseline at y, standing on z0."""
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size, cu.extrude, cu.align_x = size, depth / 2, "CENTER"
    t = bpy.data.objects.new(name, cu)
    coll.objects.link(t)
    t.location = (x, y, z0 + depth / 2)
    bpy.context.view_layer.objects.active = t
    bpy.ops.object.select_all(action="DESELECT")
    t.select_set(True)
    bpy.ops.object.convert(target="MESH")
    return t


def build_rear_bracket(root, name):
    """L bracket for a rear rack post (left side; mirror for the right), lying on
    its outer face so the L is in the layer plane."""
    work = new_coll("_work", root)
    zt = (U - PANEL_H) / 2 - BRK_GAP                       # ledge top, from the U bottom
    piece = box(name, BRK_X0, 0, zt - BRK_LEDGE_T, BRK_LEDGE_X1, BRK_LEDGE_D, zt, root)
    add = new_coll("_add", work)
    box("plate", BRK_X0, 0, zt - BRK_LEDGE_T, RACK_POST_W, BRK_PLATE_T, BRK_PLATE_TOP, add)
    bm = bmesh.new()                                       # gusset, at the lip side: clear of the bolt heads
    y0, z0, y1, z1 = BRK_PLATE_T - 0.01, zt - 0.01, BRK_LEDGE_D - 2, BRK_PLATE_TOP - 4
    vs = [bm.verts.new((x, y, z)) for x in (BRK_X0 - 0.01, BRK_X0 + BRK_GUSSET_T) for y, z in ((y0, z0), (y1, z0), (y0, z1))]
    for f in ((0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)):
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh_obj("gusset", bm, add)
    boolean(piece, "UNION", add)
    cuts = new_coll("_cuts", work)
    for hz in EAR_HOLE_Z[:1] + (22.225,):
        cyl(f"hole_{hz}", RACK_HOLE_X, BRK_PLATE_T / 2, hz, BRK_HOLE_D, BRK_PLATE_T + 2, cuts, axis="Y")
    boolean(piece, "DIFFERENCE", cuts)
    bpy.data.collections.remove(work)
    piece.data.transform(Matrix.Translation((-BRK_X0, 0, 0)))
    piece.data.transform(Matrix.Rotation(-math.pi / 2, 4, "Y"))   # outer face (X = BRK_X0) on the bed
    return piece


def mirrored(obj, name, root):
    o = bpy.data.objects.new(name, obj.data.copy())
    root.objects.link(o)
    o.data.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
    o.data.flip_normals()
    return o


def build_pin_gauge(root):
    """Row of board-mount pins, GAUGE_PINS diameters, each on a collar the board
    rests on, with its size raised on the base. Press a board hole over each:
    the snug one is PIN_D."""
    pitch, collar_d, collar_h, base_w = 12.0, 7.0, 4.0, 16.0
    n = len(GAUGE_PINS)
    work = new_coll("_work", root)
    gauge = box("Pin_gauge", -pitch / 2, -base_w / 2, 0, (n - 0.5) * pitch, base_w / 2, FIT_BASE_T, root)
    add = new_coll("_add", work)
    for i, d in enumerate(GAUGE_PINS):
        x = i * pitch
        cyl(f"collar_{i}", x, 2, FIT_BASE_T + collar_h / 2 - 0.01, collar_d, collar_h + 0.02, add)
        pin(f"pin_{i}", x, 2, FIT_BASE_T + collar_h - 0.01, d, brd.PCB_T + PIN_ABOVE + 0.01, add)
        text_mesh(f"label_{i}", f"{d:.2f}", x, -base_w / 2 + 1.2, FIT_BASE_T - 0.01, 2.8, add)
    boolean(gauge, "UNION", add)
    bpy.data.collections.remove(work)
    return gauge


def export_stl(obj, path):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bad = sum(not e.is_manifold for e in bm.edges)
    bm.free()
    if bad:
        print(f"NON-MANIFOLD {os.path.basename(path)}: {bad} edges")
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True)


def render(scene, path, loc, target, res=(1400, 1000), lens=45):
    cam = scene.camera
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main(outdir):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.scale_length = 0.001
    scene.unit_settings.length_unit = "MILLIMETERS"
    os.makedirs(outdir, exist_ok=True)

    case = new_coll("Case")
    ctx = new_coll("Context (not printed)")
    tray = build_tray(case)
    lid = build_lid(case)
    tray.data.materials.append(material("tray", (0.15, 0.15, 0.16)))
    lid.data.materials.append(material("lid", (0.55, 0.57, 0.6)))

    export_stl(tray, os.path.join(outdir, "tray.stl"))
    export_stl(lid, os.path.join(outdir, "lid.stl"))
    fit = build_fit_test(tray, case)
    export_stl(fit, os.path.join(outdir, "fit_test.stl"))
    fit.hide_render = True
    brk = build_rear_bracket(case, "Rear_bracket_left")
    export_stl(brk, os.path.join(outdir, "rear_bracket_left.stl"))
    brk_r = mirrored(brk, "Rear_bracket_right", case)
    export_stl(brk_r, os.path.join(outdir, "rear_bracket_right.stl"))
    brk.hide_render = brk_r.hide_render = True
    rig = build_tray_rig(tray, case)
    export_stl(rig, os.path.join(outdir, "tray_rig.stl"))
    rig.hide_render = True
    fan_rig = build_fan_rig(case)
    export_stl(fan_rig, os.path.join(outdir, "fan_rig.stl"))
    fan_rig.hide_render = True
    gauge = build_pin_gauge(case)
    export_stl(gauge, os.path.join(outdir, "pin_gauge.stl"))
    gauge.hide_render = True

    build_context(ctx, os.path.join(HERE, "..", "board", "out", "board.glb"),
                  os.path.join(HERE, "..", "fan", "out", "fan.glb"))
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(outdir, "assembly.glb"),
                              export_format="GLB", use_selection=True)

    with open(os.path.join(outdir, "dimensions.txt"), "w") as f:
        f.write(f"front panel: {PANEL_W} x {PANEL_H} mm (1U, 10\")\n")
        f.write(f"body: {BODY_W:.1f} W x {Y_FRONT - Y_OUT0 + PANEL_T:.1f} D x {PANEL_H} H mm (depth incl. panel)\n")
        f.write(f"board bottom at Z {BOARD_Z:.1f}, tallest part top at Z {BOARD_Z + brd.PCB_T + TALLEST:.1f}, "
                f"lid underside at Z {Z_TOP:.1f}\n")
        f.write(f"drive: {DRIVE_ANGLE:.0f} deg, centre X {DRIVE_C[0]:.1f} Y {DRIVE_C[1]:.1f}, connector end centre "
                f"X {drive_xy(DRIVE_SX, DRIVE_SY / 2)[0]:.1f} Y {drive_xy(DRIVE_SX, DRIVE_SY / 2)[1]:.1f}, "
                f"Z {FLOOR}-{FLOOR + DRIVE_T}\n")
        f.write(f"fan: X {FAN_X0:.1f}-{FAN_X0 + FAN['width_x']:.1f}, Y {FAN_Y0:.1f}-{FAN_Y0 + FAN['depth_y']:.1f}, "
                f"Z {FAN_Z0:.1f}-{FAN_Z0 + FAN['thickness']:.1f}; gap to tab {NOTCH_X - FAN_X0 - FAN['width_x']:.1f}\n")
        f.write(f"fan posts/pins: top Z {FAN_POST_TOP:.1f}; west exhaust slots Z {FAN_Z0 + 0.8:.1f}-{FAN_Z0 + FAN['thickness'] - 0.8:.1f}\n")
        cx = X_IN1 - POST - CABLE_HOLE_EAST
        f.write(f"power button hole: {BUTTON_HOLE_D} mm, front panel, center X {BUTTON_X:.1f} Z {PANEL_H / 2:.1f}\n")
        f.write(f"rear Ethernet cable hole: {CABLE_HOLE_W} x {CABLE_HOLE_H} mm, center X {cx:.1f} Z {(FLOOR + Z_TOP) / 2:.1f}\n")
        f.write("tray footprint for printing: "
                f"{PANEL_W:.0f} x {Y_FRONT + PANEL_T - Y_OUT0:.0f} mm\n")

    # renders
    scene.world = bpy.data.worlds.new("World")
    scene.world.color = (0.82, 0.82, 0.8)
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.display.shading.show_shadows = True
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.clip_end = 5000
    mid = (CX, (Y_OUT0 + Y_FRONT) / 2, 15)

    render(scene, os.path.join(outdir, "closed_front.png"), (CX - 330, Y_FRONT + 330, 260), mid)
    render(scene, os.path.join(outdir, "closed_rear_west.png"), (CX - 360, Y_OUT0 - 250, 220), mid)
    lid.hide_render = True
    render(scene, os.path.join(outdir, "open.png"), (CX + 120, Y_OUT0 - 300, 380), mid)
    for o in ctx.objects:
        o.hide_render = True
    render(scene, os.path.join(outdir, "tray_only.png"), (CX + 120, Y_OUT0 - 300, 380), mid)
    for o in ctx.objects:
        o.hide_render = False
    lid.hide_render = False

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outdir, "case.blend"))


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    main(os.path.abspath(argv[0] if argv else os.path.join(HERE, "out")))
