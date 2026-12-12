# Publish a release

**Publishing a stable GitHub Release authorizes production publication to PyPI.** There is no later human approval. The maintainer owns version selection, tags, Releases, verification and recovery.

| Event | Workflow | Result |
| --- | --- | --- |
| Pull request or push to `main` | [CI](../../.github/workflows/ci.yml) | Required checks, including package qualification |
| Push a `v*` tag | [Package Build](../../.github/workflows/package-build.yml) | Candidate wheel and sdist available for inspection for seven days |
| Publish a GitHub Release | [Publish PyPI](../../.github/workflows/publish-pypi.yml) | A fresh qualified build from that tag, followed by automatic Trusted Publishing |

## Before tagging

- Confirm protection for `main` and immutable `v*` tags, immutable GitHub Releases and no active production publication.
- Check the `pypi` environment permits selected tag refs matching `v*` with no reviewer, timer, variable or secret. The PyPI Trusted Publisher must match this repository, `publish-pypi.yml` and that environment.
- Choose an unused normalized stable PEP 440 version. Update [project metadata](../../pyproject.toml) and the [release projection](../../src/comfyui_docker_helper/resources/release-projection/pyproject.toml) together. Refresh `uv.lock` and check all three versions agree.
- Run the [applicable checks](contributing.md#verify-a-change). Merge through a pull request after `CI / Required` passes. Verify the resulting `main` run too.

## Qualify a candidate

1. Tag the reviewed commit in protected `main` history as `v<project.version>`. Either a lightweight or annotated tag works. Push this tag alone. After remote creation, never move, recreate or delete a package tag.
2. Wait for the direct Package Build run. Check the commit and confirm exactly one standard sdist and one `py3-none-any` wheel. A source correction requires a new version and tag.
3. Prepare a stable GitHub Release in the GitHub UI using the existing tag. Development and prerelease tags are for candidates only. Check the target, prerelease setting, Latest selection and the [release notes](README.md#writing-and-maintenance) in source and rendered form.

## Publish and verify

Publish the Release when ready for PyPI. The Release becomes public first and includes GitHub source archives. Python distributions belong on PyPI.

Publish PyPI checks the event, Release, version, tag commit and `main` ancestry. The tagged commit may precede the current tip. Package Build rebuilds the sdist and wheel from the tag. The publisher takes only that run's qualified artifact and needs no checkout, repository writes or long-lived upload token.

1. Compare both PyPI files with the formal artifact by name, size and SHA-256. Require exactly one wheel and one sdist.
2. Verify each file separately. Use its exact `files.pythonhosted.org` URL in the command below.

   ```bash
   uvx pypi-attestations verify pypi \
     --repository https://github.com/jimlee2048/comfyui-docker-helper \
     '<PyPI file URL>'
   ```

3. Check PyPI provenance for the expected repository, workflow and environment. Confirm the public Release is stable, immutable and Latest as intended.
4. Install the exact version from PyPI in a clean environment. Verify `cdh --version` and `cdh --help`.

## Recover a failure

Stop on missing or inconsistent evidence. Inspect public state before retrying. Reruns use the workflow in the tag. Changes on `main` cannot repair a tagged workflow.

| Observed state | Action |
| --- | --- |
| Candidate failed | Withhold the Release. Fix the source and use a new version and tag. |
| Formal build failed before upload | Rerun the full workflow only for a transient failure with trusted tagged source and workflow. Otherwise release a higher version. |
| PyPI empty, formal artifact available | Rerun only the failed PyPI job. |
| PyPI empty, seven-day artifact expired | Within GitHub's 30-day window rerun the full workflow for a new attempt and artifact. After that, issue a higher version. |
| Partial, unexpected, mismatched or incorrectly attested files | Treat the version as consumed. Preserve evidence, yank as appropriate and issue a higher version. |
| Publisher failed but both public files and attestations match | Preserve the failed run and finish manual verification. Publication is complete. |
| Incorrect protected tag or Release asset | Assess manually and normally issue a higher version. For a notes-only edit, verify public status, stability, Latest, immutability, target and unchanged assets afterward. |

Never promote a candidate, mix runs, bypass checks with `skip-existing`, overwrite files, add a token publisher or automate changes to protected objects. Handle suspected compromise privately. Keep credentials, exploit details and unverified allegations out of public issues.
