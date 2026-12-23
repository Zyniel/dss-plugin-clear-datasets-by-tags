# Contributing

Bug reports, ideas and pull requests are welcome.

## Report a bug

Open an [issue](https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/issues/new/choose) with the bug report form. Give the DSS version, the plugin version and, if you can, the `RECAP_JSON` line of the run log: it holds the whole recap. Issues are public: remove the names and data you do not want to share.

Never report a vulnerability in an issue: follow the [security policy](SECURITY.md).

## Change the code

1. Set up the project: see [development](../docs/dev/development.md).
2. Read the [architecture](../docs/dev/architecture.md) and the [coding standards](../CODING_STANDARDS.md). To add a macro, follow [add a macro](../docs/dev/adding-a-macro.md).
3. With each change: tests, the notes of the next release, as [releasing](../docs/dev/releasing.md#while-you-develop) says, and the docs it touches. The checks of the CI must pass: `uv run python check.py` runs them, as the CI does.
4. Commit with your GitHub noreply address, as [development](../docs/dev/development.md#set-up) explains.
5. Open a pull request on `main`, never on `stable`, which only a release changes, and go through the checklist of its [template](pull_request_template.md). Say what you checked on a real DSS, if anything. If your change touches the plugin and adds nothing to the notes of the next release, say why: the maintainer adds the label `no-changelog`, and the CI no longer asks for them.
