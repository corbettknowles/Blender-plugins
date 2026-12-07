"""Native part export through a locally installed SolidWorks COM server."""
import sys
from pathlib import Path
import tempfile
import os


def save_part(step_path, destination):
    if sys.platform != 'win32':
        raise RuntimeError('Native SLDPRT export requires Windows and SolidWorks')
    try:
        import pythoncom
        from win32com.client import dynamic, VARIANT
    except ImportError as exc:
        raise RuntimeError('Install pywin32 into Blender Python before exporting') from exc
    source = Path(step_path).resolve(strict=True)
    target = Path(destination).resolve()
    if target.suffix.lower() != '.sldprt':
        raise ValueError('Destination must end in .sldprt')
    if target.exists():
        raise FileExistsError('Choose a new part filename; existing parts are not overwritten')
    pythoncom.CoInitialize()
    app = doc = None
    try:
        app = dynamic.Dispatch('SldWorks.Application')
        app.Visible = True
        errors = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
        warnings = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
        data = app.GetImportFileData(str(source))
        doc = app.LoadFile4(str(source), '', data, errors)
        if doc is None or errors.value:
            raise RuntimeError(f'SolidWorks STEP import failed: {errors.value}')
        # swSolidBody = 0; do not silently save a surface-only part.
        bodies = doc.GetBodies2(0, False)
        if not bodies:
            raise RuntimeError('Imported document contains no solid bodies')
        errors.value = 0
        # swSaveAsCurrentVersion = 0, swSaveAsOptions_Silent = 1.
        # ExportData must be a null IDispatch, not Python None, under late-bound COM.
        no_export_data = VARIANT(pythoncom.VT_DISPATCH, None)
        ok = doc.Extension.SaveAs(str(target), 0, 1, no_export_data, errors, warnings)
        if not ok or errors.value or not target.is_file() or not target.stat().st_size:
            raise RuntimeError(f'SolidWorks save failed: errors={errors.value}, warnings={warnings.value}')
        return {'solid_bodies': len(bodies), 'warnings': warnings.value}
    finally:
        # Leave SolidWorks and imported document open for inspection.
        doc = app = None
        pythoncom.CoUninitialize()


def write_obj(context, path, scale, selected_only):
    """Write the scene as OBJ with Blender's own exporter: modifiers applied, coordinates unchanged (Z up, Y forward)."""
    import bpy
    bpy.ops.wm.obj_export(filepath=str(path), export_selected_objects=selected_only, apply_modifiers=True,
                          global_scale=scale, forward_axis='Y', up_axis='Z',
                          export_materials=False, export_uv=False, export_normals=False)
    path = Path(path)
    has_vertices = False
    if path.is_file():
        with open(path, 'rb') as f:
            has_vertices = any(line.startswith(b'v ') for line in f)
    if not has_vertices:
        raise ValueError('Nothing to export: no mesh objects found' + (' (is anything selected?)' if selected_only else ''))


def save_part_from_mesh(mesh_path, destination):
    """Open an OBJ/STL in SolidWorks through its API and save it as a native part.
    No geometry conversion happens here: SolidWorks imports the mesh itself, using the mesh-import setting
    already chosen in Tools > Options > System Options > Import (graphics / surface / solid body), so open
    meshes are fine."""
    if sys.platform != 'win32':
        raise RuntimeError('Native SLDPRT export requires Windows and SolidWorks')
    try:
        import pythoncom
        from win32com.client import dynamic, VARIANT
    except ImportError as exc:
        raise RuntimeError('Install pywin32 into Blender Python before exporting') from exc
    source = Path(mesh_path).resolve(strict=True)
    target = Path(destination).resolve()
    if target.suffix.lower() != '.sldprt':
        raise ValueError('Destination must end in .sldprt')
    if target.exists():
        raise FileExistsError('Choose a new part filename; existing parts are not overwritten')
    pythoncom.CoInitialize()
    app = doc = None
    try:
        app = dynamic.Dispatch('SldWorks.Application')
        app.Visible = True
        errors = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
        warnings = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
        no_data = VARIANT(pythoncom.VT_DISPATCH, None)
        doc = app.LoadFile4(str(source), '', no_data, errors)
        if doc is None or errors.value:
            raise RuntimeError(f'SolidWorks mesh import failed: errors={errors.value}. If a mesh import dialog is waiting in SolidWorks, '
                               'close it, or turn off the import dialog in Tools > Options > System Options > Import.')
        errors.value = 0
        no_export_data = VARIANT(pythoncom.VT_DISPATCH, None)
        ok = doc.Extension.SaveAs(str(target), 0, 1, no_export_data, errors, warnings)
        if not ok or errors.value or not target.is_file() or not target.stat().st_size:
            raise RuntimeError(f'SolidWorks save failed: errors={errors.value}, warnings={warnings.value}')
        result = {'route': 'MESH', 'warnings': warnings.value, 'solid_bodies': None, 'surface_bodies': None}
        try:  # best effort: graphics bodies are not listed by GetBodies2
            result['solid_bodies'] = len(doc.GetBodies2(0, False) or ())
            result['surface_bodies'] = len(doc.GetBodies2(1, False) or ())
        except Exception:
            pass
        return result
    finally:
        # Leave SolidWorks and the imported document open for inspection.
        doc = app = None
        pythoncom.CoUninitialize()


def export_part(context, destination, scale, tolerance, selected_only=True, open_mode='SKIP', route='MESH'):
    from . import STEP
    target = Path(destination).resolve()
    if sys.platform != 'win32':
        raise RuntimeError('Native SLDPRT export requires Windows')
    if target.exists():
        raise FileExistsError('Choose a new part filename')
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='cad_bridge_') as folder:
        if route == 'MESH':
            source = Path(folder) / 'geometry.obj'
            write_obj(context, source, scale, selected_only)
            return save_part_from_mesh(source, target)
        source = Path(folder) / 'geometry.step'
        stats = STEP.export_step(context, str(source), scale, tolerance, selected_only, open_mode)
        result = save_part(source, target)
        result['faces'] = stats['faces']
        result['skipped'] = len(stats['skipped'])
        return result
