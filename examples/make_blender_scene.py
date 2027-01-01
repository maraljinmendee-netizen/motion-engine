"""Create an original 3D sculpture and keyframed orbit. Run inside Blender."""

import bpy, math, sys
from mathutils import Vector

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
s = bpy.context.scene
s.render.engine = "CYCLES"
s.cycles.device = "CPU"
s.cycles.samples = 16
s.cycles.use_denoising = False
s.render.resolution_x = 640
s.render.resolution_y = 360
s.render.resolution_percentage = 50
s.render.fps = 12
s.frame_start = 1
s.frame_end = 12
s.world.color = (0.035, 0.045, 0.055)


def material(name, color, metal=0.0, rough=0.4):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metal
    bs.inputs["Roughness"].default_value = rough
    return m


chrome = material("Warm steel", (0.40, 0.25, 0.14), 0.92, 0.20)
floor = material("Slate", (0.035, 0.055, 0.075), 0.2, 0.5)
bpy.ops.mesh.primitive_torus_add(
    major_radius=1.15,
    minor_radius=0.24,
    major_segments=64,
    minor_segments=16,
    location=(0, 0, 1.35),
    rotation=(0.8, 0.5, 0.1),
)
hero = bpy.context.object
hero.data.materials.append(chrome)
for poly in hero.data.polygons:
    poly.use_smooth = True
hero.rotation_euler = (0.8, 0.5, 0.1)
hero.keyframe_insert(data_path="rotation_euler", frame=1)
hero.rotation_euler = (1.1, 0.8, 0.6)
hero.keyframe_insert(data_path="rotation_euler", frame=12)
bpy.ops.mesh.primitive_plane_add(size=200)
bpy.context.object.data.materials.append(floor)


def point_at(obj, p):
    obj.rotation_euler = (Vector(p) - obj.location).to_track_quat("-Z", "Y").to_euler()


for pos, power, color, size in [
    ((3, -3, 6), 1800, (0.95, 0.65, 0.35), 4),
    ((-3, -2, 4), 1000, (0.15, 0.6, 1), 3),
    ((0, 4, 5), 1600, (1, 0.25, 0.10), 3),
]:
    bpy.ops.object.light_add(type="AREA", location=pos)
    obj = bpy.context.object
    obj.data.energy = power
    obj.data.color = color
    obj.data.shape = "DISK"
    obj.data.size = size
    point_at(obj, (0, 0, 1))
bpy.ops.object.camera_add(location=(4, -6, 3))
cam = bpy.context.object
point_at(cam, (0, 0, 1.2))
cam.data.lens = 52
s.camera = cam
cam.keyframe_insert(data_path="location", frame=1)
cam.keyframe_insert(data_path="rotation_euler", frame=1)
cam.location = (3.6, -6, 2.8)
point_at(cam, (0, 0, 1.2))
cam.keyframe_insert(data_path="location", frame=12)
cam.keyframe_insert(data_path="rotation_euler", frame=12)
s.frame_set(1)
output = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "sculpture.blend"
bpy.ops.wm.save_as_mainfile(filepath=output)
