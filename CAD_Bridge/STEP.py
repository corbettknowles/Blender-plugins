"""Experimental faceted B-rep bridge. OCP is loaded only when needed."""
import bpy
import bmesh
from pathlib import Path
import tempfile
import os

def ocp_static(owner, name, *args):
    """Resolve static methods across OCP binding naming conventions."""
    for candidate in (name + '_s', name):
        method = getattr(owner, candidate, None)
        if callable(method):
            return method(*args)
    raise AttributeError(f'{owner!r} exposes neither {name}_s nor {name}')

def require_ocp():
    import importlib
    import site
    user_site = site.getusersitepackages()
    if user_site and os.path.isdir(user_site):
        site.addsitedir(user_site)
        importlib.invalidate_caches()
    from OCP.STEPControl import STEPControl_Writer, STEPControl_Reader
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace

def install_ocp():
    import sys
    import subprocess
    import importlib
    import site
    exe = sys.executable
    if not os.path.isfile(exe) or not os.path.basename(exe).lower().startswith('python'):
        exe = os.path.join(sys.prefix, 'bin', 'python.exe' if os.name == 'nt' else 'python' + str(sys.version_info.major) + '.' + str(sys.version_info.minor))
    if not os.path.isfile(exe):
        raise RuntimeError('Blender Python executable not found: ' + exe)
    def run(*args):
        result = subprocess.run([exe, *args], capture_output=True, text=True, errors='replace', timeout=1200)
        if result.returncode:
            raise RuntimeError((result.stderr or result.stdout or 'Python command failed')[-2500:])
    try:
        run('-m', 'pip', '--version')
    except RuntimeError:
        run('-m', 'ensurepip', '--upgrade', '--user')
    run('-m', 'pip', 'install', '--user', '--only-binary=:all:', 'cadquery-ocp')
    site.addsitedir(site.getusersitepackages())
    importlib.invalidate_caches()
    require_ocp()

def mesh_solid(obj, depsgraph, scale, tolerance):
    from OCP.gp import gp_Pnt
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace, BRepBuilderAPI_Sewing, BRepBuilderAPI_MakeSolid
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepLib import BRepLib
    from OCP.TopAbs import TopAbs_SHELL
    from OCP.TopoDS import TopoDS
    from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.transform(bm, matrix=evaluated.matrix_world, verts=list(bm.verts))
        if not bm.faces or any(not e.is_manifold for e in bm.edges) or any(not v.is_manifold for v in bm.verts):
            raise ValueError(f'{obj.name}: mesh must be closed and manifold')
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        sewing = BRepBuilderAPI_Sewing(tolerance)
        for face in bm.faces:
            polygon = BRepBuilderAPI_MakePolygon()
            for v in face.verts:
                polygon.Add(gp_Pnt(*(float(c)*scale for c in v.co)))
            polygon.Close()
            if not polygon.IsDone(): raise ValueError(f'{obj.name}: invalid polygon')
            builder = BRepBuilderAPI_MakeFace(polygon.Wire())
            if not builder.IsDone(): raise ValueError(f'{obj.name}: invalid face')
            sewing.Add(builder.Face())
        sewing.Perform()
        shell = sewing.SewedShape()
        if shell.IsNull() or shell.ShapeType() != TopAbs_SHELL or sewing.NbFreeEdges() or sewing.NbMultipleEdges():
            raise ValueError(f'{obj.name}: expected one closed shell; separate disconnected components first')
        solid = BRepBuilderAPI_MakeSolid(ocp_static(TopoDS, 'Shell', shell)).Solid()
        if not ocp_static(BRepLib, 'OrientClosedSolid', solid) or not BRepCheck_Analyzer(solid).IsValid():
            raise ValueError(f'{obj.name}: invalid CAD solid')
        unify = ShapeUpgrade_UnifySameDomain(solid, True, True, False)
        unify.Build()
        result = unify.Shape()
        from OCP.TopAbs import TopAbs_SOLID
        if result.ShapeType() == TopAbs_SOLID and BRepCheck_Analyzer(result).IsValid(): return result
        return solid
    finally:
        bm.free(); evaluated.to_mesh_clear()

def mesh_surface(obj, depsgraph, scale, tolerance):
    """Open or multi-shell mesh -> sewn faceted surface (no solid). CAD imports it as surface bodies."""
    from OCP.gp import gp_Pnt
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace, BRepBuilderAPI_Sewing
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.transform(bm, matrix=evaluated.matrix_world, verts=list(bm.verts))
        if not bm.faces: raise ValueError(f'{obj.name}: mesh has no faces')
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        sewing = BRepBuilderAPI_Sewing(tolerance)
        added = 0
        for face in bm.faces:
            polygon = BRepBuilderAPI_MakePolygon()
            for v in face.verts:
                polygon.Add(gp_Pnt(*(float(c)*scale for c in v.co)))
            polygon.Close()
            if not polygon.IsDone(): continue
            builder = BRepBuilderAPI_MakeFace(polygon.Wire())
            if builder.IsDone():
                sewing.Add(builder.Face()); added += 1
        if not added: raise ValueError(f'{obj.name}: no valid faces')
        sewing.Perform()
        shape = sewing.SewedShape()
        if shape.IsNull(): raise ValueError(f'{obj.name}: sewing produced no shape')
        return shape
    finally:
        bm.free(); evaluated.to_mesh_clear()

def export_step(context, filepath, scale, tolerance, selected_only, open_mode='ERROR'):
    """open_mode: ERROR aborts on the first mesh that is not a closed single-shell solid;
    SKIP exports only the solids and lists the rest in stats['skipped'];
    SURFACE also exports those meshes as sewn surface bodies."""
    require_ocp()
    from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.Interface import Interface_Static
    objects = [o for o in (context.selected_objects if selected_only else context.scene.objects) if o.type == 'MESH']
    if not objects: raise ValueError('No mesh objects to export')
    writer = STEPControl_Writer()
    ocp_static(Interface_Static, 'SetCVal', 'write.step.unit', 'MM')
    depsgraph = context.evaluated_depsgraph_get()
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_FACE
    stats = {'solids': 0, 'surfaces': 0, 'faces': 0, 'skipped': []}
    for obj in objects:
        kind = 'solids'
        try:
            solid = mesh_solid(obj, depsgraph, scale, tolerance)
        except ValueError:
            if open_mode == 'ERROR': raise
            solid = None
            if open_mode == 'SURFACE':
                try: solid = mesh_surface(obj, depsgraph, scale, tolerance); kind = 'surfaces'
                except ValueError: solid = None
            if solid is None:
                stats['skipped'].append(obj.name); continue
        explorer = TopExp_Explorer(solid, TopAbs_FACE)
        while explorer.More():
            stats['faces'] += 1; explorer.Next()
        stats[kind] += 1
        if writer.Transfer(solid, STEPControl_AsIs) != IFSelect_RetDone: raise RuntimeError(f'STEP transfer failed: {obj.name}')
    if not (stats['solids'] or stats['surfaces']):
        raise ValueError(f"Nothing exportable: {len(stats['skipped'])} meshes skipped (not closed single-shell solids). Try 'Export as surfaces'.")
    dest = Path(filepath)
    fd, temp = tempfile.mkstemp(suffix='.step', dir=dest.parent); os.close(fd)
    try:
        if writer.Write(temp) != IFSelect_RetDone: raise RuntimeError('STEP write failed')
        os.replace(temp, dest)
    finally:
        if os.path.exists(temp): os.unlink(temp)
    return stats

# Faceted solids (every mesh triangle is a B-rep face unless coplanar neighbours merge) get slow in CAD above this.
FACE_WARN = 2000

def import_step(context, filepath, scale, deflection):
    require_ocp()
    from OCP.STEPControl import STEPControl_Reader
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.Interface import Interface_Static
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRep import BRep_Tool
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopoDS import TopoDS
    from OCP.TopLoc import TopLoc_Location
    reader = STEPControl_Reader()
    ocp_static(Interface_Static, 'SetCVal', 'xstep.cascade.unit', 'MM')
    if reader.ReadFile(str(filepath)) != IFSelect_RetDone or not reader.TransferRoots(): raise RuntimeError('Cannot read STEP geometry')
    shape = reader.OneShape()
    BRepMesh_IncrementalMesh(shape, deflection, False, 0.3, True)
    verts, faces = [], []
    explorer = TopExp_Explorer(shape, TopAbs_FACE)
    while explorer.More():
        face = ocp_static(TopoDS, 'Face', explorer.Current()); loc = TopLoc_Location()
        tri = ocp_static(BRep_Tool, 'Triangulation', face, loc)
        if tri is None or not tri.NbTriangles(): raise RuntimeError('CAD face could not be tessellated')
        offset = len(verts)
        for i in range(1, tri.NbNodes()+1):
            p = tri.Node(i).Transformed(loc.Transformation()); verts.append((p.X()/scale,p.Y()/scale,p.Z()/scale))
        for i in range(1, tri.NbTriangles()+1):
            a,b,c = tri.Triangle(i).Get()
            if face.Orientation() == TopAbs_REVERSED: b,c = c,b
            faces.append(tuple(offset+j-1 for j in (a,b,c)))
        explorer.Next()
    if not faces: raise ValueError('No tessellated faces found')
    mesh = bpy.data.meshes.new(Path(filepath).stem)
    mesh.from_pydata(verts, [], faces)
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh); bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.000001/scale); bm.to_mesh(mesh)
    finally: bm.free()
    mesh.update()
    obj = bpy.data.objects.new(mesh.name, mesh); context.collection.objects.link(obj)
    obj['cad_bridge_source'] = str(filepath)
    obj['cad_bridge_mm_per_unit'] = scale
    return obj
