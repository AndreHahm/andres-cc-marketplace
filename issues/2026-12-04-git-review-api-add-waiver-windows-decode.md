## Summary
`git-review-api.py add-waiver` exits 1 on Windows after the PR-body write has already landed

## Environment
- **Product/Service**: git-kit, `plugins/git-kit/scripts/git-review-api.py` (run from its `.claude/scripts/` mirror)
- **Region/Version**: Windows 11, Python 3.13
- **Browser/OS**: Windows

## Reproduction Steps
1. On Windows, run `add-waiver` for a PR whose body contains non-ASCII text (for example a waiver line with an en dash).
2. The body edit is sent and lands.
3. The script re-reads the body to confirm the write.

## Expected Behavior
The re-read decodes `gh`'s UTF-8 output, confirms the waiver line and the script exits 0.

## Actual Behavior
The re-read in `_read_pr` (called from `add_waiver`) crashes and the script exits 1, although the
write succeeded: reading the body afterwards showed the waiver line, en dash included, landed byte-exact.

## Error Details
~~~
UnicodeDecodeError: 'charmap' codec can't decode byte 0x9d in position 1838: character maps to <undefined>
  (raised in subprocess's reader thread)
TypeError: the JSON object must be str, bytes or bytearray, not NoneType
  (json.loads(result.stdout) in _read_pr)
~~~

## Visual Evidence
None.

## Impact
**Medium** - a misleading failure after a successful write. A caller may retry (a second `add-waiver`
would refuse or duplicate the line) or report the waiver as not added. Workaround exists: set
`PYTHONUTF8=1`, which requires dropping `python -I` (isolated mode ignores `PYTHON*` variables).

## Additional Context
Cause: `subprocess.run(..., text=True)` without `encoding=` decodes with the Windows locale codec
(cp1252), not UTF-8. The same pattern appears at three call sites in the script (around lines 592, 670
and 741). Likely fix: pass `encoding="utf-8"` to those calls and add a regression test that feeds
non-ASCII `gh` output. Found while working on PR #1005, which does not touch this script.
