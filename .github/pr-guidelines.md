# Pull Request Rules

These rules apply to every pull request in this repository.

## Required in every PR
1. **Summary** — explain what changed.
2. **Why** — explain why the change is needed.
3. **Changes** — list the important code/doc/config changes.
4. **Verification** — include the commands/checks you ran and the result.
5. **Risks / Follow-ups** — call out anything intentionally deferred or still risky.

## Required for UI changes
If a PR changes any user-visible UI, the PR body must include screenshots or recordings.

### Screenshot rule
- Include **Before** and **After** when practical.
- If the change affects multiple screens/states, include the relevant views.
- If the change is responsive, include the most important viewport(s).
- If the change affects theming or interaction states, include the meaningful state(s).
- If screenshots cannot be attached, explicitly explain why in the PR body.

## Preferred format
Use the repository PR template at:
- `.github/PULL_REQUEST_TEMPLATE.md`

## Minimum UI screenshot checklist
For UI-affecting PRs, include:
- changed page/component name
- before/after screenshots or a short recording
- any known gaps or areas not covered by the screenshots
