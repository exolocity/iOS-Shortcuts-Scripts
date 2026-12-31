"""Add stills to the normal yt-dlp post extraction. Loaded only by MediaPlus."""
import re
from urllib.parse import parse_qs, urlsplit

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.extractor.twitter import TwitterIE
from yt_dlp.extractor.instagram import InstagramIE
from yt_dlp.utils import determine_ext, url_or_none


def image_format(url, ext=None):
    ext = (ext or determine_ext(url, 'jpg')).lower()
    if ext not in ('jpg', 'jpeg', 'png', 'webp', 'gif', 'avif', 'heic'):
        ext = 'jpg'  # The handoff validates the downloaded image signature.
    return {'url': url, 'format_id': 'still', 'ext': ext, 'acodec': 'none'}


def x_photo(url):
    """Request one original image, preserving its format, never a video preview."""
    if not isinstance(url, str):
        return None
    parts = urlsplit(url)
    if parts.netloc.lower() != 'pbs.twimg.com' or parts.scheme not in ('http', 'https'):
        return None
    match = re.fullmatch(r'/media/([A-Za-z0-9_-]+)(?:\.([A-Za-z0-9]+))?(?::\w+)?', parts.path)
    if not match:
        return None
    ext = (match[2] or parse_qs(parts.query).get('format', ['jpg'])[0]).lower()
    if ext == 'jpeg':
        ext = 'jpg'
    if ext not in ('jpg', 'png', 'gif', 'webp', 'avif'):
        return None
    return image_format(f'https://pbs.twimg.com/media/{match[1]}?format={ext}&name=orig', ext)


class MediaPlusImageIE(InfoExtractor):
    IE_NAME = 'MediaPlusImage'
    _VALID_URL = r'https?://pbs\.twimg\.com/media/(?P<id>[A-Za-z0-9_-]+)(?:[.?:#]|$)'

    def _real_extract(self, url):
        key = self._match_id(url)
        photo = x_photo(url)
        if not photo:
            self.raise_no_formats('Unsupported X image link', expected=True)
        return {'id': key, 'title': 'Photo', 'uploader': 'X', 'formats': [photo]}


class MediaPlusTwitterIE(TwitterIE):
    IE_NAME = 'MediaPlusTwitter'

    def _real_extract(self, url):
        # A share from the image viewer may include /photo/2 or /video/1.
        # Treat it as the whole post so the other attachments are included.
        post = re.sub(r'/(?:video|photo)/[0-9]+/?(?=[?#]|$)', '', url, flags=re.I)
        return super()._real_extract(post)

    def _extract_status(self, twid):
        status = super()._extract_status(twid)
        # Prefer the post's own items. Syndication sometimes appends quoted items.
        media = (status.get('mediaDetails') or
                 (status.get('extended_entities') or {}).get('media') or
                 (status.get('entities') or {}).get('media') or [])
        if not media:
            return status  # Keep the normal handling of cards and linked videos.
        seen, entries = set(), []
        for index, obj in enumerate(media, 1):
            if not isinstance(obj, dict):
                continue
            item = dict(obj)
            if item.get('type') == 'photo':
                fmt = x_photo(item.get('media_url_https') or item.get('media_url'))
                if not fmt:
                    self.report_warning(f'Unrecognised photo link at position {index}')
                    continue
                # Supply a still as a single non-audio format. Stock TwitterIE skips photos.
                item.update(type='media_plus_photo', video_info={'variants': [
                    {'media_plus_photo': fmt['url']}]})
            key = str(item.get('id_str') or item.get('id') or twid)
            if key in seen or (key == str(twid) and len(media) > 1):
                key = f'{index}-{twid}'
            item['id_str'] = key
            seen.add(key)
            entries.append(item)
        if not entries:
            self.raise_no_formats('No usable media links in this post', expected=True)
        return {**status, 'extended_entities': {'media': entries},
                'quoted_status': {}, 'card': None}

    def _extract_variant_formats(self, variant, video_id):
        if 'media_plus_photo' in variant:
            fmt = x_photo(variant['media_plus_photo'])
            return ([fmt] if fmt else []), {}
        return super()._extract_variant_formats(variant, video_id)


class MediaPlusInstagramIE(InstagramIE):
    IE_NAME = 'MediaPlusInstagram'

    def _extract_product(self, *args, **kwargs):
        post = super()._extract_product(*args, **kwargs)
        items = post.get('entries') or [post]
        for index, item in enumerate(items, 1):
            if not any(f.get('format_id') == 'still' for f in item.get('formats') or ()):
                continue
            caption = ' '.join((item.get('description') or '').split())[:72] or 'Photo'
            item['title'] = caption + (f' #{index}' if len(items) > 1 else '')
        return post

    def _extract_product_media(self, product):
        media = super()._extract_product_media(product)
        # Only a still-image entry can supply an image. Don't use a movie's poster.
        if not media.get('formats') and str(product.get('media_type')) == '1':
            candidates = (product.get('image_versions2') or {}).get('candidates') or ()
            photos = [p for p in candidates if isinstance(p, dict) and url_or_none(p.get('url'))]
            if photos:
                largest = max(photos, key=lambda p: int(p.get('width') or 0) * int(p.get('height') or 0))
                media['formats'] = [image_format(largest['url'])]
        return media
