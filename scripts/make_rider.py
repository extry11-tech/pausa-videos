# Delivery rider for the shorts: a younger man, built with MPFB2 like Dad (same builder, other body / skin / hair / clothes).
#   blender -b --factory-startup -P make_rider.py -- <out_dir>
# Saves ready/rider_ready.blend (Rider_rig + Rider_body with every face key the director uses) and test portraits.
import bpy, sys, os, math
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1]); os.makedirs(OUT, exist_ok=True)

# reuse the pack's character builder (everything in family.py before it makes Mom and Kid)
src = open(os.path.join(HERE, "family.py")).read().split("MOM, MOMB, MOMO = make(")[0]
src = src.replace('    img = bpy.data.images.load(os.path.join(HERE, "tex", tex), check_existing=True)',
                  '    img = bpy.data.images.load(os.path.join(HERE, "tex", tex), check_existing=True) if tex else None')
src = src.replace("                    if n.type == \"TEX_IMAGE\" and n.image and \"diffuse\" in n.image.filepath.lower():",
                  "                    if img and n.type == \"TEX_IMAGE\" and n.image and \"diffuse\" in n.image.filepath.lower():")
sys.argv = [sys.argv[0], "--", OUT, "16", "512", "none"]
exec(compile(src, os.path.join(HERE, "family.py"), "exec"), globals())
EXPR.update({"worried": sym(browInnerUp=0.8, mouthFrown_=0.35, mouthStretch_=0.25, eyeWide_=0.3),
             "content": sym(mouthSmile_=0.38, cheekSquint_=0.2, browOuterUp_=0.1)})

# pick asset names that exist in this MPFB install (names differ a little between asset-pack versions)
import glob
DATA = glob.glob(os.path.expanduser("~/.config/blender/*/extensions/.user/blender_org/mpfb/data"))[0]
def have(kind, names):
    for n in names:
        if os.path.exists(os.path.join(DATA, kind, n, n + (".mhmat" if kind == "skins" else ".mhclo"))): return n
    avail = sorted(os.listdir(os.path.join(DATA, kind))); print("AVAILABLE", kind, avail)
    return next(a for a in avail if any(k in a for k in names[-1:]))
hair = have("hair", ["short04", "short01", "short03", "short02"])
suit = have("clothes", ["male_casualsuit06", "male_casualsuit03", "male_casualsuit02", "male_casualsuit04"])
shoes = have("clothes", ["shoes05", "shoes01", "shoes02"])
skin = have("skins", ["young_african_male", "young_asian_male", "young_caucasian_male"])
brows = have("eyebrows", ["eyebrow003", "eyebrow001", "eyebrow007"])
print("RIDER ASSETS", hair, suit, shoes, skin, brows, flush=True)

DAD, DADB, DADO = make("Rider",
    {"gender": 1.0, "age": 0.45, "muscle": 0.6, "weight": 0.45, "height": 0.62, "proportions": 0.6,
     "race": {"caucasian": 0.25, "asian": 0.1, "african": 0.65}},
    [T("head-oval", 0.3), T("r-eye-scale-incr", 0.25), T("l-eye-scale-incr", 0.25), T("chin-width-incr", 0.1)],
    hair, brows, suit, shoes, skin, None)
bpy.context.view_layer.objects.active = DAD; bpy.ops.object.mode_set(mode="POSE")
D.relaxed_hands(DAD); D.pose_arms(DAD)
for sd, sx in (("L", 1), ("R", -1)):
    D.rot_world(DAD, DAD.pose.bones["upperleg01." + sd], Vector((0, 1, 0)), sx * 4.5)
    D.rot_world(DAD, DAD.pose.bones["foot." + sd], Vector((0, 1, 0)), -sx * 4.5)
bpy.ops.object.mode_set(mode="OBJECT"); bpy.context.view_layer.update()
for o in DADO:
    if o.type == "MESH" and o.name.startswith("Human.") and not o.parent: o.parent = DAD
os.makedirs(os.path.join(ROOT, "ready"), exist_ok=True)

# test portraits: neutral / shock / happy, plus full body
sc = bpy.context.scene
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
for nm, en, rot, loc in (("Key", 900, (55, 0, 35), (1.5, -2.5, 2.6)), ("Fill", 300, (60, 0, -40), (-2, -2, 2.2))):
    L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "AREA")); L.data.energy = en; L.data.size = 2
    L.location = loc; L.rotation_euler = [math.radians(a) for a in rot]; sc.collection.objects.link(L)
sc.world = bpy.data.worlds.new("W"); sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.32, 0.34, 0.37, 1)
r = sc.render; r.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.use_denoising = True
r.resolution_x = 512; r.resolution_y = 640
head = DAD.matrix_world @ DAD.pose.bones["head"].head
for v in ("full", "neutral", "shock", "happy"):
    set_expr(DADB, "neutral" if v == "full" else v)
    if v == "full": cam.location = (0, -4.2, 1.0); tgt = Vector((0, 0, 0.9)); cam.data.lens = 50
    else: cam.location = head + Vector((0, -0.75, 0.05)); tgt = head + Vector((0, 0, 0.04)); cam.data.lens = 70
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    r.filepath = os.path.join(OUT, f"rider_{v}.png"); bpy.ops.render.render(write_still=True); print("RENDERED", v, flush=True)
set_expr(DADB, "neutral")
for o in (cam,) + tuple(o for o in bpy.data.objects if o.type == "LIGHT"): bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.file.pack_all()                     # skin, clothes, hair textures live in the MPFB install: put them inside the file
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "ready", "rider_ready.blend"))
print("SAVED rider_ready.blend", tuple(round(x, 2) for x in DADB.dimensions), flush=True)
