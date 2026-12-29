# Zed for Fedora

RPM packaging for [Zed](https://zed.dev) on Fedora 44, 45 and Rawhide (x86_64).
The [v1.34.0 tag](https://github.com/zed-industries/zed/tree/v1.34.0) selects
the stable channel. [The change from v1.34.0-pre](https://github.com/zed-industries/zed/compare/v1.34.0-pre...v1.34.0)
is confined to `crates/zed/RELEASE_CHANNEL`.

Run `zeditor .` to open a project or launch **Zed** from the desktop.
The CLI is installed as `/usr/bin/zeditor` to avoid a name collision with
the OpenZFS event daemon. The GUI lives in `/usr/libexec/zed-editor`.
Updates are managed by DNF.

## Copr SCM settings

| Field | Value |
| --- | --- |
| Source type | SCM |
| Clone URL | `https://github.com/fedora-rpms/zed-editor.git` |
| Branch | `main` |
| Subdirectory | Repository root (leave empty) |
| Spec file | `zed-editor.spec` |
| Source build method | `make srpm` |
| Build network | Off |

The [Copr SCM builder](https://docs.copr.fedorainfracloud.org/user_documentation.html#build-source-types)
runs [the Makefile](.copr/Makefile) with network access during source preparation.
No additional RPM repositories are required.

## Local source build

On Fedora with current updates, install the source preparation tools and run
the following commands from the repository root. Allow several GiB for the
Cargo cache, temporary files and RPM sources.

```sh
sudo dnf install make rpm-build /usr/bin/curl git-core cargo rust python3 gzip tar zstd binutils unzip
make -f .copr/Makefile srpm spec=zed-editor.spec outdir="$PWD/srpms"
```

To test an SRPM locally in a configured Mock environment, use e.g.
`mock -r fedora-45-x86_64 --rebuild srpms/zed-editor-*.src.rpm`.

## Dependencies

- Fedora supplies the compiler toolchain, SQLite, FreeType, zstd, GLib,
  graphics and audio libraries, Git, Node.js and npm.
- The Makefile checks the upstream archives against [SHA-256 digests](.copr/sources.sha256).
  Cargo vendors the locked crates and Git revisions into the SRPM. Separate
  directories per Git revision keep Cargo's memory usage down. The binary
  build uses `cargo build --frozen` for the editor and CLI.
- LiveKit needs the [Zed fork's pinned WebRTC SDK](https://github.com/zed-industries/livekit-rust-sdks/releases/tag/webrtc-0001d84-4).
  This is a **prebuilt static library** for Linux x86_64. The Makefile drops
  Debian sysroots, bundled FFmpeg and OpenH264 before creating the SRPM.
  The spec recompiles the WebRTC codec interface from the matching upstream
  revision with software H.264 disabled. VP8, VP9 and AV1 remain available.
  `LK_CUSTOM_WEBRTC` directs the Rust bindings to the prepared SDK.

## Updating

1. Verify the stable Git tag, SHA, date and release channel. Update the spec
   and check that the patch still applies.
2. Check the LiveKit revision in `Cargo.lock`, its `webrtc-sys-build` tag
   and the matching WebRTC commit. Review the SDK object groups on changes.
3. Refresh the upstream checksums, review bundled dependencies and licenses,
   and test the resulting SRPM in each Fedora target.
