# CAD Bridge v0.1.3

Initial publicly planned, developer-validated STEP bridge release for Blender.

## Highlights

- STEP import and closed mesh solid export using Open CASCADE.
- OCP 8 compatibility handling and integrated dependency installer.
- Developer-reported SolidWorks validation: one solid body, zero faulty faces, zero gaps for the STL pipe test.

## Compatibility

Tested with Blender 5.3, Windows, Python 3.13.13 and cadquery-ocp 8.0.1.1.0. See [INSTALLATION.md](INSTALLATION.md).

## Limitations

Open meshes, including FaceBuilder head meshes with open boundaries, are not supported for solid export. Native CAD sketches and feature history are not reconstructed. AC3D cockpit interoperability, dimensional accuracy and Autodesk compatibility remain pending validation.

See [KNOWN_ISSUES.md](KNOWN_ISSUES.md) and [TESTING.md](TESTING.md). Report reproducible problems through GitHub Issues.
