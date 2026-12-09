# Adds a home office (desk, laptop, office chair, shelves, window to the street) and street lamps to renders/kitchen.blend.
# The office sits at x = -14 (the kitchen is at x 0, the living room at x 12); its window looks onto the same street.
# Also stores where things are (scene keys) for director.py: office seat / desk / laptop, and the pavement line to walk on.
# Run: python run_bpy.py renders/kitchen.blend office_set.py -- <out_png|none> <samples> <width>
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "none"; SAMPLES = int(argv[1]) if len(argv) > 1 else 16; WIDTH = int(argv[2]) if len(argv) > 2 else 360
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "assets"); ROOT = os.path.dirname(HERE)
sc = bpy.context.scene

OX = -14.0; X0, X1, Y0, Y1, H = OX - 2.2, OX + 2.2, -3.0, 1.2, 2.6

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
    root = bpy.data.objects.new("OF_" + asset, None); sc.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    root.location = loc; root.rotation_euler = (0, 0, math.radians(rot_z)); root.scale = (scale,) * 3
    return root

# ---------------------------------------------------------------- room shell
M_FLOOR = tex_mat("OfficeFloor", "laminate_floor_02", 0.5, (0.95, 0.9, 0.85), 0.55)
M_WALL = tex_mat("OfficeWall", "painted_plaster_wall", 0.4, (0.78, 0.84, 0.86), 0.85)
M_TRIM = plain("OfficeTrim", (0.93, 0.93, 0.9), 0.5)
quad("OF_Floor", [(X0, Y0, 0), (X1, Y0, 0), (X1, Y1, 0), (X0, Y1, 0)], M_FLOOR)
quad("OF_Ceil", [(X0, Y1, H), (X1, Y1, H), (X1, Y0, H), (X0, Y0, H)], plain("OfficeCeil", (0.92, 0.92, 0.9), 0.9))
quad("OF_WallL", [(X0, Y0, 0), (X0, Y1, 0), (X0, Y1, H), (X0, Y0, H)], M_WALL)
quad("OF_WallR", [(X1, Y1, 0), (X1, Y0, 0), (X1, Y0, H), (X1, Y1, H)], M_WALL)
quad("OF_WallF", [(X1, Y0, 0), (X0, Y0, 0), (X0, Y0, H), (X1, Y0, H)], M_WALL)
WIN = (OX + 0.35, OX + 1.85, 0.95, 2.2)                    # window on the back wall, behind the hero's left shoulder
wx0, wx1, wz0, wz1 = WIN
quad("OF_WallB1", [(X0, Y1, 0), (wx0, Y1, 0), (wx0, Y1, H), (X0, Y1, H)], M_WALL)
quad("OF_WallB2", [(wx1, Y1, 0), (X1, Y1, 0), (X1, Y1, H), (wx1, Y1, H)], M_WALL)
quad("OF_WallB3", [(wx0, Y1, 0), (wx1, Y1, 0), (wx1, Y1, wz0), (wx0, Y1, wz0)], M_WALL)
quad("OF_WallB4", [(wx0, Y1, wz1), (wx1, Y1, wz1), (wx1, Y1, H), (wx0, Y1, H)], M_WALL)
for nm, c, s in (("OF_WinT", ((wx0 + wx1) / 2, Y1, wz1), (wx1 - wx0 + 0.1, 0.1, 0.06)), ("OF_WinB", ((wx0 + wx1) / 2, Y1 - 0.04, wz0), (wx1 - wx0 + 0.14, 0.16, 0.04)),
                 ("OF_WinL", (wx0, Y1, (wz0 + wz1) / 2), (0.06, 0.1, wz1 - wz0)), ("OF_WinR", (wx1, Y1, (wz0 + wz1) / 2), (0.06, 0.1, wz1 - wz0)),
                 ("OF_WinM", ((wx0 + wx1) / 2, Y1, (wz0 + wz1) / 2), (0.035, 0.08, wz1 - wz0))):
    box(nm, c, s, M_TRIM, 0.1)
box("OF_Skirting", (OX, Y1 - 0.01, 0.05), (4.4, 0.02, 0.1), M_TRIM, 0)

# ---------------------------------------------------------------- desk, chair, laptop
DESK = Vector((OX, -0.5, 0.74))                          # desk top centre; the hero sits behind it facing -Y (towards the camera side)
M_DESK = plain("DeskWood", (0.55, 0.38, 0.24), 0.45); M_LEG = plain("DeskLeg", (0.08, 0.08, 0.09), 0.35, 0.8)
box("OF_DeskTop", (DESK.x, DESK.y, DESK.z - 0.02), (1.4, 0.72, 0.04), M_DESK, 0.3)
for dx in (-0.66, 0.66):
    for dy in (-0.32, 0.32): box("OF_DeskLeg", (DESK.x + dx, DESK.y + dy, (DESK.z - 0.04) / 2), (0.04, 0.04, DESK.z - 0.04), M_LEG, 0.2)
box("OF_DeskPanel", (DESK.x, DESK.y - 0.33, 0.5), (1.3, 0.02, 0.36), M_DESK, 0.2)       # modesty panel on the camera side
# laptop: base on the desk, screen hinged at the far edge (towards the camera), tilted back towards the hero
LAP = Vector((DESK.x - 0.02, DESK.y + 0.1, DESK.z))
M_ALU = plain("LaptopAlu", (0.62, 0.63, 0.66), 0.3, 0.9); M_KEYS = plain("LaptopKeys", (0.06, 0.06, 0.07), 0.6)
box("OF_LapBase", (LAP.x, LAP.y, LAP.z + 0.008), (0.34, 0.235, 0.016), M_ALU, 0.3)
box("OF_LapKeys", (LAP.x, LAP.y + 0.02, LAP.z + 0.0165), (0.29, 0.1, 0.002), M_KEYS, 0)
box("OF_LapPad", (LAP.x, LAP.y + 0.085, LAP.z + 0.0165), (0.1, 0.055, 0.001), plain("LapPad", (0.5, 0.51, 0.54), 0.3, 0.6), 0)
hinge = Vector((LAP.x, LAP.y - 0.115, LAP.z + 0.016)); tilt = math.radians(18)            # screen leans back 18 deg from vertical
lid = box("OF_LapLid", (0, 0, 0.115), (0.34, 0.008, 0.23), M_ALU, 0.3)
lid.location = hinge; lid.rotation_euler = (tilt, 0, 0)
lsm = bpy.data.materials.new("LaptopScreen"); nt = lsm.node_tree; bs = nt.nodes["Principled BSDF"]
bs.inputs["Base Color"].default_value = (0, 0, 0, 1); bs.inputs["Roughness"].default_value = 0.1; bs.inputs["Emission Strength"].default_value = 1.3
sp = os.path.join(ROOT, "work", "screens", "screen_laptop.png")
if os.path.exists(sp):
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(sp); tx.image.pack(); nt.links.new(tx.outputs["Color"], bs.inputs["Emission Color"])
else: bs.inputs["Emission Color"].default_value = (0.85, 0.9, 0.95, 1)
bm = bmesh.new(); hw, hh = 0.155, 0.097
vs = [bm.verts.new((x, 0.0045, 0.115 + z)) for x, z in ((hw, -hh), (-hw, -hh), (-hw, hh), (hw, hh))]   # faces +Y (the hero); u runs left->right for him
f = bm.faces.new(vs); uvl = bm.loops.layers.uv.new()
for l, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uvl].uv = c
me = bpy.data.meshes.new("OF_LapScreen"); bm.to_mesh(me); bm.free(); scr = bpy.data.objects.new("OF_LapScreen", me); sc.collection.objects.link(scr)
me.materials.append(lsm); scr.parent = lid
glow = bpy.data.lights.new("OF_ScreenGlow", "AREA"); glow.size = 0.3; glow.energy = 6; glow.color = (0.8, 0.9, 1.0)
go = bpy.data.objects.new("OF_ScreenGlow", glow); sc.collection.objects.link(go); go.location = hinge + Vector((0, 0.06, 0.12))
go.rotation_euler = (Vector((LAP.x, 0.1, 1.15)) - go.location).to_track_quat("-Z", "Y").to_euler()
# mouse, mug, notebook, desk lamp
box("OF_Mouse", (LAP.x + 0.3, LAP.y + 0.06, LAP.z + 0.015), (0.06, 0.1, 0.03), plain("MouseBlack", (0.05, 0.05, 0.06), 0.4), 0.45)
cyl("OF_Mug", (LAP.x - 0.42, LAP.y + 0.1, LAP.z + 0.05), 0.04, 0.1, plain("MugWhite", (0.92, 0.9, 0.86), 0.3), 20)
box("OF_Notebook", (LAP.x - 0.4, LAP.y - 0.12, LAP.z + 0.008), (0.17, 0.23, 0.016), plain("NoteRed", (0.7, 0.15, 0.12), 0.6), 0.3).rotation_euler = (0, 0, 0.25)
LPX = DESK.x + 0.55; M_LAMP = plain("LampBlack", (0.06, 0.06, 0.07), 0.35, 0.6)
cyl("OF_LampBase", (LPX, DESK.y - 0.2, DESK.z + 0.01), 0.07, 0.02, M_LAMP)
cyl("OF_LampArm", (LPX, DESK.y - 0.2, DESK.z + 0.22), 0.012, 0.42, M_LAMP)
sh = cyl("OF_LampShade", (LPX - 0.08, DESK.y - 0.15, DESK.z + 0.43), 0.07, 0.12, M_LAMP); sh.rotation_euler = (0.3, -0.9, 0)
ll = bpy.data.lights.new("OF_DeskLamp", "POINT"); ll.energy = 12; ll.color = (1.0, 0.78, 0.5); ll.shadow_soft_size = 0.04
lo = bpy.data.objects.new("OF_DeskLamp", ll); sc.collection.objects.link(lo); lo.location = (LPX - 0.12, DESK.y - 0.12, DESK.z + 0.36)
# office chair (seat, back, gas lift, 5-star base) behind the desk
SEAT = Vector((OX, -0.02, 0.0)); SEAT_Z = 0.49
M_CH = plain("ChairFabric", (0.12, 0.13, 0.15), 0.8); M_CHM = plain("ChairMetal", (0.25, 0.25, 0.27), 0.3, 0.9)
box("OF_ChairSeat", (SEAT.x, SEAT.y + 0.04, SEAT_Z - 0.04), (0.5, 0.48, 0.08), M_CH, 0.4)
box("OF_ChairBack", (SEAT.x, SEAT.y + 0.32, SEAT_Z + 0.34), (0.46, 0.07, 0.56), M_CH, 0.4).rotation_euler = (math.radians(-8), 0, 0)
cyl("OF_ChairLift", (SEAT.x, SEAT.y + 0.04, (SEAT_Z - 0.08) / 2 + 0.06), 0.025, SEAT_Z - 0.2, M_CHM)
for k in range(5):
    a = 2 * math.pi * k / 5; b_ = box("OF_ChairLeg", (SEAT.x + 0.16 * math.sin(a), SEAT.y + 0.04 + 0.16 * math.cos(a), 0.07), (0.04, 0.32, 0.03), M_CHM, 0.2)
    b_.rotation_euler = (0, 0, -a)
    cyl("OF_ChairWheel", (SEAT.x + 0.3 * math.sin(a), SEAT.y + 0.04 + 0.3 * math.cos(a), 0.03), 0.03, 0.03, M_CH)

# ---------------------------------------------------------------- dressing: shelves, books, plant, pictures, ceiling lamp
SHX, SHY = OX - 1.3, Y1 - 0.3                              # shelf unit against the back wall (same placement as room_set.py)
place("wooden_display_shelves_01", (SHX, SHY, 0), 90)
place("book_encyclopedia_set_01", (SHX - 0.3, SHY, 0.785), 0, 0.62)
place("ceramic_vase_03", (SHX + 0.32, SHY, 0.785), 0)
place("alarm_clock_01", (SHX, SHY, 1.165), 0)
place("potted_plant_04", (SHX - 0.32, SHY, 1.545), 0)
place("book_encyclopedia_set_01", (SHX + 0.05, SHY, 0.405), 0, 0.62)
place("potted_plant_01", (OX + 1.95, Y1 - 0.35, 0), 0, 1.1)
place("modern_ceiling_lamp_01", (OX, -0.8, H - 1.17 * 0.8), 0, 0.8)
for nm, px, cols in (("OF_PosterA", X0 + 0.015, ((0.95, 0.55, 0.3), (0.2, 0.45, 0.6), (0.95, 0.85, 0.6))),):
    box(nm + "Frame", (px, -0.9, 1.55), (0.03, 0.62, 0.82), plain("PosterFrame", (0.08, 0.07, 0.06), 0.5), 0.2)
    for k, c in enumerate(cols): box(nm + str(k), (px + 0.017, -0.9 - 0.18 + 0.18 * k, 1.55 - 0.1 * (k - 1)), (0.004, 0.16, 0.5 - 0.1 * k), plain("Poster%d" % k, c, 0.8), 0)
box("OF_Whiteboard", (X1 - 0.015, -1.3, 1.5), (0.02, 1.1, 0.7), plain("Whiteboard", (0.95, 0.95, 0.95), 0.25), 0.2)
for k in range(4): box("OF_WbNote", (X1 - 0.028, -1.65 + 0.22 * k, 1.62 - 0.12 * (k % 2)), (0.004, 0.12, 0.12), plain("Note%d" % k, [(1, 0.9, 0.3), (0.5, 0.85, 1), (1, 0.6, 0.7), (0.6, 0.95, 0.6)][k], 0.8), 0)
place("side_table_01", (OX + 1.45, -0.1, 0), 0, 0.9)
box("OF_Rug", (OX, -0.6, 0.004), (2.4, 1.9, 0.008), plain("RugBlue", (0.2, 0.3, 0.42), 0.95), 0)

# ---------------------------------------------------------------- lights for the office
def area(name, loc, target, size, energy, col=(1, 1, 1)):
    l = bpy.data.lights.new(name, "AREA"); l.size = size; l.energy = energy; l.color = col
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o
area("OF_WindowFill", ((wx0 + wx1) / 2, Y1 - 0.15, 1.6), (OX, -0.5, 1.0), 1.4, 150, (0.85, 0.92, 1.0))
area("OF_CeilFill", (OX, -0.8, H - 0.05), (OX, -0.8, 0), 2.2, 110, (1.0, 0.95, 0.88))
area("OF_CamFill", (OX - 0.6, -2.6, 1.6), (OX, 0, 1.1), 1.4, 60, (1.0, 0.97, 0.92))

# ---------------------------------------------------------------- street lamps (lit at night by director.py) on both pavements
SY = 1.8                                                  # street.build origin (kitchen back wall)
M_POST = plain("PostPaintN", (0.1, 0.12, 0.1), 0.5); M_BULB = plain("LampBulb", (1.0, 0.85, 0.6), 0.3, emit=0.0)
n = 0
for lx, ly, face in ((-6.5, SY + 15.55, -1), (2.8, SY + 15.55, -1), (10.8, SY + 15.55, -1), (-9.0, SY + 7.2, 1), (14.0, SY + 7.2, 1)):
    cyl("StLampPost", (lx, ly, 2.0), 0.06, 4.0, M_POST, 12)
    box("StLampHead", (lx, ly + 0.4 * face, 4.0), (0.25, 0.8, 0.12), M_POST, 0.3)
    box("StLampBulb", (lx, ly + 0.55 * face, 3.93), (0.16, 0.36, 0.02), M_BULB, 0)
    pl = bpy.data.lights.new(f"StreetLight{n}", "POINT"); pl.energy = 0; pl.color = (1.0, 0.78, 0.5); pl.shadow_soft_size = 0.15
    po = bpy.data.objects.new(f"StreetLight{n}", pl); sc.collection.objects.link(po); po.location = (lx, ly + 0.55 * face, 3.8); n += 1
pl = bpy.data.lights.new(f"StreetLight{n}", "POINT"); pl.energy = 0; pl.color = (1.0, 0.78, 0.5); pl.shadow_soft_size = 0.15   # the old lamp in street.py
po = bpy.data.objects.new(f"StreetLight{n}", pl); sc.collection.objects.link(po); po.location = (3.0, SY + 7.6, 3.8)

sc["office"] = {"seat": list(SEAT), "seat_z": SEAT_Z, "desk": list(DESK), "laptop": list(LAP), "screen": list(hinge + Vector((0, 0.03, 0.11))), "ox": OX}
sc["walk"] = {"y": SY + 14.35, "x_end": -7.0, "x_max": 26.0}        # far pavement, walking towards -X, houses behind him
print("OFFICE built at", OX, "| street lamps", n + 1, flush=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "renders", "kitchen.blend"))
if OUT != "none":
    cam = bpy.data.objects["Cam"]; cam.data.lens = 24; cam.animation_data_clear()
    cam.location = (OX - 1.5, -2.7, 1.55); cam.rotation_euler = (Vector((OX + 0.1, 0.2, 0.9)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    r = sc.render; r.resolution_x = WIDTH; r.resolution_y = int(WIDTH * 16 / 9) // 2 * 2; sc.cycles.samples = SAMPLES
    r.filepath = os.path.abspath(OUT); bpy.ops.render.render(write_still=True); print("RENDERED", r.filepath)
