## Title
git-kit commit: `ty check` flags the POSIX-only `os.getuid` import on a Windows host, while CI passes

## Summary
On Windows, `commit`'s step 7.5 (`git-lint-staged-python.sh`, which runs `ty check` on staged `.py` files) reports a failure in `collect_codacy.py`. The code is correct, and CI on Linux passes. The local gate disagrees with CI only because `ty` resolves imports for the host platform.

## Environment
- **Product/Service**: git-kit `commit` skill, `git-lint-staged-python.sh`, `ty` run through `uv`
- **Region/Version**: Windows 11, Python 3.13 (`requires-python >=3.13`), 2026-12-01

## Reproduction Steps
1. On a Windows host, stage any change to `plugins/quality-kit/skills/collecting-analysis-findings/scripts/collect_codacy.py`.
2. Run the `commit` skill. Step 7.5 runs `git-lint-staged-python.sh`.

## Expected Behavior
The local gate gives the same result as CI's `Python quality (ruff, ty, pytest)` job, which passes on the same code.

## Actual Behavior
`ty check` exits non-zero, and the commit asks whether to proceed anyway.

## Error Details
```
error[import-not-found]: Module `os` has no member `getuid`
  --> plugins/quality-kit/skills/collecting-analysis-findings/scripts/collect_codacy.py:30:20
   |
30 |     from os import getuid as _os_getuid
info: The member may be available on other Python versions or platforms
```

The import is deliberate. It sits inside `try/except ImportError` and is used only by the POSIX ownership check on the scratchpad directory. `pyproject.toml`'s `[tool.ty.environment]` sets no `python-platform`, so `ty` checks against the host platform.

## Impact
**Low**: nothing breaks, and the commit can proceed. But a Windows user gets a failure on code their commit didn't touch, which trains people to override the gate.

## Additional Context
Possible fixes:
- Set `python-platform = "linux"` in `[tool.ty.environment]` so local runs match CI.
- Add a line-level `ty` ignore with a reason on the guarded import.
- Have `git-lint-staged-python.sh` pass `--python-platform`.

Related: #453 (other plugin-script `ty` diagnostics, including a Windows-only `ctypes` case) and #596 (the Windows verification during which this came up).
