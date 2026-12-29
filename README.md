# AsciiMotion

Play GIFs and videos as color ASCII art in your terminal.

## Features

- GIF and video input
- ASCII mode, or a sharper half-block mode
- 24-bit color, with optional background
- Adjustable width, loops, saturation and contrast
- Video sound (needs FFmpeg)
- MP4 export

## Requirements

- Python 3.8 or newer
- A terminal with 24-bit color (Windows Terminal, iTerm2, most Linux terminals)
- Optional: [FFmpeg](https://ffmpeg.org) for sound

## Installation

```bash
git clone https://github.com/MedAmine-512/AsciiMotion.git
cd AsciiMotion
pip install -r requirements.txt
```

## Usage

```bash
python main.py animation.gif
python main.py video.mp4 -w 160 -m blocks
python main.py video.mp4 --no-bg --loops 1
```

| Option | Default | Description |
| --- | --- | --- |
| `-w`, `--width` | fit terminal | Width in characters |
| `-m`, `--mode` | `ascii` | `ascii` or `blocks` |
| `--no-bg` | off | Remove the background color (ASCII mode) |
| `--loops` | `0` | Times to play; `0` means forever |
| `--saturation` | `1.2` | Color strength; `1.0` is unchanged |
| `--contrast` | `1.1` | Contrast; `1.0` is unchanged |
| `-o`, `--output` | off | Save as an MP4 instead of playing (160 wide unless `-w` is set) |

Press `Ctrl+C` to stop.

## Tips

- For more detail, shrink the terminal font and maximize the window before starting.
- If playback is choppy, use a smaller width.
- Sound and picture can drift slightly.

## Contributing

1. Fork the repository.
2. Create a branch: `git checkout -b my-feature`
3. Commit your changes.
4. Open a pull request describing what you changed and why.

Ideas: webcam input, grayscale mode, tests.

## License

MIT. See [LICENSE](LICENSE).
