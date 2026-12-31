"""One private work folder per link, one independently removable copy per Photos item."""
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
WORK, PHOTOS, FILES = (ROOT / x for x in ('Work', 'Downloads', 'Files'))
RECEIPT = '.ready.json'
JOB = r'(?:post|youtube|media)-[a-z0-9_]+'
IMAGES = set('jpg jpeg jpe jfif png gif bmp tif tiff heic heif avif webp jxl ico'.split())
PHOTO_IMAGES = set('jpg png gif heic tif'.split())
PHOTO_VIDEOS = {'mp4', 'm4v', 'mov'}
# Source containers and codecs. Don't pass HTML, subtitle tracks or state files to Share.
OTHER = set('''avi flv mkv webm 3g2 3gp f4v mk3d divx mpg ogv wmv asx ismv m2t m2ts
    m2v m4s mng mp2v mp4v mpe mpeg mpeg1 mpeg2 mpeg4 mxf ogm qt rm ts vid vob vp9
    aiff alac flac m4a mka mp3 ogg opus wav aac ape asf f4a f4b m4b m4r oga ogx spx
    vorbis wma weba 3ga ac3 adts aif au dts isma it mid mod mpga mp1 mp2 mp4a mpa
    ra shn xm caf amr aifc eac3 dtsma m4p'''.split())


def folder(path, create=False):
    if create:
        path.mkdir(exist_ok=True)
    if path.is_symlink() or not path.is_dir() or path.resolve() != path:
        raise ValueError('Expected a local MediaPlus folder.')
    return path


def route(url):
    parts = urlsplit(url)
    if (parts.scheme not in ('http', 'https') or not parts.hostname
            or parts.username is not None or re.search(r'[\x00-\x20\x7f\\]', url)):
        raise ValueError('Share one HTTP or HTTPS media link.')
    host = parts.hostname.lower().rstrip('.')
    path = parts.path
    if any(host == h or host.endswith('.' + h) for h in
           ('youtube.com', 'youtu.be', 'youtube-nocookie.com')):
        return 'youtube'
    if (re.fullmatch(r'(?:(?:www|m|mobile)\.)?(?:twitter|x)\.com', host)
            and re.match(r'^/(?:(?:i/web|[^/]+)/status|statuses)/[0-9]+(?:/|$)', path)):
        return 'post'
    if (host in ('www.instagram.com', 'instagram.com')
            and re.match(r'^/(?:[^/]+/)?(?:p|tv|reel|reels)/[A-Za-z0-9_-]+', path)):
        return 'post'
    if (host in ('bsky.app', 'www.bsky.app', 'main.bsky.dev')
            and re.match(r'^/profile/[^/]+/post/[^/]+', path)):
        return 'post'
    if (host in ('www.tiktok.com', 'tiktok.com') and re.match(r'^/@[^/]+/photo/[0-9]+', path)):
        return 'post'
    if (host in ('vm.tiktok.com', 'vt.tiktok.com')
            or (host == 'www.tiktok.com' and path.startswith('/t/'))):
        return 'post'
    if (host in ('www.reddit.com', 'reddit.com', 'old.reddit.com', 'new.reddit.com')
            and re.match(r'^/(?:(?:r|user)/[^/]+/)?(?:comments|gallery)/[A-Za-z0-9]+', path)):
        return 'post'
    return 'media'


def start(value):
    try:
        url = base64.b64decode(value, validate=True).decode('utf-8').strip()
    except ValueError:
        raise ValueError('Use Base64 Encode on the link with Line Breaks set to None.')
    job = Path(tempfile.mkdtemp(prefix=route(url) + '-', dir=folder(WORK, True)))
    (job / 'link.txt').write_text(url + '\n', encoding='utf-8')
    print(job.name, end='')


def identity(path):
    s = path.lstat()
    if not stat.S_ISREG(s.st_mode) or not s.st_size:
        raise ValueError('No complete regular file.')
    return [s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns]


def image_type(head):
    for sig, ext in ((b'\xff\xd8\xff', 'jpg'), (b'\x89PNG\r\n\x1a\n', 'png'),
                     (b'GIF87a', 'gif'), (b'GIF89a', 'gif'), (b'II*\0', 'tif'),
                     (b'MM\0*', 'tif'), (b'BM', 'bmp'), (b'\xff\x0a', 'jxl')):
        if head.startswith(sig):
            return ext
    if head.startswith(b'RIFF') and head[8:12] == b'WEBP':
        return 'webp'
    if head[4:8] == b'ftyp':
        if head[8:12] in (b'avif', b'avis'):
            return 'avif'
        if head[8:12] in (b'heic', b'heix', b'hevc', b'hevx', b'mif1', b'msf1'):
            return 'heic'
    if head[4:8] == b'JXL ':
        return 'jxl'
    if head.startswith(b'\x00\x00\x01\x00'):
        return 'ico'


def classify(source, data):
    ext = source.suffix[1:].lower()
    with source.open('rb') as f:
        head = f.read(256)
        if head.lstrip().lower().startswith((b'<!doctype', b'<html', b'<?xml')):
            raise ValueError('The site returned a web page.')
        img = image_type(head)
        if img:
            return (PHOTOS if img in PHOTO_IMAGES else FILES), img
        if ext in IMAGES or data.get('format_id') == 'still':
            raise ValueError('The site did not return a recognised image.')
        if ext in PHOTO_VIDEOS:
            # A direct URL can label a sound-only file as MP4. Look for the
            # track handlers if yt-dlp reported no video codec.
            codec = (data.get('vcodec') or '').lower()
            if head[4:8] not in (b'ftyp', b'moov', b'mdat', b'wide', b'free', b'skip'):
                raise ValueError('Invalid MP4 or MOV header.')
            if (codec == 'none' or head[8:12] in (b'M4A ', b'M4B ')
                    or codec.startswith(('vp8', 'vp9', 'vp09', 'theora'))
                    or (data.get('acodec') or '').startswith(('opus', 'vorbis'))):
                return FILES, ext
            if not codec:
                f.seek(0)
                sample = f.read(262144)
                if source.stat().st_size > len(sample):
                    f.seek(max(0, source.stat().st_size - 262144))
                    sample += f.read(262144)
                if b'hdlr' + bytes(8) + b'soun' in sample and b'hdlr' + bytes(8) + b'vide' not in sample:
                    return FILES, ext
            return PHOTOS, ext
        if ext in OTHER:
            return FILES, ext
    raise ValueError('No supported media extension.')


def publish(job, data):
    if not isinstance(data, dict) or not isinstance(data.get('filepath'), str):
        raise ValueError('Invalid download record.')
    path = Path(data['filepath'])
    if not path.is_absolute() or path.is_symlink() or '..' in path.parts:
        raise ValueError('Invalid output path.')
    parent = path.parent
    if parent.is_symlink() or parent.resolve().parent != job or not re.fullmatch(r'[0-9]+', parent.name):
        raise ValueError('Unexpected output folder.')
    source = folder(job / parent.name) / path.name
    identity(source)
    if source.stat().st_nlink != 1:
        raise ValueError('Unexpected link.')
    dest, ext = classify(source, data)
    cleaned = re.sub(r'[\x00-\x1f\x7f\x85\u2028\u2029]', ' ', source.stem).strip()
    if not cleaned or cleaned in ('.', '..'):
        cleaned = 'Media'
    # No two requested items share a cleanup path, including duplicate titles.
    item = Path(tempfile.mkdtemp(prefix='media-', dir=folder(dest, True)))
    target = item / (cleaned + '.' + ext)
    source.rename(target)
    if dest == PHOTOS:
        with (item / RECEIPT).open('x', encoding='utf-8') as f:
            json.dump({'file': target.name, 'identity': identity(target)}, f)
    with contextlib.suppress(OSError):
        source.parent.rmdir()
    return target.relative_to(ROOT).as_posix()


def message(job):
    log = job / 'log.txt'
    if log.is_file() and not log.is_symlink():
        with log.open('rb') as f:
            f.seek(max(0, log.stat().st_size - 10000))
            lines = f.read().decode('utf-8', 'replace').splitlines()
        detail = next((s for s in reversed(lines) if 'ERROR:' in s or 'Unrecognised photo link' in s), '')
        if detail:
            return re.sub(r'https?://\S+|/(?:private/)?var/\S+', '[redacted]', detail)[:200]
    return ''


def finish(key, code):
    if not re.fullmatch(JOB, key):
        raise ValueError('Invalid work folder.')
    job = folder(folder(WORK) / key)
    (job / 'link.txt').unlink(missing_ok=True)
    records = job / 'results.jsonl'
    results, warning = [], ''
    if records.is_file() and not records.is_symlink():
        for line in records.read_text(encoding='utf-8').split('\n'):
            if not line.strip():
                continue
            try:
                results.append(publish(job, json.loads(line)))
            except (OSError, ValueError):
                warning = 'At least one item could not be verified.'
    detail = message(job)
    if code != '0' or warning or not results or detail:
        detail = detail or warning or 'No completed media for this link.'
        results.append(f'Check Work/{key}/log.txt · {detail}')
    else:
        with contextlib.suppress(OSError):
            records.unlink()
            (job / 'log.txt').unlink(missing_ok=True)
            job.rmdir()
    print('\n'.join(results), end='')


def clean(prefix):
    # Called only when the corresponding Save to Photo Album returned a result.
    match = re.fullmatch(r'Downloads/(media-[a-z0-9_]+)/', prefix)
    if not match:
        raise ValueError('Expected the temporary folder prefix from Matches.')
    item = folder(folder(PHOTOS) / match[1])
    marker = item / RECEIPT
    if marker.is_symlink() or not marker.is_file() or marker.stat().st_size > 8192:
        raise ValueError('Missing download record.')
    record = json.loads(marker.read_text(encoding='utf-8'))
    name = record.get('file') if isinstance(record, dict) else None
    if (not isinstance(name, str) or Path(name).name != name
            or Path(name).suffix[1:] not in PHOTO_IMAGES | PHOTO_VIDEOS):
        raise ValueError('Invalid cleanup filename.')
    target = item / name
    if identity(target) != record.get('identity'):
        raise ValueError('The file changed. Cleanup skipped.')
    target.unlink()
    marker.unlink()
    with contextlib.suppress(OSError):
        item.rmdir()
    print('Cleaned', end='')


def check():
    for path in (WORK, PHOTOS, FILES):
        with tempfile.TemporaryFile(dir=folder(path, True)):
            pass
    for link, expected in (('youtu.be/example', 'youtube'), ('x.com/test/status/123/photo/1', 'post'),
                           ('mobile.twitter.com/i/web/status/123', 'post'), ('instagram.com/p/test', 'post'),
                           ('x.com.example.org/demo/status/123', 'media'), ('example.org/test.jpg', 'media')):
        if route('https://' + link) != expected:
            raise ValueError('Routing check failed.')
    print('Routing and folders OK')


if __name__ == '__main__':
    try:
        args = sys.argv[1:]
        if args == ['check']:
            check()
        elif len(args) == 2 and args[0] == 'start':
            start(args[1])
        elif len(args) == 3 and args[0] == 'finish':
            finish(*args[1:])
        elif len(args) == 2 and args[0] == 'clean':
            clean(args[1])
        else:
            raise ValueError('Expected one media link or one cleanup folder.')
    except (OSError, ValueError) as e:
        sys.exit('MediaPlus · ' + ' '.join(str(e).splitlines())[:220])
