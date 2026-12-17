# Anvil Hearth

Anvil tasks collect audit data, and Anvil processors turn the results into HTML
reports. The Hearth workflow runs the audits and publishes the processor output
to GitHub Pages with an index for readers. Keep your Anvil run configurations in
`yaml/` and choose which configs and processors to run in
[`hearth/config.yaml`](config.yaml).

## Set up GitHub Pages

1. In **Settings → Pages**, choose **GitHub Actions** as the source. Check the
   site's audience before adding reports that contain internal data.
   [GitHub Pages publishing settings](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
2. Copy the [example workflow](../examples/github-actions/hearth.yaml) to
   `.github/workflows/hearth.yaml` and commit it to `main`.

The workflow runs on pushes to `main`, on its configured schedule, and from
**Anvil Hearth** in the Actions tab. An empty registry publishes a landing page
and requires no provider credentials.

## Add a report

Add an entry to `hearth/config.yaml` with a unique kebab-case ID, a path to an existing config under `yaml/`, and the processor names in run order. Hearth
publishes the HTML files in the processor output folder `reports/`. Use the optional `reports` mapping to give those files display titles.

For AWS audits, set the repository variable `ANVIL_AWS_ROLE_ARN` to a read-only IAM role configured for GitHub Actions OIDC. Hearth installs Anvil's AWS support
and uses temporary credentials from that role. Use the runner's credentials in your Anvil config by omitting the local AWS profile. See the [AWS OIDC examples](../examples/github-actions/README.md).

List multiple processors under one audit to build several reports from the same Anvil run. Give each audit a config with a distinct filename, since Anvil
uses the filename without its extension in the results path.

### AWS report examples

The [inactive IAM users](../yaml/inactive-iam-users.yaml) example inventories
IAM users and flags users after 60 days of inactivity. The report opens with
all users and includes an **Inactive users** filter. It requires an Anvil
release that includes the revamped `list_iam_user` and `iam_users_report`.
Those components are available in the Anvil source checkout and landed after
`0.44.1`, the template's current locked version.

The [inactive accounts](../yaml/inactive-accounts.yaml) example works with
Anvil `0.44.1`. It uses Cost Explorer spend and resource counts across all
enabled regions to flag potentially inactive accounts.

Enable either commented example in [`hearth/config.yaml`](config.yaml) when
you're ready to publish. Update `role_name` in the corresponding YAML if your
AWS organization uses a different member-account role.

## Refresh reports

Hearth runs all audits on a schedule. To refresh specific audits from the Actions tab, enter their IDs separated by
commas. Run all audits once first so there is a saved site to carry forward. The workflow keeps the last published reports when a refresh produces none.
