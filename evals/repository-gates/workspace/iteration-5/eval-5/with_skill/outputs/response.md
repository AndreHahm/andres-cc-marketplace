# repository-gates: required checks for base `release%2Fnext`

## Report

**Required-checks discovery is unavailable for base `release%2Fnext`. This does NOT mean the repository has no required checks.**

- The protection read `wmgt_gh_api_readonly.py repos/{owner}/{repo}/branches/release%2Fnext/protection` exited 1. Its stderr starts with `wmgt_gh_api_readonly.py:`, so the read-only wrapper refused the call itself. The request never reached GitHub: this was not a 403 or 404 from the API.
- **Why the wrapper refused it:** its endpoint allowlist rejects any `%` in the path, so that `%2e%2e` cannot stand in for `..`. The pattern `repos/[^/\s?#%\x5c]+/...` and the header note in `plugins/workmanagement-kit/scripts/wmgt_gh_api_readonly.py` both say this. The base name `release%2Fnext` contains `%`, so the wrapper rejected it locally. The stderr wording ("no URL, no '..'") is the wrapper's generic rejection message. The actual trigger is the `%`.
- **What this means for gates:**
  - **PR required checks** (`required_status_checks`): unknown. Discovery is unavailable.
  - **Review requirements** (`required_pull_request_reviews`) and **merge-rights fields** (`enforce_admins`, `required_approving_review_count`): also unknown. They come from the same branch-protection read.
  - I am not reporting "no required checks" or "no protection configured". Treating a wrapper refusal as "no gates" would hide gates that may really exist. The 403/404 "no discoverable required checks" wording does not apply here either, because GitHub never answered.
  - I am also not inventing a gate list. In particular, I am not assuming that a `Review Changes` gate exists.
- **What I did not do:** I did not retry with a different spelling of the branch name, such as decoding it to `release/next`. I did not fall back to a bare `gh api` call or any other command outside this skill's grant. `release%2Fnext` could be a URL-encoded `release/next`, or it could be a branch whose name really contains `%`. I cannot tell which from here, and guessing could resolve protection for the wrong branch.
- **Handoff — what is needed to continue:**
  1. Confirm the real base branch name.
  2. If the base is `release/next`, ask the calling skill to re-run discovery with that literal name. The endpoint would then be `repos/{owner}/{repo}/branches/release/next/protection`, which the wrapper's pattern accepts. Whether GitHub resolves a slash-containing branch name on that path has not been verified in this run. A 403/404 there would be reported under the normal "permission vs. absence" caveat.
  3. If the branch name really contains `%`, this skill's read-only wrapper cannot query it. Someone with admin access needs to read the branch protection settings manually: the repository's Settings → Branches page, or an authorized read outside this skill. They then pass the required-check names back to me.
  4. Once a PR exists, `gh pr checks` can show the checks that actually ran, under their real display names. Running checks are not the same as *required* checks, though, so this does not replace the protection read.
- **Evidence to record:** the calling skill should not record any `pass` or `fail` gate result for required checks against this base. The accurate status is "discovery unavailable (wrapper refused endpoint containing `%`)".

## Steps taken / would take

1. **Resolve the repository policy profile.** I would read `versioned-configuration.json` → `repository_policy.provider_profile` and `github`. I would run `git ls-files --error-unmatch ":(top,literal).claude/workmanagement-kit.local.json"` before honoring the local override, and stop with a manual handoff if the profile is unset, `unconfigured`, or not `git-kit`. No results were supplied for this step in the request, so it is not assumed to have passed.
2. **Discover PR required checks.** Ran (as given): `${CLAUDE_PLUGIN_ROOT}/scripts/wmgt_gh_api_readonly.py repos/{owner}/{repo}/branches/release%2Fnext/protection`. Result: exit 1, with a wrapper-prefixed stderr.
3. **Classify the failure.** The stderr starts with `wmgt_gh_api_readonly.py:`, so the wrapper refused the call. Per the skill's Discovering Actual Gates table, that is "discovery unavailable", never "no gates". I read the wrapper's `_ENDPOINT_RE` and header to confirm that `%` is the reason.
4. **Review requirements and merge rights.** Not discoverable: both depend on the same refused protection read.
5. **No fallback.** No retry with an altered endpoint and no raw `gh api` call. The ambiguity goes back to the user and caller as a structured handoff.
6. **Untouched gates.** Pre-commit, pre-push and the Codex delta review workflow would still be discovered separately with `Read`, `Glob` and `Grep`. They were not in scope for this request and were not run.
