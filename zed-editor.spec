%global commit 26894dd00047bf8ee8eeed0bfb555ea347054986
%global tag_date 2026-12-23
%global webrtc_tag 0001d84-4
%global webrtc_commit 0001d84a16a3502e45b86a065253df4c511026ae
%global appid dev.zed.Zed
%global toolchain clang
# Bound peak memory in the large Rust workspace. Native archives are linked
# by rustc, outside the distribution's C/C++ LTO pipeline.
%global rustflags_debuginfo 1
%global rustflags_codegen_units 16
%global _lto_cflags %{nil}

Name:           zed-editor
Version:        1.34.0
Release:        1%{?dist}
Summary:        Collaborative code editor with GPU-accelerated rendering
# Zed and CLI, linked crates (MIT or Apache where available), fonts, LMDB
# and WebRTC. See licenses.md and LICENSE-WebRTC.md for individual notices.
License:        GPL-3.0-or-later AND Apache-2.0 AND (Apache-2.0 WITH LLVM-exception) AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND bzip2-1.0.6 AND CC0-1.0 AND CDLA-Permissive-2.0 AND IJG AND ISC AND MIT AND MIT-0 AND MPL-2.0 AND OFL-1.1 AND OLDAP-2.8 AND Unicode-3.0 AND Zlib
URL:            https://zed.dev
Source0:        https://github.com/zed-industries/zed/archive/v%{version}/zed-%{version}.tar.gz
# Produced from the tagged Cargo.lock by .copr/Makefile.
Source1:        zed-%{version}-vendor.tar.zst
# Zed's pinned LiveKit SDK with FFmpeg, OpenH264 and sysroots removed
# by .copr/prepare-webrtc.py. Rebuild the codec interface from the same commit.
Source2:        webrtc-%{webrtc_tag}-linux-x64-release.tar.zst
Source3:        https://raw.githubusercontent.com/livekit/libwebrtc/%{webrtc_commit}/modules/video_coding/codecs/h264/h264.cc#/webrtc-%{webrtc_commit}-h264.cc
# Downstream paths, system Node.js and no system-directory RUNPATH.
Patch0:         zed-editor-fedora.patch

# Source2 is specific to x86_64 Linux.
ExclusiveArch:  x86_64
BuildRequires:  cargo >= 1.100
BuildRequires:  cargo-rpm-macros >= 28
BuildRequires:  rust >= 1.100
BuildRequires:  binutils
BuildRequires:  clang
BuildRequires:  cmake
BuildRequires:  gcc-c++
BuildRequires:  git-core
BuildRequires:  libedit
BuildRequires:  lld
BuildRequires:  make
BuildRequires:  perl-interpreter
BuildRequires:  pkgconf-pkg-config
BuildRequires:  protobuf-compiler
BuildRequires:  python3
BuildRequires:  zstd
BuildRequires:  desktop-file-utils
BuildRequires:  gettext-envsubst
BuildRequires:  appstream
BuildRequires:  pkgconfig(alsa)
BuildRequires:  pkgconfig(egl)
BuildRequires:  pkgconfig(fontconfig)
BuildRequires:  pkgconfig(freetype2) >= 24.3.18
BuildRequires:  pkgconfig(gio-2.0)
BuildRequires:  pkgconfig(glib-2.0)
BuildRequires:  pkgconfig(gobject-2.0)
BuildRequires:  pkgconfig(libva)
BuildRequires:  pkgconfig(libva-drm)
BuildRequires:  pkgconfig(libzstd)
BuildRequires:  pkgconfig(protobuf)
BuildRequires:  pkgconfig(sqlite3)
BuildRequires:  pkgconfig(wayland-client)
BuildRequires:  pkgconfig(wayland-cursor)
BuildRequires:  pkgconfig(x11-xcb)
BuildRequires:  pkgconfig(xcb-xkb)
BuildRequires:  pkgconfig(xkbcommon)
BuildRequires:  pkgconfig(xkbcommon-x11)

# Cargo's automatic Provides cover the crates. These native components are
# statically linked by webrtc-sys, lmdb-master-sys and aws-lc-sys.
Provides:       bundled(livekit-libwebrtc) = 0001d84.4
Provides:       bundled(lmdb) = 0.9.70
Provides:       bundled(aws-lc) = 5.12.0
Requires:       bubblewrap
Requires:       git-core
Requires:       nodejs >= 22
Requires:       npm
# Libraries opened at runtime rather than through ELF DT_NEEDED.
Requires:       vulkan-loader%{?_isa}
Requires:       libwayland-client%{?_isa}
Requires:       libwayland-cursor%{?_isa}
Requires:       libX11-xcb%{?_isa}
Requires:       libxkbcommon-x11%{?_isa}
Recommends:     libva%{?_isa}
Recommends:     mesa-vulkan-drivers%{?_isa}
Recommends:     xdg-desktop-portal

%description
Zed is a graphical code editor with integrated terminals, language server
support, Git tools and real-time collaboration. Run zeditor to open files
and projects from a shell.

%prep
%autosetup -n zed-%{version} -a1 -p1
%{__rpmuncompress} -x %{SOURCE2}
test "$(cat crates/zed/RELEASE_CHANNEL)" = stable
grep -Fqx 'version = "%{version}"' crates/zed/Cargo.toml
grep -Fq 'WEBRTC_TAG: &str = "webrtc-%{webrtc_tag}"' vendor/*/webrtc-sys-build-*/src/lib.rs
test -s linux-x64-release/lib/libwebrtc.a
test -s linux-x64-release/webrtc.ninja
test -s linux-x64-release/desktop_capture.ninja
if grep -F -- '-DWEBRTC_USE_H264' linux-x64-release/*.ninja; then exit 1; fi

# Keep the lockfile. The default Fedora registry replacement alone would
# leave Cargo trying to fetch each of the pinned Git dependencies.
%cargo_prep -N
cat vendor/config.toml >> .cargo/config.toml
sed -i 's/^verbose = true$/verbose = false/' .cargo/config.toml
cp vendor/licenses.md assets/licenses.md
cp linux-x64-release/LICENSE.md LICENSE-WebRTC.md
cp assets/fonts/ibm-plex-sans/license.txt OFL-IBMPlexSans.txt
cp assets/fonts/lilex/OFL.txt OFL-Lilex.txt
cat vendor/registry/lmdb-master-sys-*/lmdb/libraries/liblmdb/COPYRIGHT \
    vendor/registry/lmdb-master-sys-*/lmdb/libraries/liblmdb/LICENSE > LICENSE-LMDB

%build
%constrain_build -m 2600 -c 6
export RELEASE_CHANNEL=stable RELEASE_VERSION=%{version}
export ZED_COMMIT_SHA=%{commit} ZED_BUNDLE_TYPE=rpm
export ZED_UPDATE_EXPLANATION="Update Zed with dnf upgrade %{name}."
export LK_CUSTOM_WEBRTC="$PWD/linux-x64-release"
export LIBSQLITE3_SYS_USE_PKG_CONFIG=1 ZSTD_SYS_USE_PKG_CONFIG=1
export PROTOC=%{_bindir}/protoc PROTOC_INCLUDE=%{_includedir}
export CC=clang CXX=clang++
# Provide WebRTC's standard implementation for rtc_use_h264=false.
# Keep the LiveKit API and the VP8, VP9 and AV1 codecs.
inc="$LK_CUSTOM_WEBRTC/include"
gen="$inc/out-x64-release/gen"
$CXX $CXXFLAGS -std=c++20 -fPIC -DNDEBUG -DWEBRTC_POSIX -DWEBRTC_LINUX \
    -I"$inc" -I"$inc/third_party/abseil-cpp" -I"$inc/third_party/libyuv/include" \
    -I"$inc/third_party/perfetto/include" -I"$gen" -I"$gen/third_party/perfetto" \
    -I"$gen/third_party/perfetto/build_config" -c %{SOURCE3} -o h264.o
ar rcs "$LK_CUSTOM_WEBRTC/lib/libwebrtc.a" h264.o
# Use the Fedora GLib headers for the C++ bindings.
export CXXFLAGS="$CXXFLAGS $(pkg-config --cflags gio-2.0 glib-2.0 gobject-2.0)"
# Fedora's RUSTFLAGS override the target flags in upstream .cargo/config.toml.
export RUSTFLAGS="%{build_rustflags} --cfg tokio_unstable -Csymbol-mangling-version=v0 -Clinker=clang -Clink-arg=-fuse-ld=lld"
export CARGO_HOME="$PWD/.cargo" CARGO_NET_OFFLINE=true CARGO_PROFILE_RPM_LTO=off
%{cargo_vendor_manifest}
cargo build --frozen --profile rpm %{?_smp_mflags} -p zed -p cli --bin zed --bin cli

%install
install -Dm755 target/rpm/zed %{buildroot}%{_libexecdir}/zed-editor
install -Dm755 target/rpm/cli %{buildroot}%{_bindir}/zeditor

export APP_ID=%{appid} APP_ICON=%{appid} APP_NAME=Zed APP_CLI=zeditor
export APP_ARGS='%%U' DO_STARTUP_NOTIFY=true
export BRANDING_LIGHT='#99c1f1' BRANDING_DARK='#1a5fb4'
envsubst < crates/zed/resources/zed.desktop.in > %{appid}.desktop
# Keep a single main category to avoid duplicate entries in Plasma.
sed -i 's/^Categories=.*/Categories=Development;IDE;/' %{appid}.desktop
envsubst < crates/zed/resources/flatpak/zed.metainfo.xml.in > %{appid}.metainfo.xml
# Replace the Flatpak dummy release with the date of the stable Git tag.
sed -i -e 's/Apache-2.0 and GPL-3.0-or-later/Apache-2.0 AND GPL-3.0-or-later/' \
    -e 's|@release_info@|<release version="%{version}" date="%{tag_date}"/>|' \
    -e '/<release version="0.0.0"/,/<\/release>/d' %{appid}.metainfo.xml
install -Dm644 %{appid}.desktop %{buildroot}%{_datadir}/applications/%{appid}.desktop
install -Dm644 %{appid}.metainfo.xml %{buildroot}%{_metainfodir}/%{appid}.metainfo.xml
install -Dm644 crates/zed/resources/app-icon.png \
    %{buildroot}%{_datadir}/icons/hicolor/512x512/apps/%{appid}.png

# The generator gets the command name from current_exe(), so run the
# installed CLI with its final basename and the adjacent libexec layout.
for shell in bash elvish fish nushell zsh; do
    %{buildroot}%{_bindir}/zeditor --completions "$shell" > "zeditor.$shell"
    test -s "zeditor.$shell"
done
install -Dm644 zeditor.bash %{buildroot}%{bash_completions_dir}/zeditor
install -Dm644 zeditor.elvish %{buildroot}%{_datadir}/elvish/lib/zeditor.elv
install -Dm644 zeditor.fish %{buildroot}%{fish_completions_dir}/zeditor.fish
install -Dm644 zeditor.nushell %{buildroot}%{_datadir}/nushell/vendor/autoload/zeditor.nu
install -Dm644 zeditor.zsh %{buildroot}%{zsh_completions_dir}/_zeditor

%check
# Headless checks. The upstream GUI tests expect a running compositor and GPU.
desktop-file-validate %{buildroot}%{_datadir}/applications/%{appid}.desktop
appstreamcli validate --no-net %{buildroot}%{_metainfodir}/%{appid}.metainfo.xml
%{buildroot}%{_bindir}/zeditor --version > cli-version
grep -F 'Zed %{version}' cli-version
grep -F '%{_libexecdir}/zed-editor' cli-version
readelf -d %{buildroot}%{_libexecdir}/zed-editor > dynamic-section
grep 'NEEDED.*libsqlite3\.so' dynamic-section
grep 'NEEDED.*libzstd\.so' dynamic-section
if grep -E '\((RPATH|RUNPATH)\)' dynamic-section; then exit 1; fi

%files
%license LICENSE-APACHE LICENSE-GPL LICENSE-WebRTC.md LICENSE-LMDB
%license OFL-IBMPlexSans.txt OFL-Lilex.txt assets/licenses.md cargo-vendor.txt
%doc README.md
%{_bindir}/zeditor
%{_libexecdir}/zed-editor
%{_datadir}/applications/%{appid}.desktop
%{_metainfodir}/%{appid}.metainfo.xml
%{_datadir}/icons/hicolor/512x512/apps/%{appid}.png
%{bash_completions_dir}/zeditor
%dir %{_datadir}/elvish
%dir %{_datadir}/elvish/lib
%{_datadir}/elvish/lib/zeditor.elv
%dir %{_datadir}/fish
%dir %{fish_completions_dir}
%{fish_completions_dir}/zeditor.fish
%dir %{_datadir}/nushell
%dir %{_datadir}/nushell/vendor
%dir %{_datadir}/nushell/vendor/autoload
%{_datadir}/nushell/vendor/autoload/zeditor.nu
%dir %{_datadir}/zsh
%dir %{zsh_completions_dir}
%{zsh_completions_dir}/_zeditor

%changelog
* Tue Dec 29 2026 Vertigo.Red <vertigo-red@users.noreply.github.com> - 1.34.0-1
- Package Zed from the stable v1.34.0 tag for Fedora Copr.
