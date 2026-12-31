"""MediaOne. Publish one MP4 per run. Clean only on a separate call from Shortcuts."""

import base64
import contextlib
import json
import re
import stat
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "Downloads"
JOB = r"(?:youtube|media)-[a-z0-9_]+"
RECEIPT = ".mediaone-ready.json"


def route(url):
    parsed = urlsplit(url)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or re.search(r"[\x00-\x20\x7f\\]", url)
    ):
        raise ValueError("Share one HTTP or HTTPS video link.")
    host = parsed.hostname.lower().rstrip(".")
    for domain in ("youtube.com", "youtu.be", "youtube-nocookie.com"):
        if host == domain or host.endswith("." + domain):
            return "youtube"
    return "media"


def start(encoded):
    try:
        url = base64.b64decode(encoded, validate=True).decode("utf-8").strip()
    except ValueError:
        sys.exit("Check Base64 Encode and set Line Breaks to None.")
    # A new private directory per invocation means an interrupted job cannot block another.
    job = Path(tempfile.mkdtemp(prefix=route(url) + "-", dir=OUT))
    (job / "link.txt").write_text(url + "\n", encoding="utf-8")
    print(job.name, end="")


def failure(job):
    log = job / "log.txt"
    if log.is_file():
        with log.open("rb") as f:
            f.seek(max(0, log.stat().st_size - 8192))
            lines = f.read().decode("utf-8", "replace").splitlines()
        detail = next((s for s in reversed(lines) if "ERROR:" in s), "")
        if detail:
            detail = re.sub(r"https?://\S+|/(?:private/)?var/\S+", "[redacted]", detail)
            return detail[:230]
    return "Download failed. Check Downloads/" + job.name + "/log.txt in MediaOne."


def job_folder(name):
    if not re.fullmatch(JOB, name):
        sys.exit("Invalid download directory.")
    job = OUT / name
    if job.is_symlink() or not job.is_dir() or job.resolve().parent != OUT:
        sys.exit("Download folder missing or changed.")
    return job


def identity(video):
    info = video.lstat()
    if not stat.S_ISREG(info.st_mode) or not info.st_size or info.st_nlink != 1:
        sys.exit("Expected one regular MP4. No cleanup performed.")
    return [info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns]


def finish(name, code):
    job = job_folder(name)
    (job / "link.txt").unlink(missing_ok=True)
    if code != "0":
        sys.exit(failure(job))
    # JSON protects apostrophes, double quotes and other characters in the filename.
    result = job / "result.txt"
    try:
        path = json.loads(result.read_text(encoding="utf-8"))
        if not isinstance(path, str):
            raise TypeError
        video = Path(path)
    except (ValueError, OSError, TypeError):
        sys.exit("Expected one finished video. Check Downloads/" + name + ".")
    if (
        video.is_symlink()
        or video.resolve().parent != job
        or video.suffix.lower() != ".mp4"
        or not video.is_file()
        or not video.stat().st_size
    ):
        sys.exit("Could not verify a finished MP4. Kept the download folder.")
    # Keep the original filename in its unique folder, even for duplicate titles.
    # Only a completed download can create a cleanup receipt.
    target = job / video.name
    receipt = {"file": target.name, "identity": identity(target)}
    with (job / RECEIPT).open("x", encoding="utf-8") as f:
        json.dump(receipt, f)
    for item in (result, job / "log.txt"):
        with contextlib.suppress(OSError):
            item.unlink()
    print(target.relative_to(ROOT), end="")


def clean(prefix):
    # Shortcuts passes only the matched folder prefix, never a title or raw URL.
    match = re.fullmatch(r"Downloads/(" + JOB + r")/", prefix)
    if not match:
        sys.exit("Cleanup skipped. Expected the Matches folder token.")
    job = job_folder(match[1])
    marker = job / RECEIPT
    if marker.is_symlink() or not marker.is_file() or marker.stat().st_size > 8192:
        sys.exit("Cleanup skipped. No completed download record.")
    record = json.loads(marker.read_text(encoding="utf-8"))
    name = record.get("file") if isinstance(record, dict) else None
    if not isinstance(name, str) or Path(name).name != name or Path(name).suffix.lower() != ".mp4":
        sys.exit("Cleanup skipped. Invalid MP4 name.")
    target = job / name
    if identity(target) != record.get("identity"):
        sys.exit("Cleanup skipped. The file changed after download.")
    target.unlink()
    marker.unlink()
    # Never remove other contents, even when another file was added to this run.
    with contextlib.suppress(OSError):
        job.rmdir()
    print("Cleaned", end="")


def main():
    if OUT.is_symlink():
        sys.exit("Downloads must be a local folder.")
    action, *args = sys.argv[1:]
    if action == "clean":
        if len(args) != 1:
            sys.exit("Cleanup skipped. Expected one download folder.")
        clean(args[0])
        return
    OUT.mkdir(exist_ok=True)
    if action == "start":
        start(*args)
    elif action == "finish":
        finish(*args)
    elif action == "check":
        if not (ROOT / "video.conf").is_file():
            sys.exit("Missing video.conf")
        for host, expected in (
            ("m.youtube.com", "youtube"),
            ("youtu.be", "youtube"),
            ("x.com", "media"),
            ("notyoutube.com", "media"),
        ):
            if route("https://" + host + "/video") != expected:
                sys.exit("Link routing check failed.")
        with tempfile.TemporaryFile(dir=OUT):
            print("Routing and file access OK")
    elif action == "version":
        print("MediaOne Photos cleanup installed")
    else:
        sys.exit("Use run.sh to start MediaOne.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit("MediaOne could not finish. " + str(exc))
