# Principia stable API release and publishing

Package distribution name: `principia-core`; Python module and CLI:
`principia`. Version `1.0.0` is the stable API release. It does not certify arbitrary domain or production behavior. The owner selected MIT; the license applies to the public Principia
software and associated public documentation, not any excluded private
application data or third-party rights.

## Local install

From a verified Git commit:
```sh
python -m pip install "principia-core @ git+https://github.com/HyungseonSong-plasma/Principia.git@COMMIT_SHA"
principia --version
python -m principia --help
```

Or use the matching built wheel:
```sh
python -m pip install --no-deps principia_core-1.0.0-py3-none-any.whl
```

After an authorized publication to PyPI (not before):
```sh
python -m pip install principia-core==1.0.0
```

## Build and verify

```sh
python -m pip install build twine
python -m unittest discover -s tests -v
python -m build
python -m twine check --strict dist/*
```

A universal wheel contains only the public runtime and license/metadata. The
source distribution additionally includes public tests, docs, and synthetic
benchmark fixtures. Do not copy private corpora into the source tree.

`principia audit --packet packet.json --rules rules.json --context context.json
--root sources --out report.json` evaluates versioned explicitly mapped
requirements. `principia score` and `principia compare` read sealed benchmark
artifacts; run `principia --help` for arguments. Exit 0 means the operation
produced a report, not that every requirement passed. Exit 2 means command or
input error. Existing reports are never overwritten by the CLI.

## Release gate: account owner must configure publishing

No package is automatically published by a push. GitHub Actions validation
runs separately. The manual `publish.yml` workflow requires main, an exact
package version, a destination and the typed confirmation `PUBLISH`.

1. Inspect package name `principia-core` on PyPI and TestPyPI. Search/no
   result or a pending trusted publisher does **not** reserve a name. Do not
   publish over a name you do not control.
2. Configure GitHub environments `github-release`, `testpypi`, `pypi` and
   enable the owner approval/restrictions appropriate for the repo. No
   long-lived API tokens are needed for PyPI with Trusted Publishing.
3. In TestPyPI, create an account or sign in and register a pending Trusted
   Publisher (or existing-project publisher). In PyPI do the same separately
   only after the test deployment succeeds:
   - Project: `principia-core`
   - Owner: `HyungseonSong-plasma`
   - Repository: `Principia`
   - Workflow: `publish.yml`
   - Environment: `testpypi` or `pypi`, respectively.
4. On GitHub Actions select **Publish Principia manually**, enter the exact
   version, select `github` to create the GitHub release or
   `testpypi` for the test index (separate account). Only then select `pypi`
   to publish the same tested version on the real index.
5. Verify wheel/sdist hashes and install in a clean environment from the
   exact release. A successful automated release is not proof of correctness
   on unseen real-world tasks. Use the Phase 5 benchmark and independent
   product review; pin clients to a reviewed release/commit.

Reference: [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/),
[TestPyPI](https://packaging.python.org/en/latest/guides/using-testpypi/),
[metadata license fields](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/).
