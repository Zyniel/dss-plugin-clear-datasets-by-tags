# Integration tests

These tests run the macros on a real DSS. The other tests use fake DSS objects: only a real DSS shows how DSS really answers.

**Run them on a test DSS, never on a production DSS.** They create and delete projects, and can replace the plugin for every user.

## What you need

- A test DSS 13, with a license. Without a license, the tests of the editor, of the reader and of the scenarios fail.
- The API key of a DSS administrator: a global API key with the admin right, or the personal API key of an administrator.
- The personal API keys of an editor and of a reader, for the tests of their rights. These two users are not DSS administrators. Prefer existing users: a new user can take a license seat. Without these keys, these tests are skipped.

## The config file

**Never commit this file: it holds API keys and a password.** Save it as `dss-integration.json` in your home folder, where the commands below read it. In the repository, its only safe place is the root, where git ignores it.

```json
{
  "url": "http://127.0.0.1:10000",
  "project_owner": "admin",
  "install_plugin": true,
  "ui_login": "admin",
  "ui_password": "<password of admin>",
  "api_keys": {
    "admin": "<API key of a DSS administrator>",
    "editor": "<personal API key of the editor>",
    "reader": "<personal API key of the reader>"
  }
}
```

| Field | What to enter |
|---|---|
| `url` | The URL of the test DSS. |
| `project_owner` | The login of the user who owns the test projects, such as `admin`. |
| `install_plugin` | `true`: the tests first install the plugin of your folder, in place of the one that every user of this DSS has. `false`, the default: they run the plugin that the DSS has, not your code. |
| `ui_login`, `ui_password` | Only for the [screenshots](screenshots.md): the login and the password of `project_owner`. |
| `api_keys` | `admin` is required. `editor` and `reader` are optional. |
| `managed_connection` | Optional: the connection of the test datasets. Default: `filesystem_managed`. |

## Run them

In bash:

```bash
DSS_INTEGRATION_CONFIG=~/dss-integration.json uv run --group integration pytest tests/integration
```

In PowerShell:

```powershell
$env:DSS_INTEGRATION_CONFIG = "$HOME\dss-integration.json"; uv run --group integration pytest tests/integration
```

**PowerShell keeps the path until you close the terminal,** and `uv run pytest` then runs these tests on the DSS too. `check.py` never does: it hides this path from the tests. Unset the path when you are done:

```powershell
Remove-Item Env:DSS_INTEGRATION_CONFIG
```

The run worked when the last line says that all the tests passed, with none skipped, such as `20 passed`. If some are skipped, add `-rs` to the command: pytest says why.

If your config file is at the root of the repository, give its path in the command. A worktree, such as one of `.claude/worktrees`, has no copy of it: give the path of the one in the main checkout.

**Debugging tools can still show the API keys and the password,** such as the option `--pdb`. Never copy what they print. Without them, a test that fails shows no secret.

## When to run them

Run them before a pull request that changes the code DSS runs: `python-lib`, `python-runnables` or `tests/integration`. Set `install_plugin` to `true`, so that they run your code. Write the result in the pull request, and that the run replaced the plugin on that DSS.

Coding agents run them too, on the test DSS of the config file. They pass the config file through `DSS_INTEGRATION_CONFIG` only, and keep its API keys and its password out of messages, logs and commits.

## What they do on the DSS

- Each test creates its own project, `DSSPM_IT_<random>`, and deletes it at the end, also when the test fails. They never touch another project.
- They give the editor and the reader access to these projects only.
- They create no user and no API key. Delete the API keys that you created for them when you are done.

## What they check

Which datasets the macros clear and keep, the summary dataset, and what an editor and a reader can do. The top of each test file gives its rows of [verification](verification.md). Those of `test_summary_dataset.py` are 15 and 25.

## Add a test

1. Pick a row of [verification](verification.md) that is still to do.
2. Write the test in `tests/integration`, with the fixtures of `fixtures.py` and the helpers of `dss.py`: their docstrings say what each one gives. Work only in `scratch_project`, a new project that is deleted at the end.
3. Run it on a test DSS, then write the result in the row.
