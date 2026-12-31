# Changelog

All notable changes to `template_methods_paper` are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- Hydration now refreshes the sections used by the standalone renderer.
  Validation flags stale sections and broken local links.
- Aligned source citation metadata with the package version and corrected
  the project name in the release notes. Historical deposits are unchanged.
- Point the vendored Docker Compose build at the repository root so the
  Dockerfile dependency COPY inputs resolve.

## [2.0.0] - 2026-12-26

### Added

- Docxology public-repository standard surfaces: `docs/`, `docs/manuscript/`,
  `docs/api/`, `docs/guides/`, verification notes, citation metadata, tests/CI
  baseline, and version alignment.
