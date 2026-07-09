import argparse
import struct


def parse_args():
    parser = argparse.ArgumentParser(
        prog="wavcue",
        description="Embed Audacity labels into a WAV file as RIFF cue points."
    )

    parser.add_argument(
        "input",
        metavar="INPUT.wav",
        help="Input PCM WAV file"
    )

    parser.add_argument(
        "labels",
        metavar="LABELS.txt",
        help="Audacity Labels.txt file"
    )

    parser.add_argument(
        "-o",
        "--output",
        default="output.wav",
        metavar="OUTPUT.wav",
        help="Output WAV filename (default: %(default)s)"
    )

    return parser.parse_args()


args = parse_args()

INPUT_WAV = args.input
LABELS_TXT = args.labels
OUTPUT_WAV = args.output


# ---------------------------------------------------------

def read_labels():
    labels = []

    with open(LABELS_TXT, "r", encoding="utf8") as f:
        for line in f:
            if not line.strip():
                continue

            cols = line.rstrip().split("\t")

            t = float(cols[0])

            if len(cols) >= 3 and cols[2]:
                name = cols[2]
            else:
                name = f"Marker{len(labels)+1}"

            labels.append((t, name))

    return labels


labels = read_labels()


# ---------------------------------------------------------

with open(INPUT_WAV, "rb") as f:
    riff = f.read()

if riff[:4] != b"RIFF":
    raise RuntimeError("Not a RIFF WAV")

if riff[8:12] != b"WAVE":
    raise RuntimeError("Not a WAVE file")

chunks = []

offset = 12

sample_rate = None
bits = None
channels = None
data_chunk = None

while offset < len(riff):

    cid = riff[offset:offset+4]
    size = struct.unpack("<I", riff[offset+4:offset+8])[0]

    data = riff[offset+8:offset+8+size]

    chunks.append((cid, data))

    if cid == b"fmt ":
        fmt = struct.unpack("<HHIIHH", data[:16])

        channels = fmt[1]
        sample_rate = fmt[2]
        bits = fmt[5]

    if cid == b"data":
        data_chunk = data

    offset += 8 + size + (size & 1)


# ---------------------------------------------------------
# Build cue chunk
# ---------------------------------------------------------

cue_entries = b""

for idx, (t, _) in enumerate(labels, start=1):

    sample = int(t * sample_rate)

    cue_entries += struct.pack(
        "<II4sIII",
        idx,          # cue id
        sample,       # play-order position (Unreal reads this field)
        b"data",
        0,
        0,
        sample        # sample offset within block
    )

cue_data = struct.pack("<I", len(labels)) + cue_entries

cue_chunk = (
    b"cue " +
    struct.pack("<I", len(cue_data)) +
    cue_data
)

if len(cue_data) & 1:
    cue_chunk += b"\x00"


# ---------------------------------------------------------
# Build LIST/adtl
# ---------------------------------------------------------

adtl = b"adtl"

for idx, (_, label) in enumerate(labels, start=1):

    txt = label.encode("ascii") + b"\x00"

    size = 4 + len(txt)

    labl = (
        b"labl" +
        struct.pack("<I", size) +
        struct.pack("<I", idx) +
        txt
    )

    if size & 1:
        labl += b"\x00"

    adtl += labl

list_chunk = (
    b"LIST" +
    struct.pack("<I", len(adtl)) +
    adtl
)

if len(adtl) & 1:
    list_chunk += b"\x00"


# ---------------------------------------------------------
# Write new wav
# ---------------------------------------------------------

with open(OUTPUT_WAV, "wb") as out:

    out.write(b"RIFF")
    out.write(b"\x00\x00\x00\x00")
    out.write(b"WAVE")

    inserted = False

    for cid, data in chunks:

        if cid == b"data" and not inserted:

            out.write(cue_chunk)
            out.write(list_chunk)

            inserted = True

        out.write(cid)
        out.write(struct.pack("<I", len(data)))
        out.write(data)

        if len(data) & 1:
            out.write(b"\x00")

    file_size = out.tell()

    out.seek(4)
    out.write(struct.pack("<I", file_size - 8))

print("Done!")
print(f"Wrote {len(labels)} cue points.")