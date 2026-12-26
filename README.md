# foundry-anvil-template

<a name="readme-top"></a>

[![task-validation][task-validation-badge]][task-validation-url]
[![ruff][ruff-badge]][ruff-url]
[![prek][prek-badge]][prek-url]

<!-- PROJECT LOGO -->
<br />
<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/anvil-logo-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="images/anvil-logo-light.png">
    <img src="images/anvil-logo-light.png" alt="Anvil logo" width="236">
  </picture>

  <h3 align="center">Anvil project template</h3>

  <p align="center">
    <a href="https://github.com/JSChronicles/anvil#usage"><strong>Read the Anvil documentation »</strong></a>
    <br />
    <a href="https://github.com/JSChronicles/foundry-anvil-template/issues/new?labels=Bug%2CNeeds+Triage&projects=&template=bug.yaml&title=%5BBUG%5D+%3A+%20">Report Bug</a>
    ·
    <a href="https://github.com/JSChronicles/foundry-anvil-template/issues/new?labels=enhancement%2Cfeature+request&projects=&template=feature.yaml&title=%5BFEATURE%5D%3A+%20">Request Feature</a>
  </p>
</div>

## Introduction

This repository is a consumer starter for [Anvil](https://github.com/JSChronicles/anvil), not the engine source itself. It provides:

- Starter directories for:
  - [yaml](./yaml/) - Configuration files Anvil uses to run tasks and processors across accounts.
  - [tasks](./tasks/) - Universal and provider-specific custom tasks that run across your configured targets.
  - [processors](./processors/) - Post-run processors that read Anvil result data and generate follow-up artifacts such as reports, summaries, or findings.
  - [hearth](./hearth/) - Opt-in example for publishing Anvil audit reports to GitHub Pages.
- Registered entry-point groups for universal tasks, the provider task packages
  in this template, and processors.
- Example GitHub Actions workflows you can adapt for your own environments.

Use this template when you want a repo that can:
- Install Anvil directly from your GitHub repository
- Expose project-local tasks and processors without forking Anvil
- Validate task discovery quickly with a noop config
- Give other teams a predictable layout for YAML, examples, docs, and CI wiring

For more, see the [documentation](https://opsfoundry.dev/).


## Usage
### Quick start

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/)
1. Create the environment and install this template project:
   1. `uv sync`
1. Install the provider extras you need, such as:
   1. `uv pip install "anvil[aws]"` or `uv pip install "anvil[azure]"`
1. Update [`yaml/noop.yaml`](./yaml/noop.yaml):
   1. Set `profile`
   1. Set `regions`
1. Validate that Anvil can discover tasks and processors:
   1. `uv run anvil list --tasks`
   1. `uv run anvil list --processors`
1. Run the starter config:
   1. `uv run anvil run --config-file .\yaml\noop.yaml --dry-run`

The shipped `noop` config is the smallest first run for validating auth, discovery, and result output before you switch over to custom tasks. It can be used to prove that Anvil is wired correctly before building larger multi-org workflows.

### Project-local Anvil profiles

Run Anvil from the project root to use project-local profiles. Anvil reads
the first matching source in this order:

1. The file named by `ANVIL_CONFIG`.
2. `./pyproject.toml` containing `[tool.anvil.providers]` or a subtable.
3. `./anvil.toml`.
4. `./.anvil/anvil.toml`.
5. `~/.anvil/anvil.toml`.

See the [provider profiles guide](https://opsfoundry.dev/anvil/provider-profiles/)
for TOML examples.

### Examples
See [Anvil examples on OpsFoundry](https://opsfoundry.dev/anvil/examples/) or [JSChronicles/anvil examples](https://github.com/JSChronicles/anvil/tree/main/examples)
for provider configurations and workflows.

For a complete GitHub Actions example that runs Anvil with AWS OIDC and uploads
the generated JSON results as workflow artifacts, see
[`examples/github-actions`](./examples/github-actions/README.md).

### Publish audit reports with Anvil Hearth

Anvil processors turn audit results into HTML reports (or any type you want). Hearth publishes those
reports to GitHub Pages and builds an index so your team can browse them and see
when each report was last refreshed. Choose which Anvil configs under `yaml/`
to run and which processors to use in [`hearth/config.yaml`](./hearth/config.yaml).

The template includes examples for inactive AWS accounts and IAM users.
You can refresh reports on a schedule or run selected audits from GitHub
Actions. Reports from audits you skip stay available on the site.

Try the [Hearth practice site](./examples/hearth-index.html) with mock data.
Download the index and both reports into the same folder, then open
`hearth-index.html` in your browser. You can search the index, open either report,
and try its charts and filters.

- [IAM users report](./examples/hearth-iam-users.html) with 21 users across three organizations.
- [WAF coverage report](./examples/hearth-waf.html) with 36 resources across two organizations, including AWS WAF and Cloudflare coverage.

Hearth is opt-in. To enable it, copy the workflow example into
`.github/workflows/` and choose **GitHub Actions** as your Pages source.
[Workflow example](./examples/github-actions/hearth.yaml) · [Setup guide](./hearth/README.md)


## License

foundry-anvil-template is licensed under either of

- Apache License, Version 2.0 ([LICENSE-APACHE](LICENSE-APACHE) or [https://www.apache.org/licenses/LICENSE-2.0](https://www.apache.org/licenses/LICENSE-2.0))
- MIT license ([LICENSE-MIT](LICENSE-MIT) or [https://opensource.org/licenses/MIT](https://opensource.org/licenses/MIT))

at your option.

Unless you explicitly state otherwise, any contribution intentionally submitted
for inclusion in foundry-anvil-template by you, as defined in the Apache-2.0 license,
shall be dually licensed as above, without any additional terms or conditions.

<!-- MARKDOWN LINKS & IMAGES -->

[task-validation-badge]: https://github.com/JSChronicles/foundry-anvil-template/actions/workflows/task-validation.yaml/badge.svg?branch=main
[task-validation-url]: https://github.com/JSChronicles/foundry-anvil-template/actions/workflows/task-validation.yaml
[ruff-badge]: https://github.com/JSChronicles/foundry-anvil-template/actions/workflows/ruff.yaml/badge.svg?branch=main
[ruff-url]: https://github.com/JSChronicles/foundry-anvil-template/actions/workflows/ruff.yaml
[prek-badge]: https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/j178/prek/master/docs/assets/badge-v0.json
[prek-url]: https://github.com/j178/prek
