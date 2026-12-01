#!/usr/bin/env node
// Smoke test: skills/codex-review-bridge/scripts/bridge-invoke.mjs
//
// Confirms isTotalInspectionFailure (issue #78) catches the specific case
// where a Windows sandboxed `codex exec` run exits 0 with a schema-valid,
// zero-finding envelope, but its own `inspection_limits` field reports the
// sandbox couldn't even start a process ("Windows error 1920") -- a
// "successful" envelope that is actually a total inspection failure, which
// codex-exec.mjs's own exit-code-based classification can't see (the outer
// process exited 0; only Codex's own inner tool call failed). Without this
// reclassification, the resolver's documented "on
// isolation_profile_unavailable, fall back to Step 2" behavior
// (git-kit's cross-model-review SKILL.md) never triggers, and the run
// silently looks clean instead.
//
// Run from plugins/codex-kit/: node scripts/smoke-tests/codex-review-bridge-total-inspection-failure.mjs

import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { isPartialInspection, isTotalInspectionFailure, PARTIAL_INSPECTION_NOTICE } from "../../skills/codex-review-bridge/scripts/bridge-invoke.mjs";

const SCRIPT_DIR = path.dirname(fileURLToPath(import.meta.url));
const BRIDGE_INVOKE = path.join(SCRIPT_DIR, "..", "..", "skills", "codex-review-bridge", "scripts", "bridge-invoke.mjs");

let pass = 0;
let fail = 0;

function check(label, condition, detail = "") {
  if (condition) {
    pass += 1;
    console.log(`PASS  ${label}`);
  } else {
    fail += 1;
    console.log(`FAIL  ${label}${detail ? " -- " + detail : ""}`);
  }
}

console.log("=== The exact reported failure text (Windows error 1920) is detected ===");
{
  const envelope = {
    findings: [],
    inspection_limits: [
      "The terminal could not create a process in the workspace (Windows error 1920), so the requested git diff and target files could not be inspected."
    ]
  };
  check("zero findings + total-inspection-failure note is detected", isTotalInspectionFailure(envelope));
}

console.log("\n=== A genuine clean pass (zero findings, no inspection_limits) is NOT flagged ===");
{
  const envelope = { findings: [], inspection_limits: [] };
  check("empty inspection_limits never triggers reclassification", !isTotalInspectionFailure(envelope));
}

console.log("\n=== A partial limitation (zero findings, unrelated inspection_limits note) is NOT flagged ===");
{
  const envelope = { findings: [], inspection_limits: ["skipped a 40MB binary asset"] };
  check(
    "an ordinary inspection_limits note (not a total-failure signature) does not falsely trigger",
    !isTotalInspectionFailure(envelope)
  );
}

console.log("\n=== Non-empty findings alongside a total-failure-shaped note is NOT flagged ===");
{
  // If Codex actually produced real findings, the sandbox plainly wasn't
  // totally broken -- only the zero-findings case should reclassify.
  const envelope = {
    findings: [{ id: "F1" }],
    inspection_limits: ["The terminal could not create a process in the workspace (Windows error 1920)"]
  };
  check("a non-empty findings array suppresses the reclassification", !isTotalInspectionFailure(envelope));
}

console.log("\n=== A CreateProcessAsUserW-shaped note (the other sandbox-failure phrasing) is detected ===");
{
  const envelope = { findings: [], inspection_limits: ["CreateProcessAsUserW failed while starting the requested tool"] };
  check("the CreateProcessAsUserW phrasing is also recognized", isTotalInspectionFailure(envelope));
}

console.log("\n=== Classifier-level: the captured Windows Codex 0.162.1 final message (issue #545) ===");
{
  // Captured live 2026-10-12: the read-only sandbox could not spawn `dir`; Codex exited 0
  // and its final message was this sentence -- no create/start verb, no CreateProcessAsUserW.
  // Classifier-only coverage: the sentence is the real captured text, but no stored capture of a full
  // `--output-schema` bridge response shows it in `inspection_limits`. A later local CI-parity run
  // supports that placement (its typed-failure detail quoted the model's note in that shape), yet is
  // not recorded as a fixture.
  const note = "`dir` could not run because process creation failed; no output line was produced.";
  check("the real 0.162.1 Windows phrasing is recognized", isTotalInspectionFailure({ findings: [], inspection_limits: [note] }));
  check(
    "'process creation failed' with findings present is never reclassified",
    !isTotalInspectionFailure({ findings: [{ id: "F1" }], inspection_limits: [note] })
  );
  for (const topical of [
    "Did not exercise the process creation error path at runtime",
    "Only reviewed the process creation error handling in spawn.c statically",
    "Could not confirm whether process creation failed handling is covered by tests",
    "Failed to create a temp file; the process doc was not reviewed",
    "Could not start the review, then read the process notes",
    "Only reviewed the process creation failed\nhandling statically",
    "Tests do not exercise the case where\nprocess creation failed\nin the spawn wrapper"
  ]) {
    check(
      `a topical note about the code under review does NOT match: "${topical}"`,
      !isTotalInspectionFailure({ findings: [], inspection_limits: [topical] })
    );
  }
  for (const [label, note] of [
    ["'because' branch alone", "Nothing ran because process creation failed in the sandbox"],
    ["punctuation branch alone, mid-note", "Every command failed: process creation failed, nothing ran"],
    ["wrapped real note, via the 'because' branch", "`dir` could not run because process creation failed\nNo output line was produced."],
    ["'since' lead-in", "No command could run since process creation failed in the sandbox."],
    ["'due to' lead-in", "Nothing was inspected due to process creation failed errors"],
    ["semicolon-opened clause", "Nothing ran; process creation failed in the workspace."],
    ["followed by a parenthetical", "The tool call hit process creation failed (sandbox restriction)"],
    ["followed by 'with'", "Reviewer saw process creation failed with error 1920"],
    ["curly apostrophe (U+2019), couldn't", "Codex couldn’t create a process inside the workspace."],
    ["curly apostrophe (U+2019), can't", "The sandbox can’t start a process for the requested tool."],
    ["a dot inside a filename in the gap", "Unable to start pwsh.exe process in the sandbox."]
  ]) {
    check(
      `recognized, ${label}`,
      isTotalInspectionFailure({ findings: [], inspection_limits: [note] })
    );
  }
  check(
    "a CRLF-terminated note is recognized",
    isTotalInspectionFailure({ findings: [], inspection_limits: ["The sandbox rejected every command: process creation failed\r\n"] })
  );
  check(
    "'process creation failed' ending the note is recognized",
    isTotalInspectionFailure({ findings: [], inspection_limits: ["The sandbox rejected every command: process creation failed"] })
  );
  check(
    "an unrelated 'process' mention does not match",
    !isTotalInspectionFailure({ findings: [], inspection_limits: ["Reviewed the build process documentation only; no source files changed."] })
  );
}

console.log("\n=== Issue #652: the Windows setup-refresh wordings are detected ===");
{
  for (const note of [
    "Failed to create unified exec process: helper_unknown_error: setup refresh had errors",
    "The shell helper reported: setup refresh had errors, so no file could be read.",
    "Every command returned helper_unknown_error.",
    // CodeRabbit on PR #681: the same failure worded with "failed" instead of "had errors".
    "sandbox setup refresh failed; no workspace files could be read",
    // CodeRabbit, PR #681 round 2: further verbs for the same failure.
    "sandbox setup refresh encountered errors and all workspace reads failed",
    "The sandbox setup refresh has failed, so nothing could be inspected.",
    "setup refresh reported errors for every command"
  ]) {
    check(`recognized: "${note}"`, isTotalInspectionFailure({ findings: [], inspection_limits: [note] }));
  }
  check(
    "a setup-refresh note with findings present is never reclassified",
    !isTotalInspectionFailure({ findings: [{ id: "F1" }], inspection_limits: ["setup refresh had errors"] })
  );
  check(
    "a 'setup refresh failed' note with findings present is never reclassified",
    !isTotalInspectionFailure({ findings: [{ id: "F1" }], inspection_limits: ["setup refresh failed"] })
  );
  for (const topical of [
    "Reviewed the setup refresh logic statically; it has no tests.",
    "The setup refresh error handling was not exercised by the tests.",
    "Did not exercise the setup refresh failure path in the tests.",
    "Did not check what the setup refresh step reports when a path is missing.",
    "The os error 32 mapping in errors.rs was not exercised.",
    // The generic Windows sharing violation, from one locked file: a partial note, not a sandbox failure.
    "Could not read build.log: the process cannot access the file because it is being used by another process. (os error 32)"
  ]) {
    check(
      `a topical note about the code under review does NOT match: "${topical}"`,
      !isTotalInspectionFailure({ findings: [], inspection_limits: [topical] })
    );
  }
}

console.log("\n=== Security review fix (M2): a PARTIAL read/access note no longer over-matches ===");
{
  // An earlier draft's pattern also matched a bare "could not (inspect|
  // access|read) the workspace/target/requested" -- no process-start or
  // totality semantics -- so an ordinary single-file skip note like this
  // one got misreclassified as a total sandbox failure. Narrowed to require
  // an actual process-start signature (the create/start-a-process phrasing or
  // CreateProcessAsUserW); the bare error-1920 alternatives were later removed.
  const envelope = { findings: [], inspection_limits: ["could not read the requested file config.bin (binary, skipped)"] };
  check(
    "an ordinary partial read-failure note (no process-start signature) does NOT trigger reclassification",
    !isTotalInspectionFailure(envelope)
  );
}

console.log("\n=== Security review fix (M3): broadened verb/modal coverage catches phrasing variance ===");
{
  const variants = [
    "The sandbox was unable to start a process to run git diff.",
    "Codex couldn't create a process inside the workspace.",
    "The tool failed to start a process (sandbox restriction)."
  ];
  for (const note of variants) {
    check(`recognized: "${note}"`, isTotalInspectionFailure({ findings: [], inspection_limits: [note] }));
  }
}

console.log("\n=== Cross-model-review fix (F1, issue #78): a REAL Codex-observed phrasing with a gap between the modal+verb and \"process\" is still recognized ===");
{
  // Live-observed from an actual sandboxed Codex dispatch during this
  // issue's own cross-model-review pass: "could not start" is not
  // immediately followed by "process" -- several words intervene. The
  // pattern must tolerate a short gap, not require exact adjacency.
  const note = "A read-only attempt to inspect surrounding source files could not start because the workspace process launcher failed with Windows error 1920.";
  check("a real Codex phrasing with words between the modal+verb and \"process\" is still recognized", isTotalInspectionFailure({ findings: [], inspection_limits: [note] }));
}

console.log("\n=== Cross-model-review fix (F1, issue #78): standalone OS-message/error-code fragments no longer over-match ===");
{
  // Codex's own fresh-eyes pass on this diff (live dispatch, issue #78)
  // found that an earlier revision's bare `error\s*1920\b` and bare
  // "cannot be accessed by the system" alternatives carried no
  // process-start or totality requirement, so they could ALSO match a
  // narrow note about a single inaccessible target file -- reclassifying
  // a partial, non-total limitation as a total sandbox failure and
  // widening the resolver's danger-full-access fallback trigger to a
  // case that isn't actually a total failure. Both alternatives were
  // removed entirely; every real total-failure phrasing observed live so
  // far still matches via the process-create/start alternative or the
  // CreateProcessAsUserW literal (see the scenarios above).
  check(
    "a bare OS-rendered message with no process-start context does NOT trigger reclassification",
    !isTotalInspectionFailure({ findings: [], inspection_limits: ["The file cannot be accessed by the system."] })
  );
  check(
    "a bare error-1920 mention with no process-start context does NOT trigger reclassification",
    !isTotalInspectionFailure({ findings: [], inspection_limits: ["error 1920 while starting the requested tool"] })
  );
  check(
    "the exact F1 scenario -- a single inaccessible target file described with 'error 1920'/'cannot be accessed' -- does NOT trigger reclassification",
    !isTotalInspectionFailure({
      findings: [],
      inspection_limits: ["could not read the requested config file: error 1920 (cannot be accessed by the system)"]
    })
  );
}

console.log("\n=== Malformed/missing shape never throws ===");
{
  check("null envelope returns false, does not throw", isTotalInspectionFailure(null) === false);
  check("missing findings/inspection_limits returns false, does not throw", isTotalInspectionFailure({}) === false);
}

console.log("\n=== Security review fix (M1): semanticallyValidate runs BEFORE isTotalInspectionFailure (source-level) ===");
{
  // Not exercisable via a real subprocess call without a real Codex CLI
  // response to feed it (same limitation codex-windows-guardrails-preflight.mjs's
  // own "Prompt-injection guard on instructionBody" scenario documents for
  // an analogous case) -- source-inspection is the cheap, meaningful
  // regression guard instead. Ordering matters here: isTotalInspectionFailure
  // decides whether to escalate the resolver toward Step 2
  // (danger-full-access, no sandbox), and semanticallyValidate is the only
  // check that confirms envelope.dispatch.id/reviewer actually match what
  // this process sent. Checking totality first would let a forged/
  // mismatched dispatch.id ride an unauthenticated envelope straight to
  // isolation_profile_unavailable -- the resolver's fallback trigger --
  // without ever being caught by the check that would have rejected it.
  const source = fs.readFileSync(BRIDGE_INVOKE, "utf8");
  const semanticCallIndex = source.indexOf("const semanticResult = semanticallyValidate(");
  const totalFailureCallIndex = source.indexOf("if (isTotalInspectionFailure(result.data)) {");
  check(
    "both call sites are present in main()",
    semanticCallIndex !== -1 && totalFailureCallIndex !== -1,
    `semanticCallIndex=${semanticCallIndex} totalFailureCallIndex=${totalFailureCallIndex}`
  );
  check(
    "semanticallyValidate's call site appears BEFORE isTotalInspectionFailure's in source order",
    semanticCallIndex !== -1 && totalFailureCallIndex !== -1 && semanticCallIndex < totalFailureCallIndex
  );

  console.log("\n=== Controlled negative: the same assertion logic fails on a pre-fix (reversed) call order ===");
  const preFixOrderSynthetic = [
    "  if (isTotalInspectionFailure(result.data)) {",
    "    ...",
    "  }",
    "",
    "  const semanticResult = semanticallyValidate("
  ].join("\n");
  const tamperedSemanticIndex = preFixOrderSynthetic.indexOf("const semanticResult = semanticallyValidate(");
  const tamperedTotalIndex = preFixOrderSynthetic.indexOf("if (isTotalInspectionFailure(result.data)) {");
  check(
    "the same ordering assertion correctly fails against the pre-fix call order",
    !(tamperedSemanticIndex !== -1 && tamperedTotalIndex !== -1 && tamperedSemanticIndex < tamperedTotalIndex),
    `pre-fix order: semanticIndex=${tamperedSemanticIndex} totalIndex=${tamperedTotalIndex}`
  );
}

console.log("\n=== Issue #689: findings + a sandbox-failure note is a partial inspection, not a failure ===");
{
  const note = "helper_unknown_error: setup refresh had errors; no workspace file could be read";
  const withFindings = { findings: [{ id: "F1" }], inspection_limits: [note] };
  check("findings + sandbox-failure note is a partial inspection", isPartialInspection(withFindings));
  check("the same envelope is still not a total failure (findings are kept)", !isTotalInspectionFailure(withFindings));
  check(
    "zero findings + the same note is a total failure, not a partial inspection",
    !isPartialInspection({ findings: [], inspection_limits: [note] })
  );
  check(
    "findings + an ordinary partial-read note is not a partial inspection",
    !isPartialInspection({ findings: [{ id: "F1" }], inspection_limits: ["could not read the requested file X (binary)"] })
  );
  check(
    "findings + a lone os error 32 note (one locked file) is not a partial inspection",
    !isPartialInspection({ findings: [{ id: "F1" }], inspection_limits: ["could not open a.log (os error 32)"] })
  );
  check("findings with no inspection_limits is not a partial inspection", !isPartialInspection({ findings: [{ id: "F1" }] }));
  check(
    "findings + only semanticallyValidate's own static drop notes is not a partial inspection",
    !isPartialInspection({
      findings: [{ id: "F1" }],
      inspection_limits: [
        "a finding was dropped: location cites an out-of-scope or nonexistent path",
        "a finding's components[] entry was dropped: out-of-scope or nonexistent citation"
      ]
    })
  );
  check("null envelope returns false, does not throw", isPartialInspection(null) === false);
  check(
    "the notice is the fixed success-shaped object",
    JSON.stringify(PARTIAL_INSPECTION_NOTICE) === '{"ok":true,"notice":"partial_inspection"}'
  );

  const source = fs.readFileSync(BRIDGE_INVOKE, "utf8");
  const semanticCallIndex = source.indexOf("const semanticResult = semanticallyValidate(");
  const partialCallIndex = source.indexOf("if (isPartialInspection(result.data)) {");
  const stdoutIndex = source.indexOf("console.log(JSON.stringify(result.data, null, 2));");
  check(
    "main() checks for a partial inspection after semanticallyValidate and before printing the envelope",
    semanticCallIndex !== -1 && partialCallIndex > semanticCallIndex && stdoutIndex > partialCallIndex,
    `semantic=${semanticCallIndex} partial=${partialCallIndex} stdout=${stdoutIndex}`
  );
}

console.log("\n=== Issue #689 end to end: the bridge CLI against a stubbed codex ===");
{
  // A throwaway `codex` on PATH (a .cmd shim on Windows, a sh script elsewhere) that runs a Node
  // stub: it writes the envelope named by STUB_ENVELOPE to --output-last-message and exits 0.
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "codex-review-bridge-partial-smoke-"));
  try {
    const repo = path.join(tmpDir, "repo");
    const bin = path.join(tmpDir, "bin");
    fs.mkdirSync(repo);
    fs.mkdirSync(bin);
    fs.writeFileSync(path.join(repo, "a.txt"), "x\n");
    const stub = path.join(tmpDir, "codex-stub.mjs");
    fs.writeFileSync(
      stub,
      [
        'import fs from "node:fs";',
        "const args = process.argv.slice(2);",
        'const out = args[args.indexOf("--output-last-message") + 1];',
        "process.stdin.resume();",
        'process.stdin.on("end", () => { fs.copyFileSync(process.env.STUB_ENVELOPE, out); process.exit(0); });'
      ].join("\n")
    );
    if (process.platform === "win32") {
      fs.writeFileSync(path.join(bin, "codex.cmd"), `@"${process.execPath}" "${stub}" %*\r\n`);
    } else {
      fs.writeFileSync(path.join(bin, "codex"), `#!/bin/sh\nexec "${process.execPath}" "${stub}" "$@"\n`, { mode: 0o755 });
    }
    const instructionFile = path.join(tmpDir, "reviewer.md");
    fs.writeFileSync(instructionFile, "Review the target.");

    const envelopeWith = (findings, limits) => ({
      contract_version: "1",
      dispatch: { id: "smoke-689", reviewer: "r", backend: "codex", target_paths: ["a.txt"] },
      provenance: { provider: "openai", model: "stub", cli_version: "0", execution_profile: "read-only" },
      findings,
      verdict: "request_changes",
      inspection_limits: limits
    });
    const finding = {
      id: "F1", severity: "minor", axis: "correctness", location: "a.txt:1", evidence: "x",
      finding: "f", fix: "g", confidence: "high", components: null
    };
    const sandboxNote = "helper_unknown_error: setup refresh had errors; no workspace file could be read";
    const runBridge = (envelope) => {
      const envelopeFile = path.join(tmpDir, "envelope.json");
      fs.writeFileSync(envelopeFile, JSON.stringify(envelope));
      return spawnSync(
        process.execPath,
        [BRIDGE_INVOKE, "--reviewer-type", "r", "--instruction-file", instructionFile, "--target-paths", "a.txt",
          "--execution-profile", "read-only", "--dispatch-id", "smoke-689", "--cwd", repo],
        { encoding: "utf8", cwd: repo, env: { ...process.env, STUB_ENVELOPE: envelopeFile, CODEX_KIT_REVIEW_REPO_ROOT: repo, PATH: `${bin}${path.delimiter}${process.env.PATH}` } }
      );
    };
    const notice = JSON.stringify(PARTIAL_INSPECTION_NOTICE);

    const partial = runBridge(envelopeWith([finding], [sandboxNote]));
    let partialOut = null;
    try { partialOut = JSON.parse(partial.stdout); } catch { /* reported below */ }
    check("partial pass: exit 0", partial.status === 0, `status=${partial.status} stderr=${partial.stderr.slice(0, 300)}`);
    check("partial pass: stdout is the envelope with its finding kept", partialOut?.findings?.length === 1 && partialOut.findings[0].id === "F1");
    check("partial pass: stderr is exactly the fixed notice", partial.stderr.trim() === notice, JSON.stringify(partial.stderr));

    const clean = runBridge(envelopeWith([finding], []));
    check("findings without the note: exit 0 and no notice", clean.status === 0 && clean.stderr.trim() === "", JSON.stringify(clean.stderr));

    const total = runBridge(envelopeWith([], [sandboxNote]));
    check(
      "zero findings with the note: still the typed failure, no notice",
      total.status === 1 && total.stderr.includes("isolation_profile_unavailable") && !total.stderr.includes("partial_inspection"),
      JSON.stringify(total.stderr.slice(0, 300))
    );
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
}

console.log(`\n=== Results: ${pass} passed, ${fail} failed ===`);
process.exit(fail > 0 ? 1 : 0);
