# Known issues and limitations

## CAD Bridge v0.1.3

| Issue | Status | Workaround |
| --- | --- | --- |
| Open or non-manifold meshes | Unsupported for solid export | Use a closed, manifold mesh; preserve the original. |
| FaceBuilder head meshes with open boundaries | Unsupported for solid export | Await surface export support or repair a duplicate mesh where appropriate. |
| Disconnected shells within one object | Unsupported by current solid construction | Separate connected components into individual closed mesh objects. |
| Wrong object exported | Selection-related failure possible | Verify selected objects and remove unrelated default geometry. |
| Integrated dependency installation blocks UI | Known limitation | Use the manual PowerShell installation in README.md. |
| AC3D cockpit conversion | Pending validation | Reproduce using the original AC3D file in a clean scene. |

## Geometry limitations

The exporter triangulates evaluated mesh geometry, sews planar faces into a closed shell, constructs a solid and attempts to merge compatible coplanar faces. It does not reconstruct analytical curved surfaces, native sketches, constraints or feature history. Nested cavities and complex assemblies are not validated. STEP import tessellates CAD faces into a combined Blender mesh; assembly hierarchy and metadata are not guaranteed to survive.

FaceBuilder compatibility depends on topology, not the `.blend` container. Future releases aim to support open meshes as CAD surface bodies without automatically closing intentional openings.

## Compatibility

Windows, Blender 5.3 and cadquery-ocp 8.0.1.1.0 are the reported tested environment. The current archive declares Blender 5.0.0 in `bl_info`; this is not evidence of testing on 5.0. Earlier versions, Linux, macOS and Autodesk applications remain unverified. The AC3D add-on retains its existing compatibility declaration.

## Scale and tolerances

The default conversion factor is 1000 mm per Blender unit. Check source units before export. Sewing tolerance defaults to 0.0001 mm; changing it can affect topology. Dimensional accuracy has not yet been formally validated.

See [TESTING.md](TESTING.md) for validation procedures and [CONTRIBUTING.md](CONTRIBUTING.md) for reporting issues.
