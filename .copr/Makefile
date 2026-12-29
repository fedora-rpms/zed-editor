SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
.ONESHELL:

root := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/..)
outdir ?= $(CURDIR)

.PHONY: srpm
srpm:
	specfile="$(or $(strip $(spec)),$(root)/zed-editor.spec)"
	if [[ -d "$$specfile" ]]; then specfile="$$specfile/zed-editor.spec"; fi
	specfile=$$(realpath -e -- "$$specfile")
	mkdir -p -- "$(outdir)"
	output=$$(realpath -e -- "$(outdir)")

	for tool in rpmbuild rpmspec curl git cargo rustc python3 gzip tar zstd ar unzip; do
	    if ! command -v "$$tool" >/dev/null; then
	        dnf -y install rpm-build /usr/bin/curl git-core cargo rust python3 gzip tar zstd binutils unzip
	        break
	    fi
	done

	work=$$(mktemp -d)
	trap 'rm -rf -- "$$work"' EXIT
	cd "$$work"
	rpmspec -P "$$specfile" > expanded.spec
	src=$$(awk '/^Source0:/ {print $$2}' expanded.spec)
	deps=$$(awk '/^Source1:/ {print $$2}' expanded.spec)
	rtc=$$(awk '/^Source2:/ {print $$2}' expanded.spec)
	glue=$$(awk '/^Source3:/ {print $$2}' expanded.spec)
	tag=$${rtc%-linux-x64-release.tar.zst}
	sdk="https://github.com/zed-industries/livekit-rust-sdks/releases/download/$$tag/webrtc-linux-x64-release.zip#/$$tag-linux-x64-release.zip"
	for url in "$$src" "$$sdk" "$$glue"; do
	    curl -fsSL --retry 5 --connect-timeout 30 -o "$${url##*/}" "$${url%%#*}"
	done
	sha256sum --strict -c "$(root)/.copr/sources.sha256"
	cp "$(root)/zed-editor-fedora.patch" .
	pack_sources() {
	    tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner \
	        --mode='u+rwX,go+rX,go-w' -cf - "$$1" \
	        | zstd -q -T2 -6 -o "$$work/$$2"
	}
	unzip -q "$${sdk##*/}" -x '*/include/build/linux/*-sysroot/*' \
	    '*/third_party/ffmpeg/*' '*/third_party/openh264/*'
	python3 "$(root)/.copr/prepare-webrtc.py"
	pack_sources linux-x64-release "$$rtc"
	rm -rf -- linux-x64-release "$${sdk##*/}"

	mkdir upstream
	tar -xzf "$${src##*/}" --strip-components=1 -C upstream
	cd upstream
	export CARGO_NET_GIT_FETCH_WITH_CLI=true CARGO_NET_RETRY=5
	cargo vendor --locked --versioned-dirs vendor/registry > vendor-config.toml
	python3 "$(root)/.copr/prepare-vendor.py"
	pack_sources vendor "$$deps"

	cd "$$work"
	rpmbuild -bs --nodeps --define "_topdir $$work" --define "_sourcedir $$work" \
	    --define "_srcrpmdir $$work/SRPMS" "$$specfile"
	mv -- SRPMS/*.src.rpm "$$output/"
