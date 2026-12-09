# Delivery props built in code: a kraft-paper takeaway bag (gusseted sides, pinched top folded over,
# stapled ticket, printed label, crumpled paper) instead of a box. Used by director.py.
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

def _smooth(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

_MATS = {}
def _kraft():
    if "kraft" in _MATS: return _MATS["kraft"]
    m = bpy.data.materials.new("KraftPaper"); nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    b.inputs["Roughness"].default_value = 0.92
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60; nz.inputs["Detail"].default_value = 8
    L(tc.outputs["Object"], nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.22, 0.12, 0.05, 1); cr.color_ramp.elements[1].color = (0.38, 0.23, 0.11, 1)
    L(nz.outputs["Fac"], cr.inputs["Fac"]); L(cr.outputs["Color"], b.inputs["Base Color"])
    fib = nt.nodes.new("ShaderNodeTexNoise"); fib.inputs["Scale"].default_value = 400; fib.inputs["Detail"].default_value = 4
    L(tc.outputs["Object"], fib.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12; L(fib.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    _MATS["kraft"] = m; return m
def _plain(key, col, rough=0.6):
    if key in _MATS: return _MATS[key]
    m = bpy.data.materials.new(key); b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    _MATS[key] = m; return m
def _crumple_tex():
    t = bpy.data.textures.get("PaperCrumple") or bpy.data.textures.new("PaperCrumple", "VORONOI")
    t.noise_scale = 0.035; t.distance_metric = "DISTANCE"; return t

LABELS = [(0.80, 0.18, 0.12), (0.12, 0.45, 0.30), (0.95, 0.65, 0.10), (0.15, 0.25, 0.55)]

def paper_bag(name, sc, seed=0):
    rnd = random.Random(seed)
    W, Dp, H = 0.25 + rnd.uniform(-0.02, 0.03), 0.155 + rnd.uniform(-0.01, 0.015), 0.34 + rnd.uniform(-0.03, 0.03)
    zt, zf = H - 0.10, H - 0.05                       # pinch starts at zt, the top above zf is folded over to the front
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(W, Dp, H), verts=bm.verts); bmesh.ops.translate(bm, vec=(0, 0, H / 2), verts=bm.verts)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=12, use_grid_fill=True)
    for v in bm.verts:
        x, y, z = v.co
        k = _smooth((z - zt) / (zf - zt))                 # fully closed by the fold line
        y *= 1.0 - 0.9 * k                                # pinch the top closed
        if abs(abs(x) - W / 2) < 1e-4:                    # side gussets: V-shaped crease folded inwards
            g = 0.045 * (1 - min(1.0, abs(y) / (Dp / 2 * (1 - 0.9 * k) + 1e-6))) * (1 - k) * _smooth(z / 0.04)
            x -= math.copysign(g, x)
        x *= 1.0 - 0.06 * k                               # top slightly narrower where it is gathered
        v.co = (x, y, z)
    th = math.radians(rnd.uniform(86, 94))               # fold the flap over towards the front
    for v in bm.verts:
        if v.co.z > zf:
            dz = v.co.z - zf; y = v.co.y
            v.co.y = y * math.cos(th) - dz * math.sin(th); v.co.z = zf + y * math.sin(th) + dz * math.cos(th) + 0.006
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); me.materials.append(_kraft())
    dm = ob.modifiers.new("crumple", "DISPLACE"); dm.texture = _crumple_tex(); dm.strength = 0.004; dm.mid_level = 0.5; dm.texture_coords = "OBJECT"
    # printed label on the front (generic, no brand), stapled ticket on the fold
    col = LABELS[rnd.randrange(len(LABELS))]
    def part(nm, c, s, mat, rot=0.0, disk=False):
        p = bpy.data.meshes.new(nm); b2 = bmesh.new()
        if disk:
            bmesh.ops.create_cone(b2, cap_ends=True, segments=40, radius1=0.5, radius2=0.5, depth=1.0)
            bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "X"), verts=b2.verts)
        else: bmesh.ops.create_cube(b2, size=1.0)
        bmesh.ops.transform(b2, matrix=Matrix.Translation(Vector(c)) @ Matrix.Rotation(rot, 4, "Y") @ Matrix.Diagonal((*s, 1)), verts=b2.verts)
        b2.to_mesh(p); b2.free(); o = bpy.data.objects.new(nm, p); sc.collection.objects.link(o); p.materials.append(mat); o.parent = ob; return o
    fy = -Dp / 2 - 0.004
    lz = H * 0.36; lx = 0.0
    part(name + "Label", (0, fy, lz), (W * 0.52, 0.002, W * 0.52), _plain("BagLabel%d" % LABELS.index(col), col, 0.7), disk=True)
    part(name + "LabelRing", (0, fy - 0.0012, lz), (W * 0.40, 0.002, W * 0.40), _plain("BagLabelDot", (0.97, 0.95, 0.9), 0.6), disk=True)
    part(name + "LabelIn", (0, fy - 0.0024, lz), (W * 0.32, 0.002, W * 0.32), _plain("BagLabel%d" % LABELS.index(col), col, 0.7), disk=True)
    tx = rnd.choice((-1, 1)) * W * 0.27; tz = zt - 0.02                 # order ticket stapled to the front, under the fold
    part(name + "Ticket", (tx, fy - 0.001, tz - 0.06), (0.07, 0.0015, 0.12), _plain("Ticket", (0.97, 0.97, 0.95), 0.5), rnd.uniform(-0.12, 0.12))
    for k in range(4): part(name + "TicketLine", (tx, fy - 0.0028, tz - 0.03 - 0.022 * k), (0.045 - 0.01 * (k % 2), 0.0008, 0.004), _plain("Ink", (0.15, 0.15, 0.17), 0.6))
    part(name + "Staple", (tx, fy - 0.003, tz - 0.004), (0.016, 0.002, 0.003), _plain("Staple", (0.7, 0.7, 0.72), 0.25))
    return ob
