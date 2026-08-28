import bpy
import math
import os
from mathutils import Vector, Matrix


# Louisville FE3228 / FE3200
# Units: meters. Z = ladder length, X = ladder width, Y = stacked depth.
# Verified references:
# - nominal total length: 28 ft
# - section length: 14 ft
# - maximum extended length: 25 ft (7.62 m)
# - 14 rungs per section, 12 in pitch
# - base outside width: 17 1/16 in; fly outside width: 16 1/16 in
# - rail depth: 3 1/4 in; D-rung depth: 1 1/2 in
# - MAXLOCK PK1094: 11 3/8 x 5 1/2 in
# - swivel shoe PK137: 6 1/4 x 2 1/2 in

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.path.join(OUT_DIR, "Louisville_FE3228_animable.blend")
GLB_PATH = os.path.join(OUT_DIR, "Louisville_FE3228_animable.glb")
PREVIEW_PATH = os.path.join(OUT_DIR, "Louisville_FE3228_preview.png")
DETAIL_PATH = os.path.join(OUT_DIR, "Louisville_FE3228_detail.png")
TOP_DETAIL_PATH = os.path.join(OUT_DIR, "Louisville_FE3228_detail_polea.png")
BRAND_DETAIL_PATH = os.path.join(OUT_DIR, "Louisville_FE3228_detail_marca.png")
SIDE_DETAIL_PATH = os.path.join(OUT_DIR, "Louisville_FE3228_detail_lateral.png")

INCH = 0.0254
FOOT = 0.3048

SECTION_LENGTH = 14.0 * FOOT
MAX_EXTENDED_LENGTH = 25.0 * FOOT
EXTENSION_MAX = MAX_EXTENDED_LENGTH - SECTION_LENGTH
RUNG_PITCH = 12.0 * INCH
RUNG_COUNT_SECTION = 14

BASE_OUTSIDE_WIDTH = (17.0 + 1.0 / 16.0) * INCH
FLY_OUTSIDE_WIDTH = (16.0 + 1.0 / 16.0) * INCH
BASE_INSIDE_WIDTH = (14.0 + 11.0 / 16.0) * INCH
FLY_INSIDE_WIDTH = (13.0 + 11.0 / 16.0) * INCH
BASE_RAIL_WIDTH = (BASE_OUTSIDE_WIDTH - BASE_INSIDE_WIDTH) / 2.0
FLY_RAIL_WIDTH = (FLY_OUTSIDE_WIDTH - FLY_INSIDE_WIDTH) / 2.0
RAIL_DEPTH = 3.25 * INCH
STACK_OFFSET_Y = 3.0 * INCH

RUNG_DEPTH = 1.5 * INCH
RUNG_HEIGHT = 1.18 * INCH
RUNG_END_MARGIN = (SECTION_LENGTH - (RUNG_COUNT_SECTION - 1) * RUNG_PITCH) / 2.0

MAXLOCK_LENGTH = (11.0 + 3.0 / 8.0) * INCH
MAXLOCK_WIDTH = 5.5 * INCH
SHOE_LENGTH = 6.25 * INCH
SHOE_WIDTH = 2.5 * INCH


def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials,
                       bpy.data.cameras, bpy.data.lights):
        pass


def collection(name, parent=None):
    c = bpy.data.collections.new(name)
    if parent:
        parent.children.link(c)
    else:
        bpy.context.scene.collection.children.link(c)
    return c


def move_to_collection(obj, target):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    target.objects.link(obj)


def parent_keep_world(obj, parent):
    world = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_world = world


def make_material(name, color, metallic=0.0, roughness=0.45):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is None:
        bsdf = mat.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    return mat


def add_empty(name, location=(0, 0, 0), parent=None, coll=None):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = 'PLAIN_AXES'
    obj.empty_display_size = 0.12
    obj.location = location
    (coll or bpy.context.scene.collection).objects.link(obj)
    if parent:
        parent_keep_world(obj, parent)
    return obj


def add_box(name, dims, location, material, parent=None, coll=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material:
        obj.data.materials.append(material)
    if bevel > 0:
        mod = obj.modifiers.new('Edge softness', 'BEVEL')
        mod.width = bevel
        mod.segments = 2
    if coll:
        move_to_collection(obj, coll)
    if parent:
        parent_keep_world(obj, parent)
    return obj


def add_cylinder(name, radius, depth, location, material, rotation=(0, 0, 0),
                 parent=None, coll=None, vertices=16, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth,
                                       location=location, rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    if material:
        obj.data.materials.append(material)
    if bevel > 0:
        mod = obj.modifiers.new('Edge softness', 'BEVEL')
        mod.width = bevel
        mod.segments = 2
    if coll:
        move_to_collection(obj, coll)
    if parent:
        parent_keep_world(obj, parent)
    return obj


def add_torus(name, major_radius, minor_radius, location, rotation, material,
              parent=None, coll=None, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major_radius, minor_radius=minor_radius,
                                    major_segments=12, minor_segments=5,
                                    location=location, rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if coll:
        move_to_collection(obj, coll)
    if parent:
        parent_keep_world(obj, parent)
    return obj


def add_curve_tube(name, points, radius, material, parent=None, coll=None,
                   cyclic=False, resolution=2, smooth=True):
    data = bpy.data.curves.new(name + '_Curve', type='CURVE')
    data.dimensions = '3D'
    data.resolution_u = 2
    data.bevel_depth = radius
    data.bevel_resolution = resolution
    data.resolution_u = 2
    spline = data.splines.new('NURBS' if smooth and len(points) > 3 else 'POLY')
    spline.points.add(len(points) - 1)
    for p, co in zip(spline.points, points):
        p.co = (*co, 1.0)
    if spline.type == 'NURBS':
        spline.order_u = min(3, len(points))
        spline.use_endpoint_u = not cyclic
    spline.use_cyclic_u = cyclic
    obj = bpy.data.objects.new(name, data)
    (coll or bpy.context.scene.collection).objects.link(obj)
    obj.data.materials.append(material)
    if parent:
        parent_keep_world(obj, parent)
    return obj


def convert_to_mesh(obj):
    if obj.type == 'MESH':
        return obj
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target='MESH')
    obj.select_set(False)
    return obj


def apply_modifiers(obj):
    if obj.type != 'MESH':
        return
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    for mod in list(obj.modifiers):
        try:
            bpy.ops.object.modifier_apply(modifier=mod.name)
        except RuntimeError:
            pass
    obj.select_set(False)


def join_objects(objects, name):
    objects = [o for o in objects if o and o.type == 'MESH']
    if not objects:
        return None
    if len(objects) == 1:
        objects[0].name = name
        return objects[0]
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    active = objects[0]
    bpy.context.view_layer.objects.active = active
    bpy.ops.object.join()
    active.name = name
    active.select_set(False)
    return active


def d_rung_mesh(name, length, z, y, material, parent, coll, rail_width):
    # Serration is included directly in the cross-section, avoiding separate geometry.
    profile = []
    serrations = 12
    for i in range(serrations + 1):
        yy = -RUNG_DEPTH / 2 + (RUNG_DEPTH * i / serrations)
        zz = RUNG_HEIGHT / 2 + (0.00135 if i % 2 else 0.0)
        profile.append((yy, zz))
    # Elliptical underside from right to left.
    for i in range(1, 11):
        angle = math.pi * i / 10.0
        yy = (RUNG_DEPTH / 2) * math.cos(angle)
        zz = RUNG_HEIGHT / 2 - RUNG_HEIGHT * math.sin(angle)
        profile.append((yy, zz))

    x0, x1 = -length / 2, length / 2
    verts = []
    for x in (x0, x1):
        for yy, zz in profile:
            verts.append((x, y + yy, z + zz))
    n = len(profile)
    faces = []
    faces.append(tuple(range(n - 1, -1, -1)))
    faces.append(tuple(range(n, 2 * n)))
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    mesh = bpy.data.meshes.new(name + '_Mesh')
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    coll.objects.link(obj)
    obj.data.materials.append(material)
    parent_keep_world(obj, parent)
    bevel = obj.modifiers.new('Soft aluminum edges', 'BEVEL')
    bevel.width = 0.0009
    bevel.segments = 2
    return obj


def add_rung_reinforcement(prefix, index, side, outside_width, rail_width,
                           rung_z, y, material, parent, coll):
    # Small chamfered aluminum plate joining each rung to each rail. In front
    # view it reads as the diagonal stamped reinforcement visible in the photos.
    sign = -1 if side == 'L' else 1
    inner_edge = sign * (outside_width / 2 - rail_width)
    a = (inner_edge - sign * 0.002, rung_z - 0.060)
    b = (inner_edge - sign * 0.058, rung_z - 0.012)
    dx, dz = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dz)
    nx, nz = -dz / length * 0.006, dx / length * 0.006
    points = [(a[0] + nx, a[1] + nz),
              (b[0] + nx, b[1] + nz),
              (b[0] - nx * 0.55, b[1] - nz * 0.55),
              (a[0] - nx * 0.55, a[1] - nz * 0.55)]
    plate = extruded_polygon_xz(
        f'{prefix}_RUNG_{index:02d}_REINFORCEMENT_{side}', points, 0.004,
        y - RUNG_DEPTH / 2 - 0.002, material, parent, coll)
    bevel = plate.modifiers.new('Chamfered plate edges', 'BEVEL')
    bevel.width = 0.0012
    bevel.segments = 1
    return plate


def add_rail_pair(prefix, outside_width, rail_width, y, parent, coll,
                  orange, gray, aluminum, rung_material):
    parts = []
    x = outside_width / 2 - rail_width / 2
    for side, sx in (('L', -x), ('R', x)):
        rail = add_box(f'{prefix}_RAIL_{side}',
                       (rail_width, RAIL_DEPTH, SECTION_LENGTH),
                       (sx, y, SECTION_LENGTH / 2), orange, parent, coll, 0.0035)
        parts.append(rail)
        cap = add_box(f'{prefix}_END_CAP_{side}',
                      (rail_width + 0.004, RAIL_DEPTH + 0.004, 0.035),
                      (sx, y, SECTION_LENGTH + 0.014), gray, parent, coll, 0.004)
        parts.append(cap)

    # Exactly 1 mm of visible rung beyond each outside rail face.
    rung_length = outside_width + 0.002
    for i in range(RUNG_COUNT_SECTION):
        z = RUNG_END_MARGIN + i * RUNG_PITCH
        rung = d_rung_mesh(f'{prefix}_RUNG_{i+1:02d}', rung_length, z, y - 0.001,
                           rung_material, parent, coll, rail_width)
        parts.append(rung)
        for side in ('L', 'R'):
            parts.append(add_rung_reinforcement(
                prefix, i + 1, side, outside_width, rail_width, z, y,
                aluminum, parent, coll))
    return parts


def add_slide_guides(base_parent, fly_parent, base_coll, fly_coll, aluminum):
    # Two visibly independent pads per guide station. The former solid block made
    # both ladder sections look fused together.
    parts = []
    base_x = BASE_OUTSIDE_WIDTH / 2 - BASE_RAIL_WIDTH / 2
    fly_x = FLY_OUTSIDE_WIDTH / 2 - FLY_RAIL_WIDTH / 2
    for side, sign in (('L', -1), ('R', 1)):
        for idx, z in enumerate((0.32, SECTION_LENGTH - 0.32), 1):
            base_pad = add_box(f'BASE_GUIDE_PAD_{side}_{idx}',
                               (BASE_RAIL_WIDTH + 0.010,
                                RAIL_DEPTH + 0.009, 0.070),
                               (sign * base_x, 0.0, z - 0.010), aluminum,
                               base_parent, base_coll, 0.003)
            fly_pad = add_box(f'FLY_GUIDE_PAD_{side}_{idx}',
                              (FLY_RAIL_WIDTH + 0.009,
                               RAIL_DEPTH + 0.008, 0.056),
                              (sign * fly_x, STACK_OFFSET_Y, z + 0.012), aluminum,
                              fly_parent, fly_coll, 0.003)
            parts.extend((base_pad, fly_pad))
    return parts


def extruded_polygon_xz(name, points_xz, thickness_y, y, material, parent, coll):
    verts = []
    for yy in (y - thickness_y / 2, y + thickness_y / 2):
        for x, z in points_xz:
            verts.append((x, yy, z))
    n = len(points_xz)
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, n+i, n+j, j))
    mesh = bpy.data.meshes.new(name + '_Mesh')
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    coll.objects.link(obj)
    if material:
        obj.data.materials.append(material)
    if parent:
        parent_keep_world(obj, parent)
    return obj


def boolean_cut(target, cutter):
    bpy.context.view_layer.objects.active = target
    target.select_set(True)
    mod = target.modifiers.new('MAXLOCK opening', 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.solver = 'EXACT'
    mod.object = cutter
    bpy.ops.object.modifier_apply(modifier=mod.name)
    target.select_set(False)
    bpy.data.objects.remove(cutter, do_unlink=True)


def add_maxlock(side, fly_parent, coll, polymer, metal):
    # Traced from the supplied PK1094 photographs: one broad molded body with
    # triangular upper opening, C-shaped rung cradle and separate QuickLatch lever.
    outward = -1 if side == 'L' else 1
    inward = -outward
    rail_center = outward * (FLY_OUTSIDE_WIDTH / 2 - FLY_RAIL_WIDTH / 2)
    # The second fly rung crosses the molded C-channel approximately halfway
    # through the lock body; the lock is not suspended below the rung.
    lock_rung_z = RUNG_END_MARGIN + RUNG_PITCH
    y = STACK_OFFSET_Y - RUNG_DEPTH / 2 - 0.002
    z0 = lock_rung_z - 0.32 * MAXLOCK_LENGTH
    W = MAXLOCK_WIDTH
    L = MAXLOCK_LENGTH
    lock_root = add_empty(f'MAXLOCK_{side}_PIVOT_ROOT',
                          (rail_center, y, lock_rung_z), fly_parent, coll)
    lock_root['mounting_note'] = 'Side-on; fly rung crosses molded opening'

    def p(u, v):
        return (rail_center + inward * u * W, z0 + v * L)

    outer_uv = [
        (0.08, 0.06), (0.00, 0.19), (0.03, 0.34), (0.18, 0.47),
        (0.03, 0.50), (0.01, 0.58), (0.55, 1.00), (0.97, 0.61),
        (0.90, 0.51), (0.72, 0.45), (0.98, 0.38), (0.94, 0.27),
        (0.76, 0.14), (0.55, 0.00), (0.32, 0.02),
    ]
    body = extruded_polygon_xz(f'MAXLOCK_{side}_BODY',
                               [p(u, v) for u, v in outer_uv],
                               0.016, y, polymer, lock_root, coll)

    # Large triangular window in the upper molded frame.
    triangle_uv = [(0.23, 0.58), (0.55, 0.90), (0.83, 0.60)]
    triangle = extruded_polygon_xz(f'MAXLOCK_{side}_TRI_CUT',
                                   [p(u, v) for u, v in triangle_uv],
                                   0.040, y, None, None, coll)
    boolean_cut(body, triangle)

    # Large lower C-shaped clearance around the base rung.
    opening_uv = [(0.23, 0.18), (0.19, 0.33), (0.31, 0.45),
                  (0.58, 0.43), (0.75, 0.33), (0.67, 0.20), (0.45, 0.12)]
    opening = extruded_polygon_xz(f'MAXLOCK_{side}_HOOK_CUT',
                                  [p(u, v) for u, v in opening_uv],
                                  0.040, y, None, None, coll)
    boolean_cut(body, opening)

    # Circular top mounting hole seen in the supplied replacement part.
    hole_x, hole_z = p(0.55, 0.94)
    cutter = add_cylinder(f'MAXLOCK_{side}_TOP_HOLE', 0.011, 0.050,
                          (hole_x, y, hole_z), None,
                          rotation=(math.pi / 2, 0, 0), coll=coll, vertices=20)
    boolean_cut(body, cutter)

    bevel = body.modifiers.new('Molded edges', 'BEVEL')
    bevel.width = 0.0022
    bevel.segments = 2

    # Lower spring-loaded pawl, flat and tapered like the real assembly.
    pawl_uv = [(0.25, 0.31), (0.33, 0.08), (0.17, 0.00), (0.10, 0.27)]
    pawl = extruded_polygon_xz(f'MAXLOCK_{side}_PAWL',
                               [p(u, v) for u, v in pawl_uv],
                               0.010, y - 0.012, polymer, lock_root, coll)
    pawl_bevel = pawl.modifiers.new('Pawl edges', 'BEVEL')
    pawl_bevel.width = 0.0018
    pawl_bevel.segments = 2

    # QuickLatch thumb lever on one side of each mirrored lock.
    latch_uv = [(0.50, 0.55), (0.72, 0.54), (0.77, 0.64),
                (0.63, 0.70), (0.47, 0.64)]
    latch = extruded_polygon_xz(f'MAXLOCK_{side}_QUICKLATCH',
                                [p(u, v) for u, v in latch_uv],
                                0.010, y - 0.013, polymer, lock_root, coll)
    latch_bevel = latch.modifiers.new('Latch edges', 'BEVEL')
    latch_bevel.width = 0.0015
    latch_bevel.segments = 2

    pivot_x, pivot_z = p(0.26, 0.30)
    pivot = add_cylinder(f'MAXLOCK_{side}_PIVOT', 0.009, 0.025,
                         (pivot_x, y - 0.010, pivot_z), metal,
                         rotation=(math.pi / 2, 0, 0), parent=lock_root,
                         coll=coll, vertices=16, bevel=0.001)
    # Rotate the broad molded profile into the side plane. Both mirrored locks
    # face into the gap between base and fly sections.
    lock_root.rotation_euler[2] = -math.pi / 2 if side == 'L' else math.pi / 2
    return lock_root, [body, pawl, latch, pivot]


def extruded_plate_yz(name, points_yz, thickness_x, x, material, parent, coll):
    verts = []
    for xx in (-thickness_x / 2, thickness_x / 2):
        for y, z in points_yz:
            verts.append((x + xx, y, z))
    n = len(points_yz)
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n+j, n+i))
    mesh = bpy.data.meshes.new(name + '_Mesh')
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    coll.objects.link(obj)
    obj.data.materials.append(material)
    parent_keep_world(obj, parent)
    bevel = obj.modifiers.new('Stamped edge', 'BEVEL')
    bevel.width = 0.0015
    bevel.segments = 2
    return obj


def add_shoe(side, base_parent, coll, metal, rubber):
    sign = -1 if side == 'L' else 1
    rail_center = sign * (BASE_OUTSIDE_WIDTH / 2 - BASE_RAIL_WIDTH / 2)
    shoe = add_empty(f'SHOE_{side}_PIVOT', (rail_center, 0.0, 0.082), base_parent, coll)
    shoe['animation_hint'] = 'Rotate local X: tread-down to spike position'

    parts = []
    pad = add_box(f'SHOE_{side}_STEEL_PAD', (SHOE_WIDTH, SHOE_LENGTH, 0.009),
                  (rail_center, -0.012, 0.018), metal, shoe, coll, 0.003)
    parts.append(pad)
    tread = add_box(f'SHOE_{side}_RUBBER_TREAD',
                    (SHOE_WIDTH - 0.005, SHOE_LENGTH - 0.010, 0.012),
                    (rail_center, -0.012, 0.007), rubber, shoe, coll, 0.002)
    parts.append(tread)
    # Parallel stamped triangular side plates with the characteristic long slot.
    plate_shape = [(-SHOE_LENGTH/2, 0.022),
                   (SHOE_LENGTH/2, 0.022),
                   (SHOE_LENGTH*0.24, 0.118),
                   (-SHOE_LENGTH*0.10, 0.118)]
    for j, dx in enumerate((-SHOE_WIDTH/2 + 0.004, SHOE_WIDTH/2 - 0.004)):
        plate = extruded_plate_yz(f'SHOE_{side}_SIDEPLATE_{j+1}', plate_shape,
                                  0.004, rail_center + dx, metal, shoe, coll)
        parts.append(plate)
    bolt = add_cylinder(f'SHOE_{side}_PIVOT_BOLT', 0.006, SHOE_WIDTH + 0.010,
                        (rail_center, 0.0, 0.082), metal,
                        rotation=(0, math.pi/2, 0), parent=shoe, coll=coll,
                        vertices=16, bevel=0.001)
    parts.append(bolt)

    # A few broad tread ribs; enough for a game asset without separate fine teeth.
    for i in range(5):
        yy = -0.012 - SHOE_LENGTH/2 + 0.025 + i * 0.027
        rib = add_box(f'SHOE_{side}_TREAD_RIB_{i+1}',
                      (SHOE_WIDTH - 0.010, 0.006, 0.004),
                      (rail_center, yy, -0.0005), rubber, shoe, coll, 0.001)
        parts.append(rib)
    return shoe, parts


def add_pulley_and_rope(base_parent, fly_parent, root, fly_coll, rope_coll,
                        metal, rope_mat):
    # Pulley fixed to the upper rung of the rear/fly section. Its wheel and both
    # rope strands occupy the protected gap between the two ladder sections.
    pulley_z = RUNG_END_MARGIN + (RUNG_COUNT_SECTION - 1) * RUNG_PITCH
    pulley_x = -0.020
    base_back_y = RAIL_DEPTH / 2
    fly_front_y = STACK_OFFSET_Y - RAIL_DEPTH / 2
    pulley_y = (base_back_y + fly_front_y) / 2
    wheel_z = pulley_z - 0.041
    pulley_root = add_empty('PULLEY_ASSEMBLY',
                            (pulley_x, pulley_y, pulley_z),
                            fly_parent, fly_coll)
    pulley_root['mounting_note'] = 'Clamped to uppermost rear/fly D-rung; faces gap'

    # Black grooved sheave (the "muelle" visible where the rope runs).
    sheave = add_torus('PULLEY_GROOVED_SHEAVE', 0.023, 0.0055,
                       (pulley_x, pulley_y, wheel_z),
                       (math.pi/2, 0, 0), rope_mat, pulley_root, fly_coll)
    disk = add_cylinder('PULLEY_WHEEL_CORE', 0.019, 0.014,
                        (pulley_x, pulley_y, wheel_z), rope_mat,
                        rotation=(math.pi/2, 0, 0), parent=pulley_root,
                        coll=fly_coll, vertices=20, bevel=0.001)
    axle = add_cylinder('PULLEY_AXLE', 0.0048, 0.026,
                        (pulley_x, pulley_y, wheel_z), metal,
                        rotation=(math.pi/2, 0, 0), parent=pulley_root,
                        coll=fly_coll, vertices=16, bevel=0.001)
    bracket = add_box('PULLEY_RUNG_CLAMP', (0.092, RUNG_DEPTH + 0.008, 0.012),
                      (pulley_x, STACK_OFFSET_Y - 0.001,
                       pulley_z + RUNG_HEIGHT/2 + 0.002),
                      metal, pulley_root, fly_coll, 0.003)
    pulley_parts = [sheave, disk, axle, bracket]
    for side, yy in (('FRONT', pulley_y - 0.010),
                     ('BACK', pulley_y + 0.010)):
        plate_pts = [(pulley_x - 0.030, pulley_z + 0.010),
                     (pulley_x + 0.030, pulley_z + 0.010),
                     (pulley_x + 0.029, wheel_z - 0.026),
                     (pulley_x - 0.029, wheel_z - 0.026)]
        plate = extruded_polygon_xz(f'PULLEY_SIDEPLATE_{side}', plate_pts,
                                    0.004, yy, metal, pulley_root, fly_coll)
        window = add_cylinder(f'PULLEY_WINDOW_{side}', 0.017, 0.014,
                              (pulley_x, yy, wheel_z), None,
                              rotation=(math.pi/2, 0, 0), coll=fly_coll,
                              vertices=20)
        boolean_cut(plate, window)
        bevel = plate.modifiers.new('Rounded pulley housing', 'BEVEL')
        bevel.width = 0.003
        bevel.segments = 2
        pulley_parts.append(plate)
    hanger = add_box('PULLEY_RUNG_HANGER', (0.018, 0.018, 0.052),
                     (pulley_x, (pulley_y + fly_front_y) / 2,
                      (pulley_z + wheel_z) / 2 + 0.004),
                     metal, pulley_root, fly_coll, 0.003)
    pulley_parts.append(hanger)

    # Two compact knots wrap the lowest base rung, one for each rope end.
    anchor_z = RUNG_END_MARGIN
    anchor_y = RUNG_DEPTH / 2 + 0.006
    knot_roots = []
    knot_parts = []
    anchor_xs = (-0.065, 0.065)
    rope_end_points = []
    for side, anchor_x in zip(('L', 'R'), anchor_xs):
        knot_root = add_empty(f'ROPE_ANCHOR_KNOT_{side}',
                              (anchor_x, anchor_y, anchor_z),
                              base_parent, rope_coll)
        knot_root['mounting_note'] = 'Knotted around lowest base-section rung'
        knot_roots.append(knot_root)
        for i, dx in enumerate((-0.008, 0.006), 1):
            loop = add_torus(f'ROPE_KNOT_{side}_COIL_{i}', 0.020, 0.0042,
                             (anchor_x + dx, anchor_y, anchor_z),
                             (0, math.pi/2, 0), rope_mat, knot_root, rope_coll,
                             scale=(1.0, 0.90, 0.72))
            knot_parts.append(loop)
        core_pos = (anchor_x, anchor_y + 0.006, anchor_z - 0.020)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.013,
                                             location=core_pos)
        core = bpy.context.object
        core.name = f'ROPE_KNOT_{side}_CORE'
        core.data.materials.append(rope_mat)
        move_to_collection(core, rope_coll)
        parent_keep_world(core, knot_root)
        knot_parts.append(core)
        rope_end_points.append(core_pos)

    # One uninterrupted rope joins both knots and runs centrally through the
    # sheave groove: left knot -> left strand -> pulley -> right strand -> right knot.
    path_y = pulley_y
    rope_radius = 0.030
    rope_points = [
        rope_end_points[0],
        (anchor_xs[0], path_y, anchor_z + 0.030),
        (pulley_x - rope_radius, path_y, wheel_z),
    ]
    for i in range(1, 13):
        a = math.pi - math.pi * i / 12.0
        rope_points.append((pulley_x + rope_radius * math.cos(a), path_y,
                            wheel_z + rope_radius * math.sin(a)))
    rope_points.extend([
        (anchor_xs[1], path_y, anchor_z + 0.030),
        rope_end_points[1],
    ])
    rope_continuous = add_curve_tube('ROPE_CONTINUOUS_PATH', rope_points,
                                     0.0042, rope_mat, root, rope_coll,
                                     resolution=2, smooth=False)

    return (pulley_root, pulley_parts, [rope_continuous],
            knot_roots, knot_parts)


def add_top_strap(root, coll, webbing, metal):
    strap_root = add_empty('REMOVABLE_TOP_STRAP', (0, 0, 0), root, coll)
    z = SECTION_LENGTH - 0.035
    y = STACK_OFFSET_Y - RAIL_DEPTH / 2 - 0.005
    strap = add_box('TOP_STRAP_WEBBING',
                    (FLY_OUTSIDE_WIDTH - 0.020, 0.005, 0.046),
                    (0, y, z), webbing, strap_root, coll, 0.003)
    # End rings and compact mounting tabs touch the fly rails; nothing floats.
    rail_x = FLY_OUTSIDE_WIDTH/2 - FLY_RAIL_WIDTH/2
    for side, sx in (('L', -rail_x), ('R', rail_x)):
        add_box(f'TOP_STRAP_ANCHOR_{side}',
                (FLY_RAIL_WIDTH - 0.010, 0.008, 0.060),
                (sx, y + 0.002, z), metal, strap_root, coll, 0.003)
        ring = add_torus(f'TOP_STRAP_RING_{side}', 0.018, 0.0035,
                         (sx, y, z), (math.pi/2, 0, 0), metal,
                         strap_root, coll, scale=(0.70, 1.0, 1.0))
        inward = 1 if side == 'L' else -1
        hook_pts = [(sx, y - 0.002, z),
                    (sx + inward * 0.020, y - 0.002, z + 0.014),
                    (sx + inward * 0.032, y - 0.002, z)]
        add_curve_tube(f'TOP_STRAP_HOOK_{side}', hook_pts, 0.004,
                       metal, strap_root, coll, resolution=1)
    strap_root['removable_accessory'] = True
    return strap_root


def add_logo(name, text, location, rotation, size, parent, coll, white, black):
    # Black plaque plus raised white lettering; no bitmap dependency in the GLB.
    plaque = add_box(name + '_PLAQUE', (0.026, 0.003, 0.285), location,
                     black, parent, coll, 0.006)
    data = bpy.data.curves.new(name + '_TextCurve', type='FONT')
    data.body = text
    data.align_x = 'CENTER'
    data.align_y = 'CENTER'
    data.size = size
    data.extrude = 0.0008
    data.bevel_depth = 0.0002
    obj = bpy.data.objects.new(name + '_TEXT', data)
    coll.objects.link(obj)
    obj.parent = parent
    obj.location = location
    # Default text axes (X=reading direction, Y=letter height, Z=normal)
    # become global (Z, X, -Y), so the word reads vertically on the rail face.
    basis = Matrix(((0.0, -1.0, 0.0),
                    (0.0, 0.0, -1.0),
                    (1.0, 0.0, 0.0)))
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = basis.to_quaternion()
    obj.scale.y = 0.55
    obj.data.materials.append(white)
    # Place lettering just ahead of the plaque in local normal direction.
    obj.location.y -= 0.003
    return [plaque, obj]


def add_preview_scene(preview_coll, root, gray, dark):
    floor = add_box('PREVIEW_FLOOR', (5.0, 3.0, 0.05), (0, 0.20, -0.08),
                    gray, None, preview_coll, 0.02)
    floor.hide_render = False

    bpy.ops.object.light_add(type='AREA', location=(2.5, -3.8, 5.7))
    key = bpy.context.object
    key.name = 'PREVIEW_KEY'
    key.data.energy = 1200
    key.data.shape = 'RECTANGLE'
    key.data.size = 4.0
    key.data.size_y = 4.0
    key.rotation_euler = (math.radians(24), 0, math.radians(34))
    move_to_collection(key, preview_coll)

    bpy.ops.object.light_add(type='AREA', location=(-2.0, 1.4, 3.2))
    fill = bpy.context.object
    fill.name = 'PREVIEW_FILL'
    fill.data.energy = 800
    fill.data.size = 3.0
    fill.rotation_euler = (math.radians(-30), 0, math.radians(-145))
    move_to_collection(fill, preview_coll)

    bpy.ops.object.camera_add(location=(3.9, -6.2, 3.1))
    cam = bpy.context.object
    cam.name = 'PREVIEW_CAMERA'
    move_to_collection(cam, preview_coll)
    target = Vector((0.0, 0.05, SECTION_LENGTH * 0.50))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 54
    bpy.context.scene.camera = cam
    return [floor, key, fill, cam]


def select_hierarchy(root):
    bpy.ops.object.select_all(action='DESELECT')
    root.select_set(True)
    for child in root.children_recursive:
        child.select_set(True)
    bpy.context.view_layer.objects.active = root


def build():
    clear_scene()
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.length_unit = 'METERS'
    scene.unit_settings.scale_length = 1.0

    asset_coll = collection('FE3228_ASSET')
    base_coll = collection('BASE_SECTION_PARTS', asset_coll)
    fly_coll = collection('FLY_SECTION_PARTS', asset_coll)
    hardware_coll = collection('HARDWARE', asset_coll)
    rope_coll = collection('ROPE', asset_coll)
    accessory_coll = collection('ACCESSORIES', asset_coll)
    preview_coll = collection('PREVIEW_STUDIO')

    orange = make_material('Fiberglass Orange', (0.90, 0.16, 0.025), 0.0, 0.34)
    aluminum = make_material('Extruded Aluminum', (0.68, 0.72, 0.74), 0.72, 0.24)
    galvanized = make_material('Galvanized Steel', (0.48, 0.50, 0.48), 0.78, 0.32)
    polymer = make_material('MAXLOCK Polymer', (0.018, 0.020, 0.022), 0.0, 0.42)
    rubber = make_material('Black Rubber', (0.012, 0.014, 0.016), 0.0, 0.75)
    gray_plastic = make_material('End Cap Gray', (0.32, 0.34, 0.33), 0.0, 0.55)
    rope_mat = make_material('Braided Rope', (0.055, 0.050, 0.046), 0.0, 0.88)
    webbing = make_material('Orange Webbing', (0.78, 0.12, 0.025), 0.0, 0.72)
    white = make_material('Logo White', (0.92, 0.92, 0.90), 0.0, 0.35)
    black = make_material('Logo Black', (0.006, 0.008, 0.010), 0.0, 0.40)
    floor_mat = make_material('Preview Floor', (0.12, 0.13, 0.14), 0.0, 0.72)

    root = add_empty('FE3228_ROOT', (0, 0, 0), None, asset_coll)
    root['manufacturer'] = 'Louisville Ladder'
    root['model'] = 'FE3228'
    root['series'] = 'FE3200'
    root['nominal_size_ft'] = 28.0
    root['section_length_m'] = SECTION_LENGTH
    root['max_extended_length_m'] = MAX_EXTENDED_LENGTH
    root['extension_m'] = 0.0
    root['extension_step_m'] = RUNG_PITCH
    root['load_rating_official_lb'] = 300
    root['rung_protrusion_each_side_m'] = 0.001
    root['rung_reinforcement_plate_count'] = RUNG_COUNT_SECTION * 2 * 2
    root['rope_routing'] = 'Between sections; rear/fly pulley; both ends knotted to lowest base rung'
    root['animation_note'] = 'Animate extension_m or FLY_SECTION local Z. GLB uses node hierarchy.'
    ui = root.id_properties_ui('extension_m')
    ui.update(min=0.0, max=EXTENSION_MAX, soft_min=0.0, soft_max=EXTENSION_MAX,
              step=RUNG_PITCH, precision=3)

    base = add_empty('BASE_SECTION', (0, 0, 0), root, base_coll)
    fly = add_empty('FLY_SECTION', (0, 0, 0), root, fly_coll)
    fly['motion_axis'] = 'local Z'
    fly['min_extension_m'] = 0.0
    fly['max_extension_m'] = EXTENSION_MAX
    fly['lock_increment_m'] = RUNG_PITCH
    driver = fly.driver_add('location', 2).driver
    var = driver.variables.new()
    var.name = 'ext'
    var.type = 'SINGLE_PROP'
    var.targets[0].id = root
    var.targets[0].data_path = '["extension_m"]'
    driver.expression = 'ext'

    add_rail_pair('BASE', BASE_OUTSIDE_WIDTH, BASE_RAIL_WIDTH, 0.0,
                  base, base_coll, orange, gray_plastic, aluminum, aluminum)
    add_rail_pair('FLY', FLY_OUTSIDE_WIDTH, FLY_RAIL_WIDTH, STACK_OFFSET_Y,
                  fly, fly_coll, orange, gray_plastic, aluminum, aluminum)
    add_slide_guides(base, fly, base_coll, fly_coll, galvanized)

    maxlock_l, _ = add_maxlock('L', fly, hardware_coll, polymer, galvanized)
    maxlock_r, _ = add_maxlock('R', fly, hardware_coll, polymer, galvanized)

    shoe_l, _ = add_shoe('L', base, hardware_coll, galvanized, rubber)
    shoe_r, _ = add_shoe('R', base, hardware_coll, galvanized, rubber)
    root['shoe_controls'] = 'Rotate SHOE_L_PIVOT and SHOE_R_PIVOT on local X'

    (pulley_root, pulley_parts, rope_path_parts,
     knot_roots, knot_parts) = add_pulley_and_rope(
        base, fly, root, fly_coll, rope_coll, galvanized, rope_mat)
    strap_root = add_top_strap(fly, accessory_coll, webbing, galvanized)

    # Compact brand plaques. Their meshes remain independent of external textures.
    add_logo('BASE_LOUISVILLE', 'LOUISVILLE',
             (-BASE_OUTSIDE_WIDTH/2 + BASE_RAIL_WIDTH/2,
              -RAIL_DEPTH/2 - 0.003, SECTION_LENGTH*0.62),
             (math.pi/2, 0, math.pi/2), 0.046, base, base_coll, white, black)
    add_logo('FLY_LOUISVILLE', 'LOUISVILLE',
             (FLY_OUTSIDE_WIDTH/2 - FLY_RAIL_WIDTH/2,
              STACK_OFFSET_Y - RAIL_DEPTH/2 - 0.003, SECTION_LENGTH*0.72),
             (math.pi/2, 0, math.pi/2), 0.046, fly, fly_coll, white, black)

    # Convert curves and text to meshes so the GLB is self-contained.
    for obj in list(root.children_recursive):
        if obj.type in {'CURVE', 'FONT'}:
            convert_to_mesh(obj)
    for obj in list(root.children_recursive):
        apply_modifiers(obj)

    # Game optimization: merge only pieces that are rigid relative to one another.
    # Animation-critical assemblies remain separate nodes.
    join_objects([o for o in list(base.children) if o.type == 'MESH'],
                 'BASE_SECTION_MESH')
    join_objects([o for o in list(fly.children)
                  if o.type == 'MESH' and not o.name.startswith('MAXLOCK_')],
                 'FLY_SECTION_MESH')
    join_objects([o for o in list(maxlock_l.children) if o.type == 'MESH'],
                 'MAXLOCK_L_ASSEMBLY')
    join_objects([o for o in list(maxlock_r.children) if o.type == 'MESH'],
                 'MAXLOCK_R_ASSEMBLY')
    join_objects([o for o in list(shoe_l.children) if o.type == 'MESH'],
                 'SHOE_L_MESH')
    join_objects([o for o in list(shoe_r.children) if o.type == 'MESH'],
                 'SHOE_R_MESH')
    join_objects([o for o in list(strap_root.children) if o.type == 'MESH'],
                 'TOP_STRAP_MESH')
    join_objects(rope_path_parts, 'ROPE_PATH_MESH')
    join_objects(knot_parts, 'ROPE_ANCHOR_KNOT_MESH')

    preview_objects = add_preview_scene(preview_coll, root, floor_mat, black)

    # Color management and clean studio render.
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 1100
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = PREVIEW_PATH
    scene.render.film_transparent = False
    scene.world.color = (0.025, 0.028, 0.035)
    scene.view_settings.look = 'AgX - Medium High Contrast'

    # Save the editable Blender assembly first.
    root['extension_m'] = 0.0
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    # GLB export includes only the asset hierarchy, not the preview studio.
    select_hierarchy(root)
    bpy.ops.export_scene.gltf(filepath=GLB_PATH,
                              export_format='GLB',
                              use_selection=True,
                              export_extras=True,
                              export_cameras=False,
                              export_lights=False,
                              export_animations=False,
                              export_apply=False)

    # Render after export; preview objects remain available inside the .blend.
    bpy.ops.render.render(write_still=True)

    # Detail QA render for shoes, pulley, rope and MAXLOCK pieces.
    cam = scene.camera
    full_loc = cam.location.copy()
    full_rot = cam.rotation_euler.copy()
    full_lens = cam.data.lens
    cam.location = (1.20, -2.35, 0.48)
    detail_target = Vector((0.0, 0.015, 0.30))
    cam.rotation_euler = (detail_target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 58
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 900
    scene.render.filepath = DETAIL_PATH
    bpy.ops.render.render(write_still=True)

    # Side QA: MAXLOCK profiles stand on edge and all hardware stays between
    # the independently modeled base and fly sections.
    cam.location = (1.30, 0.045, 0.52)
    side_target = Vector((0.0, 0.045, 0.52))
    cam.rotation_euler = (side_target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 68
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 900
    scene.render.filepath = SIDE_DETAIL_PATH
    bpy.ops.render.render(write_still=True)

    # Upper close-up: pulley clamped to the last rear/fly rung and both rope runs.
    top_z = RUNG_END_MARGIN + (RUNG_COUNT_SECTION - 1) * RUNG_PITCH
    cam.location = (1.05, -2.10, top_z + 0.12)
    top_target = Vector((0.0, 0.0, top_z - 0.02))
    cam.rotation_euler = (top_target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 62
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 900
    scene.render.filepath = TOP_DETAIL_PATH
    bpy.ops.render.render(write_still=True)

    # Brand QA: readable, non-mirrored and oriented from the ladder base upward.
    brand_z = SECTION_LENGTH * 0.62
    cam.location = (0.38, -1.12, brand_z)
    brand_target = Vector((-BASE_OUTSIDE_WIDTH/2 + BASE_RAIL_WIDTH/2,
                           -RAIL_DEPTH/2, brand_z))
    cam.rotation_euler = (brand_target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 72
    scene.render.resolution_x = 900
    scene.render.resolution_y = 1100
    scene.render.filepath = BRAND_DETAIL_PATH
    bpy.ops.render.render(write_still=True)

    cam.location = full_loc
    cam.rotation_euler = full_rot
    cam.data.lens = full_lens
    scene.render.resolution_x = 1100
    scene.render.resolution_y = 1200
    scene.render.filepath = PREVIEW_PATH

    # Re-save with the preview camera/studio included and the asset closed.
    root['extension_m'] = 0.0
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    print('BUILD_OK')
    print('BLEND=' + BLEND_PATH)
    print('GLB=' + GLB_PATH)
    print('PREVIEW=' + PREVIEW_PATH)
    print('DETAIL=' + DETAIL_PATH)
    print('TOP_DETAIL=' + TOP_DETAIL_PATH)
    print('BRAND_DETAIL=' + BRAND_DETAIL_PATH)
    print('SIDE_DETAIL=' + SIDE_DETAIL_PATH)
    print('EXTENSION_MAX_M=' + str(EXTENSION_MAX))


if __name__ == '__main__':
    build()
