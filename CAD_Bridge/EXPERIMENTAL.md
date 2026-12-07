# CAD Bridge — Experimental Features

**Project:** Blender CAD Bridge  
**Version:** 0.2.0  
**Maintainer:** Corbett Knowles  
**Status:** Experimental Pre-release

## 1. Experimental Integrations

| Integration | Output | Classification |
|---|---|---|
| FreeCAD | FCStd | Experimental |
| BricsCAD | DWG | Experimental |
| Onshape | Cloud CAD document | Experimental |

## 2. Verification Requirements

These integrations shall retain their experimental classification until the following requirements have been satisfied:

- Successful extension registration.
- Successful functional conversion testing.
- Reproducible verification of conversion results.
- Geometry integrity and dimensional accuracy verification.
- Applicable platform compatibility testing.
- Regression testing of existing functionality.
- Security validation.
- Final maintainer approval.

## 3. Automated Testing Limitations

Current GitHub Actions workflows provide source-code validation, Python syntax checking, and security screening.

Successful completion of these workflows does not establish functional correctness of CAD conversions.

Dedicated automated functional and regression testing infrastructure is not currently deployed.

## 4. Production Usage

Experimental integrations are not recommended for production-critical engineering, manufacturing, or design applications until formally verified.

Users should retain original source geometry and independently verify converted documents.

## 5. Community Testing and Contributions

Community participation in experimental feature testing is encouraged.

Test reports should include:

- Operating system.
- Blender version.
- Target CAD application and version.
- Source geometry format.
- Conversion pathway.
- Expected and observed results.
- Reproducible test procedures.

All contributions remain subject to security review and maintainer approval.

## 6. Removal of Experimental Classification

Experimental classification shall only be removed following documented, reproducible verification and successful applicable regression testing.

Successful package compilation, extension registration, or automated workflow completion alone shall not constitute sufficient grounds for removing this classification.

---

Copyright © 2026 Corbett Knowles.
