# OpenFooty Agent Actions

Public, secret-free GitHub Actions shared by the OpenFooty projects.

## Actions

- `validate-handoff`: fail-closed validation of the exact repository, pull request, commit SHA, and changed-file snapshot.
- `repository-recon`: safe, read-only repository inventory before an agent claims work. Produces a SHA-256 scan ID and uploads the JSON report as an artifact.

## Security boundary

This repository contains no model/provider credentials, internal prompts, agent orchestration, or private control-plane code. Provider routing and task scheduling remain in the private `OpenFooty-Autonomous-Agents` repository.

Both actions require the consuming workflow to check out the target repository first. Pin action references to a full immutable commit SHA. The reconnaissance action never executes target-repository code and excludes secret-like paths and generated/dependency directories.

## Approved handoff scope

The handoff validator currently permits only:

- `OpenFooty-Data-Engine/football-prediction-app`
- `OpenFooty-Data-Engine/OpenFooty-Data-Engine`

Changes to this allowlist require an explicit maintainer decision.
