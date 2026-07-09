# wavcue

**wavcue** is a simple command-line tool that takes labels (markers) exported from Audacity and embeds them directly into a PCM WAV file as standard RIFF cue points. 

## Usage

```bash
python wavcue.py INPUT.wav LABELS.txt [OPTIONS]
```

### Arguments

* **`INPUT.wav`**: The path to your source PCM WAV file.
* **`LABELS.txt`**: The text file containing labels exported from Audacity.

### Options

* **`-o, --output OUTPUT.wav`**: The filename for the resulting WAV file. (Default: `output.wav`)
* **`-h, --help`**: Show the help message and exit.

## Example

Take `podcast.wav` and embed the markers from `markers.txt`, saving the result as `podcast_marked.wav`:

```bash
python wavcue.py podcast.wav markers.txt -o podcast_marked.wav
```