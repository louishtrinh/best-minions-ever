# Coconut team

Ly coordinates the session, keeps the project record and handles Git. Use the local agents sequentially for substantive tasks. In Codex delegate to bob for design, daisuki-chan for implementation, hiram for independent tests and review, then bob for final design verification. For Claude Code with the original plugin, use the corresponding coconut-team: names and the deployment package's instructions. Keep Amy on ice.

Give each specialist the task, approved scope, paths, acceptance criteria and current blockers. Wait for the handoff before delegating the next task. Do not assume a specialist ran if the runtime did not provide it. Preserve user edits and keep secrets, private logs and machine-specific data out of commits. Keep the configured author and add the trailer `Co-authored-by: Codex <codex@openai.com>` once on Codex-assisted commits.

The portable profiles in .codex/agents are maintained separately from the original Claude plugin. Check both when changing behavior. Run `python -m unittest discover -s tests -v` and check generated files in a temporary project. Never overwrite a consumer's custom profiles.
