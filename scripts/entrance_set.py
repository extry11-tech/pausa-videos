# Adds the entrance hall of the house to renders/kitchen.blend: a front door (hinged, opens inwards) onto a porch and the street,
# where the delivery rider waits. It sits at x = 21.5 (kitchen x 0, living room x 12, office x -14).
# Stores the door hinge / handle and where the hero and the rider stand (scene key "entrance") for director.py.
# Run: python run_bpy.py renders/kitchen.blend entrance_set.py -- <out_png|none> <samples> <width>
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "none"; SAMPLES = int(argv[1]) if len(argv) > 1 else 16; WIDTH = int(argv[2]) if len(argv) > 2 else 360
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "assets"); ROOT = os.path.dirname(HERE)
sc = bpy.context.scene

OX = 21.5; X0, X1, Y0, Y1, H = OX - 1.4, OX + 1.4, -2.4, 1.2, 2.6

def plain(name, col, rough=0.5, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name); b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = emit
    return m
def tex_mat(name, tex, scale, tint, rough=0.6):
    m = bpy.data.materials.new(name); nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    d = os.path.join(A, "tex_" + tex)
    if not os.path.isdir(d):
        print("MISSING tex", tex); b.inputs["Base Color"].default_value = (*tint, 1); b.inputs["Roughness"].default_value = rough; return m
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale,) * 3
    L(tc.outputs["UV"], mp.inputs["Vector"])
    def img(kind, nc=False):
        f = next((os.path.join(d, x) for x in os.listdir(d) if f"_{kind}." in x), None)
        if not f: return None
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(f, check_existing=True)
        if nc: n.image.colorspace_settings.name = "Non-Color"
        L(mp.outputs["Vector"], n.inputs["Vector"]); return n
    dif = img("Diffuse")
    if dif:
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
        L(dif.outputs["Color"], mx.inputs["A"]); mx.inputs["B"].default_value = (*tint, 1); L(mx.outputs["Result"], b.inputs["Base Color"])
    r = img("Rough", True)
    if r: L(r.outputs["Color"], b.inputs["Roughness"])
    else: b.inputs["Roughness"].default_value = rough
    return m
def quad(name, pts, mat, uv_scale=1.0):
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in pts]; f = bm.faces.new(vs); uvl = bm.loops.layers.uv.new()
    n = f.normal
    for l in f.loops:
        c = l.vert.co
        l[uvl].uv = ((c.x if abs(n.x) < 0.5 else c.y) * uv_scale, (c.z if abs(n.z) < 0.5 else c.y) * uv_scale)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); me.materials.append(mat); return ob
def box(name, c, s, mat, bevel=0.2):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(c)) @ Matrix.Diagonal((*s, 1)), verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); me.materials.append(mat)
    if bevel:
        bv = ob.modifiers.new("b", "BEVEL"); bv.width = min(min(s) * bevel, 0.01); bv.segments = 2
    return ob
def cyl(name, c, r, h, mat, seg=16):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h)
    bmesh.ops.translate(bm, vec=Vector(c), verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); me.materials.append(mat); return ob
def place(asset, loc, rot_z=0.0, scale=1.0):
    before = set(bpy.data.objects)
    if not os.path.exists(os.path.join(A, asset, asset + ".gltf")):
        print("MISSING asset", asset); return None
    bpy.ops.import_scene.gltf(filepath=os.path.join(A, asset, asset + ".gltf"))
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new("EN_" + asset, None); sc.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    root.location = loc; root.rotation_euler = (0, 0, math.radians(rot_z)); root.scale = (scale,) * 3
    return root


# ---------------------------------------------------------------- hall shell with the front door opening in the back wall (+Y = outside)
M_FLOOR = tex_mat("HallFloor", "laminate_floor_02", 0.5, (0.85, 0.78, 0.7), 0.5)
M_WALL = tex_mat("HallWall", "painted_plaster_wall", 0.4, (0.92, 0.86, 0.76), 0.85)
M_TRIM = plain("HallTrim", (0.95, 0.94, 0.9), 0.5)
DW, DH = 0.92, 2.08; DX0 = OX - 0.66; DX1 = DX0 + DW                  # door opening (hinge on the left as you face it from inside)
quad("EN_Floor", [(X0, Y0, 0), (X1, Y0, 0), (X1, Y1, 0), (X0, Y1, 0)], M_FLOOR)
quad("EN_Ceil", [(X0, Y1, H), (X1, Y1, H), (X1, Y0, H), (X0, Y0, H)], plain("HallCeil", (0.93, 0.92, 0.9), 0.9))
quad("EN_WallL", [(X0, Y0, 0), (X0, Y1, 0), (X0, Y1, H), (X0, Y0, H)], M_WALL)
quad("EN_WallR", [(X1, Y1, 0), (X1, Y0, 0), (X1, Y0, H), (X1, Y1, H)], M_WALL)
quad("EN_WallF", [(X1, Y0, 0), (X0, Y0, 0), (X0, Y0, H), (X1, Y0, H)], M_WALL)
quad("EN_WallB1", [(X0, Y1, 0), (DX0, Y1, 0), (DX0, Y1, H), (X0, Y1, H)], M_WALL)
quad("EN_WallB2", [(DX1, Y1, 0), (X1, Y1, 0), (X1, Y1, H), (DX1, Y1, H)], M_WALL)
quad("EN_WallB3", [(DX0, Y1, DH), (DX1, Y1, DH), (DX1, Y1, H), (DX0, Y1, H)], M_WALL)
box("EN_Skirting", (OX, Y0 + 0.01, 0.05), (2.8, 0.02, 0.1), M_TRIM, 0)
# thick wall around the opening (reveal) + frame
WT = 0.2
for nm, c, s in (("EN_RevealL", (DX0 - 0.04, Y1 + WT / 2, DH / 2), (0.08, WT, DH)), ("EN_RevealR", (DX1 + 0.04, Y1 + WT / 2, DH / 2), (0.08, WT, DH)),
                 ("EN_RevealT", ((DX0 + DX1) / 2, Y1 + WT / 2, DH + 0.04), (DW + 0.16, WT, 0.08))):
    box(nm, c, s, M_TRIM, 0.1)
box("EN_Threshold", ((DX0 + DX1) / 2, Y1 + WT / 2, 0.012), (DW, WT + 0.04, 0.024), plain("Threshold", (0.55, 0.5, 0.45), 0.3, 0.6), 0.2)
# outside: facade, porch, step, wall lamp, house number, doormat
M_FAC = plain("Facade", (0.78, 0.55, 0.42), 0.85)
FY = Y1 + WT
quad("EN_FacadeL", [(OX - 3.0, FY, 0), (DX0 - 0.08, FY, 0), (DX0 - 0.08, FY, 3.2), (OX - 3.0, FY, 3.2)], M_FAC)
quad("EN_FacadeR", [(DX1 + 0.08, FY, 0), (OX + 3.0, FY, 0), (OX + 3.0, FY, 3.2), (DX1 + 0.08, FY, 3.2)], M_FAC)
quad("EN_FacadeT", [(DX0 - 0.08, FY, DH + 0.08), (DX1 + 0.08, FY, DH + 0.08), (DX1 + 0.08, FY, 3.2), (DX0 - 0.08, FY, 3.2)], M_FAC)
box("EN_Porch", (OX, FY + 0.8, 0.06), (3.2, 1.6, 0.12), plain("PorchStone", (0.6, 0.58, 0.55), 0.8), 0.05)
box("EN_Step", (OX, FY + 1.75, 0.03), (1.6, 0.3, 0.06), plain("PorchStone2", (0.55, 0.53, 0.5), 0.8), 0.05)
box("EN_Doormat", ((DX0 + DX1) / 2, FY + 0.35, 0.125), (0.8, 0.5, 0.01), plain("Doormat", (0.35, 0.22, 0.12), 0.95), 0)
box("EN_WallLamp", (DX1 + 0.35, FY + 0.06, 1.95), (0.12, 0.12, 0.22), plain("WallLampGlass", (1.0, 0.85, 0.6), 0.3, emit=3.0), 0.3)
for k, c in enumerate((0.1, 0.1)): box("EN_HouseNo", (DX1 + 0.32 + 0.07 * k, FY + 0.01, 1.55), (0.05, 0.01, 0.09), plain("HouseNo", (0.1, 0.1, 0.1), 0.4), 0)
pl = bpy.data.lights.new("EN_PorchLight", "POINT"); pl.energy = 35; pl.color = (1.0, 0.8, 0.55); pl.shadow_soft_size = 0.1
po = bpy.data.objects.new("EN_PorchLight", pl); sc.collection.objects.link(po); po.location = (DX1 + 0.35, FY + 0.25, 1.9)
# the door: origin on the hinge, opens inwards (rotation_euler.z = -angle swings it towards -Y)
M_DOOR = plain("FrontDoor", (0.16, 0.24, 0.2), 0.45)
door = box("FrontDoor", (DW / 2, 0.0, DH / 2), (DW - 0.01, 0.05, DH - 0.01), M_DOOR, 0.15); door.location = (DX0, Y1 + 0.03, 0)
for zz, hh in ((0.55, 0.7), (1.45, 0.8)):
    for side in (-1, 1):
        p_ = box("FrontDoorPanel", (DW / 2, side * 0.027, zz), (DW - 0.24, 0.006, hh), plain("FrontDoorPanel", (0.13, 0.2, 0.17), 0.4), 0.2); p_.parent = door
M_BRASS = plain("Brass", (0.85, 0.65, 0.3), 0.25, 0.9)
for side in (-1, 1):                                  # lever handles inside (-Y) and outside (+Y)
    hb = box("FrontDoorHandle", (DW - 0.08, side * 0.05, 1.0), (0.14, 0.02, 0.025), M_BRASS, 0.4); hb.parent = door
    rs = box("FrontDoorRose", (DW - 0.08, side * 0.03, 1.0), (0.05, 0.01, 0.12), M_BRASS, 0.3); rs.parent = door
box("FrontDoorPeep", (DW / 2, 0.03, 1.55), (0.03, 0.02, 0.03), M_BRASS, 0.4).parent = door
box("FrontDoorKick", (DW / 2, 0.028, 0.1), (DW - 0.06, 0.004, 0.16), M_BRASS, 0).parent = door
box("EN_Bell", (DX1 + 0.2, FY + 0.01, 1.25), (0.05, 0.02, 0.08), M_BRASS, 0.3)

# ---------------------------------------------------------------- hall dressing
place("potted_plant_04", (X1 - 0.3, Y1 - 0.35, 0), 0, 1.1)
box("EN_ShoeCab", (X0 + 0.22, -0.6, 0.45), (0.4, 1.1, 0.9), plain("ShoeCab", (0.9, 0.88, 0.84), 0.5), 0.2)
box("EN_Mirror", (X0 + 0.012, -0.6, 1.6), (0.02, 0.6, 0.8), plain("MirrorFrame", (0.2, 0.15, 0.1), 0.4), 0.2)
box("EN_MirrorGlass", (X0 + 0.024, -0.6, 1.6), (0.004, 0.52, 0.72), plain("Mirror", (0.9, 0.92, 0.95), 0.02, 1.0), 0)
place("ceramic_vase_03", (X0 + 0.22, -0.35, 0.9), 0)
box("EN_Keys", (X0 + 0.25, -0.85, 0.915), (0.06, 0.03, 0.01), plain("Keys", (0.7, 0.7, 0.72), 0.25, 0.9), 0)
for k in range(3):                                    # coat hooks + coats on the right wall
    box("EN_Hook", (X1 - 0.02, -0.9 + 0.3 * k, 1.75), (0.04, 0.03, 0.03), M_BRASS, 0.3)
    box("EN_Coat", (X1 - 0.09, -0.9 + 0.3 * k, 1.35), (0.14, 0.26, 0.78), plain("Coat%d" % k, [(0.25, 0.3, 0.45), (0.55, 0.35, 0.2), (0.3, 0.3, 0.3)][k], 0.85), 0.4)
box("EN_Runner", (OX, -0.4, 0.004), (1.0, 2.4, 0.008), plain("Runner", (0.55, 0.2, 0.18), 0.95), 0)
place("modern_ceiling_lamp_01", (OX, -0.5, H - 1.17 * 0.7), 0, 0.7)
def area(name, loc, target, size, energy, col=(1, 1, 1)):
    l = bpy.data.lights.new(name, "AREA"); l.size = size; l.energy = energy; l.color = col
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o
area("EN_CeilFill", (OX, -0.5, H - 0.05), (OX, -0.5, 0), 1.8, 90, (1.0, 0.93, 0.85))
area("EN_CamFill", (OX + 0.8, -2.0, 1.6), (OX, 1.0, 1.2), 1.2, 45, (1.0, 0.97, 0.92))
area("EN_OutFill", ((DX0 + DX1) / 2, FY + 2.2, 2.2), ((DX0 + DX1) / 2, FY + 0.4, 1.2), 1.5, 60, (1.0, 0.92, 0.82))

sc["entrance"] = {"hinge": [DX0, Y1 + 0.03, 0.0], "width": DW, "handle_z": 1.0, "door_mid": [(DX0 + DX1) / 2, Y1 + 0.1, 0.0],
                  "hero": [DX1 + 0.32, Y1 - 0.5, 0.0], "rider": [(DX0 + DX1) / 2 + 0.05, FY + 0.5, 0.12], "ox": OX}
print("ENTRANCE built at", OX, flush=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "renders", "kitchen.blend"))
if OUT != "none":
    fd = bpy.data.objects["FrontDoor"]; fd.rotation_euler = (0, 0, -math.radians(80))
    cam = bpy.data.objects["Cam"]; cam.data.lens = 22; cam.animation_data_clear()
    cam.location = (OX + 1.1, -2.2, 1.6); cam.rotation_euler = (Vector((OX - 0.3, 1.6, 1.1)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    r = sc.render; r.resolution_x = WIDTH; r.resolution_y = int(WIDTH * 16 / 9) // 2 * 2; sc.cycles.samples = SAMPLES
    r.filepath = os.path.abspath(OUT); bpy.ops.render.render(write_still=True); print("RENDERED", r.filepath)
