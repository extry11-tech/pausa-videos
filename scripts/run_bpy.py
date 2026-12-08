# Run a Blender script with the `bpy` Python module (pip install bpy), same arguments as `blender -b`:
#   python run_bpy.py <file.blend | -> <script.py> -- <args...>
import sys, runpy, os
import bpy
a = sys.argv
rest = a[a.index("--") + 1:] if "--" in a else []
blend, script = a[1], os.path.abspath(a[2])
if blend != "-":
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend))
sys.argv = ["blender", "--"] + rest
runpy.run_path(script, run_name="__main__")
