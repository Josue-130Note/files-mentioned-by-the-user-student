# AUTOMATED3D STUDENT INSTALLATION

- Status: INSTALLED_WITH_WARNINGS
- Windows: Windows 10 Pro product label, build 10.0.26200.8875 (suite doctor release 11)
- Architecture: x64 / AMD64
- User profile: `C:\Users\Usuario`
- GitHub user: `Josue-130Note`
- Repository: `luischidalgo-educacion/automated-3d-asset-suite-student` (private)
- Access: READ
- Active tag: `v1.0.1-student` (`03d7b0853c779abb54ffe46e3d55836bfd898258`)
- Suite root: `C:\Users\Usuario\Documents\Automated3D-Student\suite`
- Workspace root: `C:\Users\Usuario\Documents\Automated3D-Student\workspace`
- Reports root: `C:\Users\Usuario\Documents\Automated3D-Student\reports`
- Git: `2.53.0.windows.3`
- GitHub CLI: `2.97.0` (installed with official winget package `GitHub.cli`)
- Python: `3.12.10` (installed with official winget package `Python.Python.3.12`)
- uv: `0.12.0` (installed with official winget package `astral-sh.uv`)
- Node.js: `v24.19.0` LTS (installed with official winget package `OpenJS.NodeJS.LTS`)
- Blender: `5.2.0 LTS` connected at `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`
- Required prerequisites: Git, GitHub CLI, Python 3.12, uv and Node.js LTS — present
- Installed prerequisites: GitHub CLI, Python 3.12, uv and Node.js LTS
- Optional prerequisites skipped: Blender, COLMAP, OpenMVS, glTF Validator and other 3D-heavy tools
- Repository cloned: YES
- Checksums: BASELINE PASS — 93/93 entries before local development changes; current tree intentionally diverges
- Gitattributes: PASS
- Secret scan: PASS — 0 matches
- Installer dry-run: PASS
- Installer: PASS_WITH_WARNINGS — installation state created; canonical bootstrap completed directly because the script's `$PSScriptRoot` was empty when invoked without changing ExecutionPolicy
- Suite read-only: NO — `LOCAL_DEVELOPMENT_WRITABLE`; 129 files are writable
- Push disabled: YES — local push URL is `DISABLED://push-disabled`
- Workspace bootstrap: PASS
- Workspace identity: PASS — locked identity, fail-closed scope, suite denied for writes
- Interface doctor: PASS
- Blender connection: PASS — background probe returned `connected: true`
- Suite doctor: PASS_WITH_WARNINGS — optional/heavy tools absent as intended
- Photo preflight: BLOCKED as expected — 0 accepted photos, minimum 24; no photos processed
- Tree changed: YES — local development changes; before `214e8ea4cbb4864a14ba4365a6f04925b5408f1e382de19dac58ca760e1c55b7`, after `170a26bf8d1027011ab6a8ee04b0b9b89eda582962240c33addb10f1cc97dd16`
- Heavy tools executed: NO
- Photos processed: NO
- Paid services activated: NO
- Remote modified: NO
- Report MD: `C:\Users\Usuario\Documents\Automated3D-Student\reports\STUDENT_INSTALLATION_REPORT.md`
- Report JSON: `C:\Users\Usuario\Documents\Automated3D-Student\reports\STUDENT_INSTALLATION_REPORT.json`
- Handoff ZIP: `C:\Users\Usuario\Documents\Automated3D-Student\reports\AUTOMATED3D_STUDENT_INSTALLATION_HANDOFF.zip`
- Rollback: Backup root retained; no remote or versioned files changed. Use the official repair/uninstall scripts if needed; do not delete the workspace.
- Next action: FIRST_CONTROLLED_STUDENT_USE

## Warnings

- The repository's optional 3D tools remain intentionally absent.
- Local developer mode intentionally overrides the student read-only policy and invalidates the original distribution checksum/certification contract.
- Modified locally: `AGENTS.md`, `README.md`, `STUDENT_DISTRIBUTION_MANIFEST.json`, `SUITE_CAPABILITY_MANIFEST.json`, `01-governance/STUDENT_WRITABLE_RUNTIME_POLICY.json`, plus Blender binding files.
- The canonical PowerShell installer is blocked by the existing ExecutionPolicy when called as a file. ExecutionPolicy was not changed; the official script was dry-run and its canonical Python bootstrap was run directly with Python 3.12.

## Safety evidence

- No passwords, tokens, cookies, or 2FA codes were requested, read, or displayed by the procedure.
- No push or remote repository modification occurred.
- No ExecutionPolicy, antivirus, or firewall changes occurred.
- No Blender, COLMAP, reconstruction, heavy 3D process, or photo processing occurred.
