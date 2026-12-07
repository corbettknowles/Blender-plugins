# CAD Bridge — Technical and Platform Limitations

## 1. Native SolidWorks Export

**Classification:** Platform limitation  
**Affected versions:** 0.2.0  
**Supported platform:** Microsoft Windows x64

Native SolidWorks export relies on the SolidWorks COM API and the `pywin32` Python dependency.

Due to these architectural requirements, native SolidWorks export is not supported on Linux or macOS.

This restriction is inherent to the underlying SolidWorks desktop automation architecture and is not classified as a CAD Bridge software defect.

Independent STEP conversion through Open CASCADE is not inherently subject to this restriction. However, CAD Bridge 0.2.0 is currently packaged for Windows x64 only.
