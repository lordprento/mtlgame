# mtlgame

## Cursor Cloud specific instructions

### Current repository state

As of this writing, this repository is an empty project skeleton. The only
tracked content is `README.md` (a single title line). There is:

- No application/source code
- No dependency manifest (no `package.json`, `requirements.txt`, `go.mod`,
  `Cargo.toml`, etc.)
- No build config, `Dockerfile`, `docker-compose.yml`, or `Makefile`
- No tests, linters, or CI configuration

Because of this, there is currently nothing to install, build, run, or test.
The environment update script is intentionally a no-op until real project files
are added.

### Available baseline toolchain (preinstalled on the VM)

These interpreters/runtimes are already available, so once code is added you can
generally use them without extra installation:

- Node.js `v22`, npm `v10`, pnpm `v10`
- Python `3.12`
- Go `1.22`
- Rust/Cargo `1.83`

### When real code is added

Once a dependency manifest and source code exist, update the environment:

- Pick the package manager matching the lockfile (e.g. `pnpm-lock.yaml` -> pnpm,
  `package-lock.json` -> npm, `requirements.txt`/`pyproject.toml` -> pip/uv).
- Add the install step to the cloud environment update script.
- Document how to lint, test, build, and run the app(s) in this section.
