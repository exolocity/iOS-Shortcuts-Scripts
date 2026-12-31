"""Best-effort public image posts. Keep each site's native video handling."""
import html
from urllib.parse import urlsplit

from yt_dlp.extractor.bluesky import BlueskyIE
from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.extractor.reddit import RedditIE
from yt_dlp.extractor.tiktok import TikTokIE
from yt_dlp.utils import ExtractorError, url_or_none
from yt_dlp.utils.traversal import traverse_obj


def stills(key, author, caption, links, ref):
    entries = []
    title = ' '.join(str(caption or 'Photo').split())[:72]
    for index, link in enumerate(links, 1):
        if not url_or_none(link) or urlsplit(link).scheme not in ('http', 'https'):
            continue
        entries.append({
            'id': f'{index}-{key}', 'title': f'{title} #{index}', 'uploader': author,
            'http_headers': {'Referer': ref},
            # files.py identifies the real format by signature after download.
            'formats': [{'url': link, 'format_id': 'still', 'ext': 'jpg', 'acodec': 'none'}],
        })
    return entries


class MediaPlusBlueskyIE(BlueskyIE):
    IE_NAME = 'MediaPlusBluesky'

    def _extract_videos(self, root, video_id, embed_path='embed', record_path='record', record_subpath='embed'):
        entries = super()._extract_videos(root, video_id, embed_path, record_path, record_subpath)
        path = (embed_path,) if isinstance(embed_path, str) else embed_path
        links = traverse_obj(root, (*path, 'images', ..., 'fullsize', {url_or_none}))
        user = root.get('author') or {}
        return entries + stills(video_id, user.get('handle'), (root.get(record_path) or {}).get('text'),
                                links, 'https://bsky.app/')


class MediaPlusTikTokPhotoIE(TikTokIE):
    IE_NAME = 'MediaPlusTikTokPhoto'
    _VALID_URL = r'https?://(?:www\.)?tiktok\.com/@[\w.-]+/photo/(?P<id>\d+)'

    def _real_extract(self, url):
        key = self._match_id(url)
        data, status = self._extract_web_data_and_status(url, key)
        if status != 0 or not data:
            raise ExtractorError('No public photo post available', expected=True)
        photos = traverse_obj(data, ('imagePost', 'images', ..., {dict}))
        links = [traverse_obj(p, (('imageURL', 'imageUrl', 'displayImage'), 'urlList',
                                  ..., {url_or_none}, any)) for p in photos]
        entries = stills(key, (data.get('author') or {}).get('uniqueId'), data.get('desc'), links, url)
        if not entries:
            raise ExtractorError('No photos returned for this TikTok post', expected=True)
        return self.playlist_result(entries, key)


class MediaPlusRedditGalleryIE(InfoExtractor):
    IE_NAME = 'MediaPlusRedditGallery'
    _VALID_URL = r'https?://(?:\w+\.)?reddit\.com/gallery/(?P<id>[A-Za-z0-9]+)'

    def _real_extract(self, url):
        key = self._match_id(url)
        return self.url_result(f'https://www.reddit.com/comments/{key}/', 'MediaPlusReddit')


class MediaPlusRedditIE(RedditIE):
    IE_NAME = 'MediaPlusReddit'

    def _download_json(self, *args, **kwargs):
        # Observe only the post that RedditIE already obtained, using its existing access checks.
        response = super()._download_json(*args, **kwargs)
        post = traverse_obj(response, (0, 'data', 'children', 0, 'data', {dict}))
        if post and post.get('is_gallery') and post.get('gallery_data'):
            self._gallery_post = post
        return response

    def _real_extract(self, url):
        self._gallery_post = None
        try:
            original = super()._real_extract(url)
        except ExtractorError as exc:
            if not self._gallery_post or not exc.expected or 'No media found' not in str(exc):
                raise
            original = None
        post = self._gallery_post
        if not post:
            return original
        links = []
        for slide in post['gallery_data'].get('items') or ():
            item = (post.get('media_metadata') or {}).get(slide.get('media_id'), {})
            if item.get('e') not in ('Image', 'AnimatedImage'):
                continue
            source = item.get('s') or {}
            link = html.unescape(source.get('gif') or source.get('u') or '')
            if urlsplit(link).hostname in ('i.redd.it', 'preview.redd.it', 'external-preview.redd.it'):
                links.append(link)
        key = self._match_id(url)
        entries = stills(key, post.get('author'), post.get('title'), links, url)
        if not entries:
            if original:
                return original
            raise ExtractorError('No public gallery images available', expected=True)
        if original and original.get('_type') == 'playlist':
            entries.extend(original['entries'])
        return self.playlist_result(entries, key)
