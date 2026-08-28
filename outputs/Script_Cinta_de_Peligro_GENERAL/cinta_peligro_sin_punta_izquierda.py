# -*- coding: utf-8 -*-
import bpy
import bmesh
import math
import os
from mathutils import Vector

COLLECTION_NAME = "EPP_CINTA_PELIGRO_AMARILLA"

TAPE_WIDTH = 0.15
SEGMENT_LENGTH = 0.80
TEXT_STRING = "PELIGRO"

COLOR_TAPE_YELLOW = (1.0, 0.8, 0.0, 1.0)
COLOR_TEXT_BLACK = (0.01, 0.01, 0.01, 1.0)
COLOR_CARDBOARD = (0.45, 0.35, 0.25, 1.0)


def clear_scene():
    if bpy.context.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for curve in list(bpy.data.curves):
        bpy.data.curves.remove(curve)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)


def get_collection(name):
    col = bpy.data.collections.get(name)
    if not col:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def get_safe_bsdf(mat):
    nodes = mat.node_tree.nodes
    bsdf = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not bsdf:
        nodes.clear()
        bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
        out = nodes.new(type='ShaderNodeOutputMaterial')
        mat.node_tree.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return bsdf


def create_materials():
    mats = {}

    mat_yellow = bpy.data.materials.new("MAT_Cinta_Amarilla")
    mat_yellow.use_nodes = True
    bsdf = get_safe_bsdf(mat_yellow)
    if 'Base Color' in bsdf.inputs:
        bsdf.inputs['Base Color'].default_value = COLOR_TAPE_YELLOW
    if 'Roughness' in bsdf.inputs:
        bsdf.inputs['Roughness'].default_value = 0.25
    mats['yellow'] = mat_yellow

    mat_black = bpy.data.materials.new("MAT_Texto_Negro")
    mat_black.use_nodes = True
    bsdf_y = get_safe_bsdf(mat_black)
    if 'Base Color' in bsdf_y.inputs:
        bsdf_y.inputs['Base Color'].default_value = COLOR_TEXT_BLACK
    if 'Roughness' in bsdf_y.inputs:
        bsdf_y.inputs['Roughness'].default_value = 0.5
    mats['black'] = mat_black

    mat_cardboard = bpy.data.materials.new("MAT_Carton_Tubo")
    mat_cardboard.use_nodes = True
    bsdf_c = get_safe_bsdf(mat_cardboard)
    if 'Base Color' in bsdf_c.inputs:
        bsdf_c.inputs['Base Color'].default_value = COLOR_CARDBOARD
    if 'Roughness' in bsdf_c.inputs:
        bsdf_c.inputs['Roughness'].default_value = 0.9
    mats['cardboard'] = mat_cardboard

    return mats


def create_tape_segment(mats, col):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 0, 0))
    plane = bpy.context.active_object
    plane.name = "Segmento_Base"
    plane.scale = (SEGMENT_LENGTH, TAPE_WIDTH, 1.0)
    bpy.ops.object.transform_apply(scale=True)

    plane.rotation_euler = (math.radians(90), 0, 0)
    bpy.ops.object.transform_apply(rotation=True)

    # La geometria del segmento empieza en X=0. Antes estaba centrada y
    # sobresalia medio segmento por el extremo izquierdo del rollo.
    for vertex in plane.data.vertices:
        vertex.co.x += SEGMENT_LENGTH * 0.5

    bpy.ops.object.mode_set(mode='EDIT')
    bm = bmesh.from_edit_mesh(plane.data)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=100, use_grid_fill=True)
    bmesh.update_edit_mesh(plane.data)
    bpy.ops.object.mode_set(mode='OBJECT')

    plane.data.materials.append(mats['yellow'])

    # El texto se desplaza con el segmento; no se altera su tamano ni estilo.
    bpy.ops.object.text_add(
        location=(SEGMENT_LENGTH * 0.5, -0.0005, 0),
        rotation=(math.radians(90), 0, 0),
    )
    txt = bpy.context.active_object
    txt.data.body = TEXT_STRING
    txt.data.align_x = 'CENTER'
    txt.data.align_y = 'CENTER'
    txt.data.size = 0.115
    txt.data.space_character = 1.05
    txt.data.extrude = 0.0001
    txt.data.bevel_depth = 0.0025
    txt.data.resolution_u = 4

    bpy.ops.object.convert(target='MESH')
    txt.data.materials.append(mats['black'])

    bpy.ops.object.select_all(action='DESELECT')
    txt.select_set(True)
    plane.select_set(True)
    bpy.context.view_layer.objects.active = plane
    bpy.ops.object.join()

    plane.name = "Cinta_Segmento_Unido"
    col.objects.link(plane)
    bpy.context.scene.collection.objects.unlink(plane)

    return plane


def build_spiral_roll(plane, mats, col):
    r_inner = 0.05
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=64,
        radius=r_inner,
        depth=TAPE_WIDTH + 0.002,
        location=(0, 0, 0),
    )
    core = bpy.context.active_object
    core.name = "Tubo_Carton"
    core.data.materials.append(mats['cardboard'])
    col.objects.link(core)
    bpy.context.scene.collection.objects.unlink(core)

    curve_data = bpy.data.curves.new('Cinta_Espiral', type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.resolution_u = 32
    spline = curve_data.splines.new('BEZIER')

    turns = 24
    pts_per_turn = 72
    r_start_tape = r_inner + 0.001
    r_outer = 0.14
    total_spiral_pts = turns * pts_per_turn
    points = []

    for i in range(total_spiral_pts):
        t = i / (total_spiral_pts - 1)
        r = r_start_tape + (r_outer - r_start_tape) * t
        theta = i * (2 * math.pi / pts_per_turn)
        x = r * math.cos(theta)
        y = r * math.sin(theta)
        points.append(Vector((x, y, 0)))

    last_theta = (total_spiral_pts - 1) * (2 * math.pi / pts_per_turn)
    tangent_x = -math.sin(last_theta)
    tangent_y = math.cos(last_theta)

    tail_length = 2.5
    p_end = points[-1] + Vector((tangent_x, tangent_y, 0)) * tail_length
    points.append(points[-1] + Vector((tangent_x * 0.5, tangent_y * 0.5, 0)))
    p_end.z -= 0.15
    points.append(p_end)

    spline.bezier_points.add(len(points) - 1)
    for i, pt in enumerate(points):
        bp = spline.bezier_points[i]
        bp.co = pt
        bp.handle_left_type = 'AUTO'
        bp.handle_right_type = 'AUTO'

    curve_obj = bpy.data.objects.new("Ruta_Rollo", curve_data)
    col.objects.link(curve_obj)

    mod_array = plane.modifiers.new("Repetir_Rollo", 'ARRAY')
    mod_array.fit_type = 'FIT_CURVE'
    mod_array.curve = curve_obj
    mod_array.use_relative_offset = False
    mod_array.use_constant_offset = True
    mod_array.constant_offset_displace = (SEGMENT_LENGTH, 0, 0)
    mod_array.use_merge_vertices = True
    mod_array.merge_threshold = 0.001

    mod_curve = plane.modifiers.new("Enrollar", 'CURVE')
    mod_curve.object = curve_obj

    mod_sol = plane.modifiers.new("Grosor", 'SOLIDIFY')
    mod_sol.thickness = 0.0003

    return core, curve_obj


def setup_environment(col):
    bpy.ops.object.light_add(type='AREA', location=(0.6, -0.6, 1.0))
    light = bpy.context.active_object
    light.data.energy = 300
    light.data.size = 1.0
    light.rotation_euler = (math.radians(45), 0, math.radians(45))
    col.objects.link(light)
    bpy.context.scene.collection.objects.unlink(light)

    bpy.ops.object.camera_add(
        location=(0, -0.5, 0.4),
        rotation=(math.radians(55), 0, 0),
    )
    cam = bpy.context.active_object
    bpy.context.scene.camera = cam
    col.objects.link(cam)
    bpy.context.scene.collection.objects.unlink(cam)

    try:
        for area in bpy.context.screen.areas:
            if area.type == 'VIEW_3D':
                for space in area.spaces:
                    if space.type == 'VIEW_3D':
                        space.shading.type = 'MATERIAL'
    except Exception:
        pass


def main():
    clear_scene()
    col = get_collection(COLLECTION_NAME)

    mats = create_materials()
    tape_segment = create_tape_segment(mats, col)
    build_spiral_roll(tape_segment, mats, col)

    setup_environment(col)

    output_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "Cinta_peligro_SIN_PUNTA_IZQUIERDA.blend",
    )
    bpy.ops.wm.save_as_mainfile(filepath=output_path)
    print("Cinta corregida: eliminada solamente la punta corta izquierda.")


if __name__ == "__main__":
    main()
