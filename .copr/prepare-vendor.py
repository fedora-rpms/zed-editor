"""Prepare Zed's locked sources for the offline x86_64 RPM build."""

from collections import defaultdict
import json
from pathlib import Path
import subprocess
import tomllib

vendor = Path("vendor")
registry = vendor / "registry"
packages = tomllib.loads(Path("Cargo.lock").read_text())["package"]


def split_sources():
    # Cargo scans the whole directory once per source. Scanning 1,596 crates
    # for each Git fork exhausts memory even when running just cargo tree.
    config = tomllib.loads(Path("vendor-config.toml").read_text())["source"]
    for package in packages:
        source = package.get("source", "")
        if not source.startswith("git+"):
            continue
        key, commit = source.rsplit("#", 1)
        directory = vendor / commit
        directory.mkdir(exist_ok=True)
        crate = registry / f"{package['name']}-{package['version']}"
        crate.rename(directory / crate.name)
        replacement = f"vendor-{commit}"
        config[key]["replace-with"] = replacement
        config[replacement] = {"directory": str(directory)}

    with (vendor / "config.toml").open("w") as out:
        for name, options in config.items():
            print(f"[source.{json.dumps(name)}]", file=out)
            for key, value in options.items():
                print(f"{key} = {json.dumps(value)}", file=out)
            print(file=out)


def remove_native_sources(name, *patterns):
    # Retain the bindings, license files and all checksums for retained files.
    crate, = registry.glob(f"{name}-[0-9]*")
    checksum = crate / ".cargo-checksum.json"
    data = json.loads(checksum.read_text())
    for pattern in patterns:
        files = [p for p in crate.glob(pattern) if p.is_file()]
        if not files:
            raise ValueError(f"{crate}: missing {pattern}")
        for path in files:
            del data["files"][str(path.relative_to(crate))]
            path.unlink()
    checksum.write_text(json.dumps(data, sort_keys=True))


def notices():
    # cargo-about's upstream wrapper installs tools from the network. Generate
    # the notice file from the actual Linux dependency tree and local sources.
    with Path(".cargo/config.toml").open("a") as out:
        print((vendor / "config.toml").read_text(), file=out)
    tree = subprocess.check_output([
        "cargo", "tree", "--frozen", "--target", "x86_64-unknown-linux-gnu",
        "-p", "zed", "-p", "cli", "--edges", "no-build,no-dev,no-proc-macro",
        "--prefix", "none", "--format", "{p}|{l}",
    ], text=True)
    crates = {p.name: p for p in vendor.glob("*/*") if p.is_dir()}
    texts = defaultdict(list)
    with (vendor / "licenses.md").open("w") as out:
        for path in ("assets/themes/LICENSES", "assets/icons/LICENSES"):
            print(Path(path).read_text(), file=out)
        print("# Rust dependencies\n", file=out)
        for line in sorted(set(tree.splitlines())):
            if not line or " (/" in line or line.endswith(" (*)"):
                continue
            package, license_id = line.split("|")
            name, version, *_ = package.split()
            crate = crates[f"{name}-{version.removeprefix('v')}"]
            print(f"- {package}: {license_id}", file=out)
            for path in sorted(crate.iterdir()):
                if path.is_file() and path.name.upper().startswith(("LICENSE", "NOTICE", "COPYING")):
                    body = path.read_text(errors="replace").strip()
                    if body:
                        texts[body].append(crate.name)
        for body, names in texts.items():
            print(f"\n## {', '.join(names)}\n\n```\n{body}\n```", file=out)


split_sources()
remove_native_sources("libsqlite3-sys", "sqlite3/sqlite3.c", "sqlcipher/sqlite3.c")
remove_native_sources("zstd-sys", "zstd/lib/**/*.c")
remove_native_sources("freetype-sys", "freetype2/src/**/*.c")
notices()
