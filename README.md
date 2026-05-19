# OpenFoundersDB Data

A curated, versioned, CC-BY-4.0 dataset of real founder case studies, problem signals, failure post-mortems, and codified frameworks — designed to power the [OpenFoundersDB](https://github.com/mmmarxdr/openfoundersdb-runtime) MCP toolkit.

## What this repo is

`openfoundersdb-data` is the **hub repository**: it holds schemas, seed data, and the contribution pipeline. Consumers (the `ofdb` CLI and MCP server) pull versioned releases from here via `ofdb update`.

See [`openfoundersdb-architecture.md`](https://github.com/mmmarxdr/openfoundersdb-data/blob/main/openfoundersdb-architecture.md) for the full system design.

## Status

![CI](https://github.com/mmmarxdr/openfoundersdb-data/actions/workflows/validate.yml/badge.svg)

Phase 0 — Foundations in progress. Schemas and contribution pipeline are being established. Seed data arrives in subsequent PRs.

## Quick start for contributors

1. Fork this repo.
2. Read [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`docs/CONTRIBUTING-CASE-STUDY.md`](docs/CONTRIBUTING-CASE-STUDY.md).
3. Add or edit a file under `data/case_studies/{commercial,opensource,hybrid}/`.
4. Sign your commits: `git commit -s -m "feat: add <company> case study"`.
5. Open a PR — CI validates schema, source URLs, DCO trailer, and ownership checkbox automatically.

## Licenses

- **Data** (`data/`): [CC-BY-4.0](LICENSE)
- **Code and schemas** (`scripts/`, `schemas/`): [Apache-2.0](LICENSE-CODE)
