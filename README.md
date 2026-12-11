# dml-mp3tagger
Processes the podcasts downloaded by greg.
    - Files are rejected if they are not valid mp3 files.

    - If files are rejected, run them through ffmpeg to see if they are fixed.
    - Modify metdadata id3 tags using mutagen
        - Strip out characters which cause problems in the title
        - Change the album name to match the folder it's in
        - Mark it as a podcast
    - Saves the result in the mp3 folder.
    - Saves the original file in the backup folder where it's held for X days.

## Installation
    - Install from my pypi library on fury.io

## Usage

usage: mp3tagger [-h] [-V] [-v] [-r] [-c CONFIG_FILE]

Re-tag mp3 to match what we need in Apple Music

options:
  -h, --help            show this help message and exit

  -V, --version         Print the version number

  -v, --verbose         Verbose output

  -r, --remove-source_file

            Remove the source file after processing

  -c CONFIG_FILE, --config_file CONFIG_FILE

                        Configuration file to use


## Local development

Install uv and GNU Make, then run:

```sh
git init -b main
make sync
make hooks
make check
```

Use `nix develop` to get the Nix-pinned Python, uv, GNU Make, and FFmpeg. The shell puts `ffmpeg` on your `PATH`. You can check it with `nix develop -c ffmpeg -version`. Run `git add .` before using the flake so Nix sees the generated files, including `uv.lock`. Run `nix flake lock` and commit both lockfiles. If you use direnv, run `direnv allow` to enter this shell and sync the project's `.venv` when `uv.lock` or `pyproject.toml` changes.

In PyCharm, select `.venv/bin/python` as the project's interpreter. Run `make sync` after pulling dependency changes. It creates `uv.lock` on first use and then requires the existing lockfile to be current. Use `uv add PACKAGE` to change dependencies and commit `pyproject.toml` and `uv.lock` together.

Run `make help` for the local targets, `make build` to build a wheel and source distribution, and `uv sync --locked --group docs` to install the documentation tools.

## Releases

Create a GitHub repository with Actions enabled, set it as the `origin` remote, and push the initial commit on `main`, including `uv.lock` and `flake.lock`. Run `make release` from a clean `main` branch that matches `origin/main`.

The target runs `make check`, bumps the version, refreshes `uv.lock`, and pushes the release commit and its annotated tag together. New projects start at `0.0.0`. The first release starts at build number `1000` and uses the current year and month, for example `2026.12.1000`. The build number increments across releases.

The tag starts the **Release Nix package** workflow in GitHub Actions. It runs the checks, builds the uv2nix package, and verifies the installed CLI's version on Apple Silicon macOS and x86-64 Linux. Edit the runner matrix in `.github/workflows/release.yml` to match your deployment platforms. The workflow publishes a GitHub release after the builds pass. To publish prebuilt Nix outputs to Cachix, set the repository variable `CACHIX_CACHE` and secret `CACHIX_AUTH_TOKEN`.

Run `nix build` and `./result/bin/mp3tagger --version` to check the installable CLI locally. On a target machine, install the tagged release with `nix profile install github:OWNER/dml-mp3tagger/TAG`. If you publish to Cachix, configure that cache on the target machine with `cachix use CACHE_NAME` before installing.

The Nix package includes FFmpeg as a runtime dependency. The `mp3tagger` executable adds the Nix-provided FFmpeg to its own `PATH`, so it can find `ffmpeg` outside the development shell.

When changing Python versions, update `pythonVersion` in `flake.nix` and both `requires-python` and Ruff's `target-version` in `pyproject.toml`. Run `uv sync` to refresh the environment and lockfile.
