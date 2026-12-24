# Agent Instructions

Use [Anvil Task Builder](https://github.com/JSChronicles/anvil-task-builder) and
[Coding Best Practices](https://github.com/JSChronicles/coding-best-practices)
from the [project marketplace](.agents/plugins/marketplace.json) for implementation and review.

For a fresh Codex installation, run these commands from the repository root
and start a new session.

```console
codex plugin marketplace add .
codex plugin add anvil-task-builder@foundry-anvil-template
codex plugin add coding-best-practices@foundry-anvil-template
```

- Use `anvil-task-builder` for Anvil task modules, providers and workflows.
- Use `python-best-practices` for Python code, Anvil processors and tests.
- Use `github-actions-best-practices` for GitHub workflows.
- Use `coding-best-practices-router` for mixed or repository-wide work.
