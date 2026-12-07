# Security Policy

## Third-Party Authentication and Credential Management

All plug-ins maintained within this repository must adhere to the following mandatory security requirements when integrating third-party software, cloud services, or external APIs.

### 1. Authentication

- Browser-based registration, login, and API credential management links must use Blender's native `bpy.ops.wm.url_open` operator.
- Authentication links must be located within the add-on preferences interface, independently of geometry import and export operators.
- Authentication and credential handling must remain separate from geometry processing and file serialization.

### 2. Credential Storage

The following information must never be hardcoded or embedded within repository source code:

- API access keys and secret keys.
- Usernames and passwords used as authentication credentials.
- OAuth access and refresh tokens.
- Authentication certificates and private keys.
- Session cookies and other sensitive authentication information.

Credentials must be obtained at runtime through operating system environment variables or an approved secure credential-management mechanism.

### 3. Blender Data Serialization

Authentication credentials must never be stored in:

- `.blend` project files or backup files.
- Blender RNA properties.
- Scene or object custom properties.
- Persistent operator properties.
- Add-on preference storage.
- Exported CAD or geometry files.
- Diagnostic logs or console output.

Masking a credential in the user interface does not constitute secure credential storage.

### 4. Third-Party Communication

All authenticated external communications must use secure, encrypted connections. Cloud uploads must require explicit user authorization.

### 5. Automated Security Scanning and Enforcement

The Gitleaks workflows maintained within this repository shall be specifically configured and continuously refined to detect credential exposure and other applicable security deficiencies associated with third-party software integration.

Security scanning shall include, where technically supported:

- Hardcoded API access keys and secret keys.
- Embedded authentication credentials.
- OAuth access and refresh tokens.
- Private cryptographic keys.
- Authentication headers and session credentials.
- Credentials accidentally committed to configuration files, documentation, test files, or packaged plug-in source code.
- Previously committed credentials contained within Git repository history.
- Third-party service-specific credential patterns.

Custom Gitleaks detection rules shall be maintained where necessary to address authentication mechanisms and credential formats specific to the third-party software supported by this repository.

Additional static analysis and regression testing shall supplement Gitleaks to identify architectural security deficiencies, including:

- Authentication credentials exposed through Blender operator properties.
- Improper credential persistence or serialization.
- Unauthorized cloud data transfers.
- Sensitive information exposed through diagnostic logging.
- Improper separation between authentication and geometry processing.

Security workflows must redact detected credentials from diagnostic output wherever supported.

Failed mandatory security checks shall prevent pull request approval and merging until the identified deficiencies have been corrected and verified.

Contributors shall not disable, bypass, weaken, or modify security detection rules for the purpose of circumventing repository security requirements.

Any modification to security workflows, detection rules, exclusions, or allowlists requires explicit maintainer approval.

### 6. Contributor Compliance

These requirements apply to all existing and future plug-ins, third-party integrations, pull requests, and experimental implementations within this repository.

Any contribution violating these requirements will be rejected until the security deficiencies have been corrected and verified.

No exceptions may be introduced without explicit maintainer approval and documented security review.

### 7. Credential Exposure and Incident Response

Any confirmed exposure of authentication credentials must be treated as a security incident.

Exposed credentials must be revoked or rotated immediately. Removing credentials from the current source code alone does not constitute adequate remediation.

Affected repository history, release packages, workflow logs, and distributed artifacts must be evaluated for additional exposure.

Security vulnerabilities involving sensitive information must be reported privately to the repository maintainer rather than disclosed through public GitHub issues.

### 8. Policy Enforcement

Security, credential confidentiality, and user data protection shall take precedence over feature additions, development convenience, and release schedules.

All mandatory security checks must be successfully completed before a contribution is approved for inclusion in this repository.
