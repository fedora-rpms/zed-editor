"""Drop bundled software H.264 and FFmpeg before creating the SRPM."""

from collections import Counter, defaultdict
from pathlib import Path
import subprocess


sdk = Path("linux-x64-release")
archive = sdk / "lib/libwebrtc.a"
ninja = (sdk / "webrtc.ninja").read_text().splitlines()
inputs, = (line for line in ninja if line.startswith("build obj/libwebrtc.a:"))
members = subprocess.check_output(["ar", "t", archive], text=True).splitlines()

# LiveKit's build_linux.sh archives objects by directory, stripping paths.
# Use the Ninja input list to identify each complete group, including any
# repeated basenames. Fail on missing or ambiguous groups after SDK updates.
remove = set()
for target in ("third_party/ffmpeg", "third_party/openh264", "modules/video_coding/webrtc_h264"):
    names = Counter(Path(p).name for p in inputs.split()
                    if p.startswith(f"obj/{target}/") and p.endswith(".o"))
    size = names.total()
    start, = (i for i, member in enumerate(members)
              if member in names and Counter(members[i:i + size]) == names)
    print(f"Removing {size} objects from {target}")
    remove.update(range(start, start + size))

# Delete the highest occurrence of a name first. Deleting e.g. every
# parser.o would also remove unrelated objects needed by WebRTC.
counts = Counter()
batches = defaultdict(list)
for i, member in enumerate(members):
    counts[member] += 1
    if i in remove:
        batches[counts[member]].append(member)
for number in sorted(batches, reverse=True):
    subprocess.run(["ar", "dN", str(number), archive, *batches[number]], check=True)
remaining = subprocess.check_output(["ar", "t", archive], text=True).splitlines()
if remaining != [name for i, name in enumerate(members) if i not in remove]:
    raise ValueError("Unexpected archive contents after removing codecs")

# webrtc-sys-build reads preprocessor definitions from both files.
for path in (sdk / "webrtc.ninja", sdk / "desktop_capture.ninja"):
    path.write_text(path.read_text().replace(" -DWEBRTC_USE_H264", ""))
