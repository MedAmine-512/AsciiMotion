"""Play a GIF or video as color ASCII art in the terminal."""
import argparse
import os
import shutil
import subprocess
import sys
import time
import cv2
import numpy as np

RAMP = " .'`^,:;Il!i><~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="path to a GIF or video file")
    parser.add_argument("-w", "--width", type=int, help="width in characters")
    parser.add_argument("-m", "--mode", choices=["ascii", "blocks"], default="ascii")
    parser.add_argument("--no-bg", action="store_true", help="no background color (ascii mode)")
    parser.add_argument("--loops", type=int, default=0, help="0 = forever")
    parser.add_argument("--saturation", type=float, default=1.2)
    parser.add_argument("--contrast", type=float, default=1.1)
    parser.add_argument("-o", "--output", help="save as an MP4 instead of playing")
    return parser.parse_args()


def get_size(video, width):
    """Return (columns, rows), keeping the video's shape."""
    ratio = video.get(cv2.CAP_PROP_FRAME_HEIGHT) / video.get(cv2.CAP_PROP_FRAME_WIDTH) / 2
    if width:
        return width, max(1, int(width * ratio))
    term = shutil.get_terminal_size()
    columns = max(1, min(term.columns - 1, int((term.lines - 1) / ratio)))
    return columns, max(1, int(columns * ratio))


def adjust(image, saturation, contrast):
    gray = cv2.cvtColor(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    image = cv2.addWeighted(image, saturation, gray, 1 - saturation, 0)
    return cv2.addWeighted(image, contrast, image, 0, 128 * (1 - contrast))


def render_ascii(image, background):
    lines = []
    for row in image.tolist():
        line = ""
        for b, g, r in row:  # OpenCV stores colors as BGR
            char = RAMP[(r + g + b) * (len(RAMP) - 1) // 765]
            if background:
                line += (f"\033[38;2;{min(r + 45, 255)};{min(g + 45, 255)};{min(b + 45, 255)}m"
                         f"\033[48;2;{r * 3 // 4};{g * 3 // 4};{b * 3 // 4}m{char}")
            else:
                line += f"\033[38;2;{r};{g};{b}m{char}"
        lines.append(line + "\033[0m")
    return "\n".join(lines)


def render_blocks(image):
    """Each character shows two pixels: the top as text, the bottom as background."""
    pixels = image.tolist()
    lines = []
    for top, bottom in zip(pixels[::2], pixels[1::2]):
        line = ""
        for (b1, g1, r1), (b2, g2, r2) in zip(top, bottom):
            line += f"\033[38;2;{r1};{g1};{b1}m\033[48;2;{r2};{g2};{b2}m▀"
        lines.append(line + "\033[0m")
    return "\n".join(lines)


def play_once(args):
    video = cv2.VideoCapture(args.source)
    if not video.isOpened() or not video.get(cv2.CAP_PROP_FRAME_WIDTH):
        sys.exit("Could not open the file")
    fps = video.get(cv2.CAP_PROP_FPS) or 10
    columns, rows = get_size(video, args.width)
    height = rows * 2 if args.mode == "blocks" else rows

    start, count = time.perf_counter(), 0
    while video.grab():
        count += 1
        # Skip frames when running late, but still draw at least every 10th
        if time.perf_counter() - start > count / fps and count % 10:
            continue
        ok, frame = video.retrieve()
        if not ok:
            break
        image = cv2.resize(frame, (columns, height), interpolation=cv2.INTER_AREA)
        image = adjust(image, args.saturation, args.contrast)
        if args.mode == "blocks":
            text = render_blocks(image)
        else:
            text = render_ascii(image, not args.no_bg)
        print("\033[H" + text, end="", flush=True)
        time.sleep(max(0, start + count / fps - time.perf_counter()))
    video.release()


def draw_frame(image, args, size):
    """Draw one frame as a picture, so it can be saved to a video."""
    if args.mode == "blocks":
        return cv2.resize(image, size, interpolation=cv2.INTER_NEAREST)
    width, height = size
    canvas = np.zeros((height, width, 3), np.uint8)
    for y, row in enumerate(image.tolist()):
        for x, (b, g, r) in enumerate(row):
            left, top = x * 8, y * 16  # each character cell is 8x16 pixels
            color = (b, g, r)
            if not args.no_bg:
                canvas[top:top + 16, left:left + 8] = (b * 3 // 4, g * 3 // 4, r * 3 // 4)
                color = (min(b + 45, 255), min(g + 45, 255), min(r + 45, 255))
            char = RAMP[(r + g + b) * (len(RAMP) - 1) // 765]
            cv2.putText(canvas, char, (left, top + 12), cv2.FONT_HERSHEY_PLAIN,
                        0.8, color, 1, cv2.LINE_AA)
    return canvas


def export(args):
    if not args.output.lower().endswith(".mp4"):
        sys.exit("The output name must end in .mp4")
    if os.path.abspath(args.output) == os.path.abspath(args.source):
        sys.exit("The output must be a different file from the input")
    video = cv2.VideoCapture(args.source)
    if not video.isOpened() or not video.get(cv2.CAP_PROP_FRAME_WIDTH):
        sys.exit("Could not open the file")
    fps = video.get(cv2.CAP_PROP_FPS) or 10
    columns, rows = get_size(video, args.width or 160)
    size = (columns * 8, rows * 16)
    height = rows * 2 if args.mode == "blocks" else rows

    silent = args.output + ".silent.mp4"
    writer = cv2.VideoWriter(silent, cv2.VideoWriter_fourcc(*"mp4v"), fps, size)
    if not writer.isOpened():
        sys.exit("Could not create the output video")

    count = 0
    while True:
        ok, frame = video.read()
        if not ok:
            break
        image = cv2.resize(frame, (columns, height), interpolation=cv2.INTER_AREA)
        image = adjust(image, args.saturation, args.contrast)
        writer.write(draw_frame(image, args, size))
        count += 1
        print(f"\rFrames exported: {count}", end="", flush=True)
    video.release()
    writer.release()

    # Copy the original sound into the new video, if FFmpeg is installed
    merged = False
    if shutil.which("ffmpeg"):
        command = ["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", args.source,
                   "-map", "0:v", "-map", "1:a?", "-c:v", "copy", "-c:a", "aac",
                   "-shortest", args.output]
        merged = subprocess.run(command, stdin=subprocess.DEVNULL).returncode == 0
    if merged:
        os.remove(silent)
    else:
        os.replace(silent, args.output)
    print(f"\nSaved {args.output}")


def start_audio(args):
    """Play sound with ffplay, if it is installed."""
    if args.source.lower().endswith(".gif") or not shutil.which("ffplay"):
        return None
    command = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet",
               "-loop", str(args.loops), args.source]
    return subprocess.Popen(command, stdin=subprocess.DEVNULL)


def main():
    args = parse_args()
    if not os.path.isfile(args.source):
        sys.exit("File not found")
    if args.output:
        export(args)
        return
    sys.stdout.reconfigure(encoding="utf-8")
    os.system("cls" if os.name == "nt" else "clear")  # also enables colors on Windows

    audio = start_audio(args)
    played = 0
    try:
        while args.loops == 0 or played < args.loops:
            play_once(args)
            played += 1
    except KeyboardInterrupt:
        pass
    finally:
        print("\033[0m")
        if audio:
            audio.terminate()


if __name__ == "__main__":
    main()