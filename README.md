# iOS Shortcuts & Scripts

A personal collection of iOS Shortcuts, helper scripts, and terminal setups for automating everyday workflows on iPhone and iPad. More shortcuts and scripts will be added over time.

---

## Index

| Project | Description | Requirements |
| :--- | :--- | :--- |
| [Download Media+](./docs/Download-Media.md#download-media-plus) | Save supported photos and videos from one post, then share the results together. | [MediaPlus](./MediaPlus/), a-Shell, yt-dlp, Shortcuts |
| [Download Media](./docs/Download-Media.md#download-media) | Save and share a single MP4. | [MediaOne](./MediaOne/), a-Shell, yt-dlp, Shortcuts |
| [YT-DLP iOS Setup (a-Shell)](#yt-dlp-ios-setup-via-a-shell) | **Deprecated.** This shortcut likely no longer works. | [Choose a current shortcut](#feature-comparison) |

### Current media shortcuts

[Set up a-Shell and install the scripts](./docs/Download-Media.md) before running a shortcut. You can install either version or both. They share one `yt-dlp` installation.

| Shortcut | Install from iCloud | Apple shortcut file | a-Shell folder | Photos album |
| --- | --- | --- | --- | --- |
| **Download Media+** | [Add Download Media+](https://www.icloud.com/shortcuts/91f76940e7c2478780ddfc6ad993c6f5) | [Download Media+.shortcut](./Shortcuts/Download%20Media%2B.shortcut) | [MediaPlus](./MediaPlus/) | `Download Media+` |
| **Download Media** | [Add Download Media](https://www.icloud.com/shortcuts/a4c01c1d7d0047dfa72473f9d1b63fbc) | [Download Media.shortcut](./Shortcuts/Download%20Media.shortcut) | [MediaOne](./MediaOne/) | `YouTube-DLP` |

After import, open the shortcut in the editor. In **Get File from Folder**, select the matching folder under **On My iPhone → a-Shell**. In **Save to Photo Album**, choose the destination album.

### Why I built two versions

I wanted to save a clip from the Share Sheet as quickly as possible. I was picking the same format and destination every time, so I made those decisions once in the shortcut.

I kept **Download Media** lean. It takes one link, downloads one MP4, saves it to my Photos album and opens the Share Sheet. Once Photos confirms the save, the shortcut cleans up the temporary copy.

I built **Download Media+** for posts like an Instagram carousel with photos and a video. I wanted to share the post once, save the compatible items to Photos and get everything back in one Share Sheet. Keeping that extra work in Plus lets me keep the single-video version simple.

### Feature comparison

Choose **Download Media** for one MP4. Choose **Download Media+** for photo posts, multiple attachments or standalone audio. Both process the first URL you share.

| Feature | Download Media | Download Media+ |
| --- | --- | --- |
| YouTube videos and Shorts | ✅ | ✅ |
| X (Twitter) videos | ✅ | ✅ |
| Instagram videos | ✅ | ✅ |
| Photo downloads | ❌ | ✅ Supported posts and direct image links |
| Multiple attachments | ❌ | ✅ Up to 40 items per supported post |
| Standalone audio | ❌ | ✅ Saved in Files |
| Automatic saving to Photos | ✅ MP4 video | ✅ Compatible photos and videos |
| Automatic cleanup | ✅ After a confirmed Photos save | ✅ After each confirmed Photos save |
| Share Sheet | ✅ One saved video | ✅ All results together |
| Forced MP4 remuxing | ✅ When needed | ❌ Requests MP4 for merged streams only |
| Script complexity | Lower · single video | Higher · photo plugins and per-item processing |

Both shortcuts use the same YouTube runtime checks. Availability depends on the site and the formats it offers. Download Media+ leaves standalone audio and other files that skip Photos in `MediaPlus/Files/`.

---

## YT-DLP iOS Setup (via a-Shell)

> [!WARNING]
> **Deprecated.** The old `bin/media.sh` setup and `Download Media (Shared).shortcut` likely no longer work. Use [Download Media or Download Media+](#current-media-shortcuts) for new installations. Both have [updated setup instructions](./docs/Download-Media.md).

<details>
<summary>Archived shortcut and setup instructions</summary>

Download videos directly from the iOS Share Sheet or Clipboard using `yt-dlp` inside **a-Shell**, automatically save them to a dedicated Apple Photos album, copy/share the output, and delete the temporary `.mp4` from local storage.

### Features
* **Single-script management (`media.sh`):** Handles downloading (`dl`), file handoff (`mark`), automatic cleanup (`clean`), and self-updating (`update`).
* **Clean filenames:** Automatically strips duplicate `creator - creator -` prefixes (such as X/Twitter posts).
* **Tracking-parameter stripping:** Removes `utm_*`, `si`, `igsh`, `fbclid`, and X/Twitter tracking tokens while keeping functional parameters like timestamps.
* **Playlist protection:** Uses `--no-playlist` so sharing a video inside a YouTube Mix or playlist only downloads that single clip.
* **iOS-friendly MP4 output:** Embeds metadata, thumbnails, and English subtitles with `-movflags +faststart` for instant previews in Messages, WhatsApp, and Discord.

### Downloads
* **Local Shortcut File:** [`Download Media (Shared).shortcut`](./Download%20Media%20(Shared).shortcut)

### Prerequisites
1. Install full **[a-Shell](https://apps.apple.com/app/a-shell/id1473805438)** from the App Store (**do not** use *a-Shell mini*, as it omits `ffmpeg`).
2. Create an album named **`YouTube-DLP`** in Apple Photos.
3. The legacy setup used the archived `Download Media (Shared).shortcut` file linked above.

### a-Shell Setup (Fresh Install)

Open **a-Shell** and paste the block below in one shot. This installs `yt-dlp` into `~/Documents/bin`, configures `~/Documents/.profile`, and creates both `yt-dlp.conf` and `media.sh`.

```sh
mkdir -p ~/Documents/bin
curl -L [https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp](https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp) -o ~/Documents/bin/yt-dlp && chmod +x ~/Documents/bin/yt-dlp
if ! grep -Fq 'Documents/bin' ~/Documents/.profile 2>/dev/null; then printf '%s\n' 'export PATH="$HOME/Documents/bin:$PATH"' >> ~/Documents/.profile; fi
. ~/Documents/.profile
printf '%s\n' '-P ~/Documents' '-o "%(channel,uploader).40B - %(title).140B [%(id).20B].%(ext)s"' '--windows-filenames' '--no-mtime' '--embed-metadata' '--parse-metadata "%(channel,uploader|)s~~~%(title)s:(?is)^(?:(.+?)~~~(?:\1\s*-\s*)?|~~~)(?P<title>.+)$"' '--parse-metadata "%(upload_date>%Y-%m-%d&Uploaded {} - |)s%(webpage_url)s:%(meta_comment)s"' '--postprocessor-args "Metadata+ffmpeg_o:-metadata creation_time=now -metadata:s creation_time=now -metadata date= -metadata com.apple.quicktime.creationdate= -default_mode infer_no_subs -movflags +faststart"' '--embed-thumbnail' '--convert-thumbnails jpg' '--postprocessor-args "EmbedThumbnail+ffmpeg_o:-default_mode infer_no_subs -movflags +faststart"' '--embed-subs' '--sub-langs "en.*,-live_chat"' '--postprocessor-args "EmbedSubtitle+ffmpeg_o:-disposition:s 0 -default_mode infer_no_subs -movflags +faststart"' '-f "bv*[vcodec^=avc]+ba[acodec^=mp4a]/bv*[vcodec^=hvc1]+ba[acodec^=mp4a]/b[ext=mp4]/bv*+ba/b"' '--merge-output-format mp4' '--remux-video mp4' '--exec "after_move:sh $HOME/Documents/bin/media.sh mark %(filepath)q"' '--ignore-errors' > ~/Documents/bin/yt-dlp.conf
printf '%s\n' '#!/bin/sh' 'DOCS="$HOME/Documents"' 'LIST="$DOCS/bin/last_dl.txt"' 'cmd="$1"' 'if [ "$#" -gt 0 ]; then shift; fi' 'case "$cmd" in' '  dl)' '    if [ -z "$1" ]; then exit 1; fi' '    cd "$DOCS"; if [ "$?" -ne 0 ]; then exit 1; fi' '    rm -f "$LIST" "$DOCS"/*.part "$DOCS"/*.ytdl' '    url=$(python3 -c "import sys,urllib.parse as u; p=u.urlsplit(sys.argv[1]); h=p.netloc.lower(); drop=set(\"si pp feature fbclid gclid igsh igshid ref ref_src ref_url share_id rdt mibextid is_from_webapp sender_device sender_web_id _r _t\".split()); (drop.update([\"s\",\"t\",\"cxt\"]) if h.endswith((\"x.com\",\"twitter.com\")) else None); q=[(k,v) for k,v in u.parse_qsl(p.query,keep_blank_values=True) if not k.lower().startswith(\"utm_\") and k.lower() not in drop]; print(u.urlunsplit((p.scheme,p.netloc,p.path,u.urlencode(q),p.fragment)))" "$1" 2>/dev/null)' '    if [ -z "$url" ]; then url="$1"; fi' '    FROM_SHORTCUT=1 yt-dlp --no-playlist --no-ignore-errors --concurrent-fragments 4 "$url"' '    ;;' '  mark)' '    if [ -z "$1" ]; then exit 1; fi' '    python3 -c "import os,sys; open(sys.argv[2],\"w\").write(os.path.basename(sys.argv[1]))" "$1" "$LIST"' '    if [ "$FROM_SHORTCUT" != "1" ]; then open "shortcuts://run-shortcut?name=SaveToPhotos"; fi' '    ;;' '  clean)' '    if [ ! -f "$LIST" ]; then exit 0; fi' '    python3 -c "import os,sys; d,l=sys.argv[1],sys.argv[2]; f=open(l).read().rstrip(chr(10)+chr(13)); p=os.path.join(d,f); (os.remove(p) if f and chr(47) not in f and f not in (chr(46),chr(46)*2) and os.path.isfile(p) else None); os.remove(l)" "$DOCS" "$LIST"' '    ;;' '  update)' '    yt-dlp -U' '    ;;' '  *)' '    exit 1' '    ;;' 'esac' > ~/Documents/bin/media.sh
```

### Verification

Run this in a-Shell to confirm everything is installed and syntax-checked:

```sh
which yt-dlp
yt-dlp --version
ffmpeg -version | head -n 1
sh -n ~/Documents/bin/media.sh && echo "SYNTAX OK"
ls -la ~/Documents/bin
```

### Updating `yt-dlp`

Whenever a site changes its extractor, update `yt-dlp` from a-Shell with:

```sh
sh ~/Documents/bin/media.sh update
```

### Shortcut Notes
* On both a-Shell **Execute Command** actions (`media.sh dl` and `media.sh clean`), ensure **Open the app to execute the commands?** is set to **yes** so iOS does not time out downloads or block file cleanup in extension mode.
* On first run, iOS will prompt for permissions to access **a-Shell**, **Photos**, and **Shortcuts**—select **Always Allow**.

</details>

---

## Roadmap
* More iOS Shortcuts and utility scripts coming soon.
