"""Entry point inside Blender:  <asset folder> <build|render|build+render> [previews] [temp folder]"""
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
import kit
folder, steps, what, tmp = a[0], a[1].split("+"), a[2].split(","), a[3]
if "build" in steps: import bl_build; bl_build.build(folder)
if "render" in steps: import bl_render; bl_render.render(folder, what, tmp)
