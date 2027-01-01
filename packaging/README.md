# Releases and Homebrew

The public source and release host is [roniel-rhack/rondo-blood](https://github.com/roniel-rhack/rondo-blood). The public formula belongs in [roniel-rhack/homebrew-tap](https://github.com/roniel-rhack/homebrew-tap) alongside the Go formula. The executable is named `rondo-blood` so the two packages can coexist.

## Before the first release

1. Push the reviewed source to `main` when ready. Allow the pinned GitHub Actions and check both CI jobs. The Go comparison uses a separate checkout at a fixed commit. The local benchmark is optional and runs automatically on manual CI dispatch.
2. For tap automation, copy `packaging/homebrew/update-rondo-blood.yml` to `.github/workflows/update-rondo-blood.yml` in the tap. Copy `packaging/homebrew/render.py` and `packaging/homebrew/rondo-blood.rb.in` into the same relative paths in the tap. Review and merge them on its default branch. The updater uses the tap's own GitHub Actions token and requires permission to write to the default branch. If the branch requires reviews, use the manual formula PR below.
3. Automatic notification is optional. It runs only when the source repository has access to a `HOMEBREW_TAP_TOKEN` secret authorized to dispatch to the tap. Secrets from the Go repository are not inherited. Without it, run **Update rondo-blood formula** manually in the tap with the version. Neither the manual workflow nor the formula PR needs a cross-repository secret.

## Publish a version

1. Set `version` in `package.blood` and merge the reviewed change. Push the corresponding stable tag (for example `v0.1.0`) only after approval. The release reuses CI and publishes the exact tested archives, `checksums.txt` and `rondo-blood.rb` to GitHub Releases. Only the publication job has write permission in this repository.
2. The optional `rondo-blood-release` dispatch is distinct from the Go release event. The tap checks the two archive digests against the manifest and renders its own formula from the trusted template. Keep both copies of the template and renderer in sync.
3. Alternatively, verify the release checksums, review the generated `rondo-blood.rb` and submit it to the tap as `Formula/rondo-blood.rb` through a pull request. This also works without installing the tap automation.
4. Once the formula is on the tap's default branch, verify the first installation on each supported platform.

```sh
brew tap roniel-rhack/tap
brew update
brew install roniel-rhack/tap/rondo-blood
brew test roniel-rhack/tap/rondo-blood
rondo-blood --help
```

## Build targets

The pinned Blood setup action supports macOS ARM64 and Linux x86-64. The runners need SQLite development libraries and Clang. macOS requires version 15 or later. Linux builds use Ubuntu 24.04 and dynamically link SQLite and glibc. Intel Macs and Linux ARM64 do not have release archives.

To check a release locally, use Python 3.12+ and the pinned Blood toolchain under `~/.blood/toolchains`. Choose the target that matches the host.

```sh
blood pkg fetch
git diff --exit-code HEAD -- package.blood package.lock
blood pkg fetch --frozen
export BLOOD_OFFLINE=1
make test
BLOOD_CPU=generic make terminal compatibility
python3 packaging/archive.py darwin-arm64
```

The packaging script archives the executable and license notices only. It clears archive owner metadata and runs the extracted binary with a disposable home directory. Render the formula only with the checksums from both platforms.

```sh
python3 packaging/homebrew/render.py v0.1.0 dist/checksums.txt > dist/rondo-blood.rb
ruby -c dist/rondo-blood.rb
```
