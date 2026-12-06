# plugin-devkit: decide how the agent and skill trigger tests handle Bedrock, Vertex and Foundry setups

## Summary
The trigger tests in agent-development and skill-development refuse to run when Claude Code is set up for Bedrock, Vertex or Foundry. Decide whether these setups need real support, and whether a switch set to `0` should count as off.

## Environment
- **Product/Service**: plugin-devkit, `agent-development/scripts/test-agent-trigger.sh` (`_child_env()`) and `skill-development/scripts/utils.py` (`child_env()`)
- **Region/Version**: current `main`; split out of #570 (issuecomment-7304730460)

## Reproduction Steps
1. Set `CLAUDE_CODE_USE_BEDROCK`, `CLAUDE_CODE_USE_VERTEX` or `CLAUDE_CODE_USE_FOUNDRY` to any non-empty value, including `0`.
2. Run the agent trigger test, or the skill-development description loop.
3. The script refuses to start its child session.

## Expected Behavior
A recorded decision on whether these providers are supported, with both scripts behaving the same way.

## Actual Behavior
Both scripts refuse whenever one of the three variables is non-empty. This is deliberate: those providers' credentials are not passed to the child session, and the error message says how to add them. A value of `0` is refused too.

## Impact
**Medium**: users on Bedrock, Vertex or Foundry can't run these tests at all. Users on the default API aren't affected.

## Additional Context
Two decisions:
1. **Support or keep refusing:** pass the provider's credentials (and region and model settings) through to the child session, or keep the refusal and document it.
2. **`0` as off:** check whether Claude Code itself treats `CLAUDE_CODE_USE_*=0` as off. If it does, change both scripts together so they ignore a `0`.

The variable list is duplicated in both files (`test-agent-trigger.sh` around line 462, `utils.py` around line 69), so any change must update both.
