# Testing and validation

## Reported baseline

Environment: Windows, Blender 5.3, Python 3.13.13, cadquery-ocp 8.0.1.1.0, SolidWorks (version not recorded). Results below are developer-reported runtime observations, not automated CI results.

| Test | Status |
| --- | --- |
| OCP installation and import | Passed |
| AC3D import in Blender 5.3 | Passed |
| STL pipe to STEP | Passed |
| STEP reimport into Blender | Passed |
| SolidWorks import of pipe | Passed: one solid body, zero faulty faces, zero gaps |
| AC3D cockpit to STEP | Inconclusive: cube appeared instead of intended cockpit |
| FaceBuilder open head mesh | Rejected as expected by current solid-only implementation |
| Dimensional accuracy | Pending |
| Autodesk Inventor / Fusion | Pending |
| Independent academic evaluation | Pending |

## Reproduce the pipe test

1. Start a clean Blender scene and delete the default cube.
2. Import the original `CAD_Bridge_Test_Pipe.stl` and select the pipe in Object Mode.
3. Choose File > Export > STEP CAD Solid (.step).
4. Keep Selected objects only enabled. Set millimeters per Blender unit to 1 if the imported mesh coordinates represent millimeters; otherwise adjust to the actual import scale.
5. Open the STEP in SolidWorks. Run Import Diagnostics if it is not offered automatically. Record faulty faces, gaps, repairs and solid body count.
6. Measure outside diameter, inside diameter, length and volume. Nominal source dimensions: 40 mm OD, 30 mm ID, 50 mm length, 5 mm wall. Faceting can cause small differences from ideal cylindrical geometry. Record actual measurements rather than assuming exact agreement.

## Reproduce AC3D interoperability

Install both add-ons. In a clean scene, import the original cockpit `.ac` file, verify the intended mesh objects are present and selected, and export to STEP. Each exported mesh object must form one closed manifold shell. Open the result in SolidWorks and compare geometry, body count, dimensions and diagnostics against the source. A valid cube alone does not establish cockpit conversion success.

## Additional tests

- Repeat the pipe test in Autodesk Inventor or Fusion and record application version.
- Test multiple selected closed objects and all-scene export separately.
- Test open meshes, disconnected shells and missing dependencies; record clear rejection or failure messages.
- Reimport STEP in Blender and compare scale and geometry.

## Result record

Record date, add-on version, Blender/Python/OCP versions, OS, CAD application/version, source file, selected objects, scale, tolerance, body count, faulty faces, gaps, repairs, dimensions, volume, result and screenshots. Share test assets only with redistribution permission.
