# Download Media and Download Media+

Use the iPhone Share Sheet or copy a link and run the shortcut. Each shortcut reads the first URL, lets a-Shell download the media, then uses Shortcuts to save and share it.

| Shortcut | Install from iCloud | Apple shortcut file | a-Shell folder | Photos album |
| --- | --- | --- | --- | --- |
| **Download Media+** | [Add Download Media+](https://www.icloud.com/shortcuts/91f76940e7c2478780ddfc6ad993c6f5) | [Download Media+.shortcut](../Shortcuts/Download%20Media%2B.shortcut) | [MediaPlus](../MediaPlus/) | `Download Media+` |
| **Download Media** | [Add Download Media](https://www.icloud.com/shortcuts/a4c01c1d7d0047dfa72473f9d1b63fbc) | [Download Media.shortcut](../Shortcuts/Download%20Media.shortcut) | [MediaOne](../MediaOne/) | `YouTube-DLP` |

> [!WARNING]
> **YT-DLP iOS Setup (a-Shell) is deprecated.** The older `Download Media (Shared).shortcut` and its `bin/media.sh` setup likely no longer work. **Download Media** and **Download Media+** in the table above are the current versions.

## Why two versions?

I wanted both shortcuts to be fast and fuss-free, so neither asks me to pick a site, format or destination on each run. I use **Download Media** when I want one MP4. It skips the gallery plugins and processes just one video. I made **Download Media+** for mixed posts and audio, so I can still start with a single tap and share the results together.

## Feature comparison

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

## Install in a-Shell

You can install either version or both. Each shortcut needs its matching folder. They share one `yt-dlp` installation.

1. Install the full [a-Shell app](https://apps.apple.com/app/a-shell/id1473805438). Open it once. In Photos, create the album you want to use or pick an existing one.
2. In a-Shell, check the shared tools. If all three work, keep the existing installation.

   ```sh
   python3 --version
   ffmpeg -version
   yt-dlp --version
   ```

   If `yt-dlp` is missing, install the official [standalone Python executable](https://github.com/yt-dlp/yt-dlp/wiki/Installation#installing-the-release-binary) in `~/Documents/bin` and make it executable. On a fresh installation with no existing copy, run these in order. Stop if a command fails.

   ```sh
   mkdir -p ~/Documents/bin
   curl -fL https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp -o ~/Documents/bin/yt-dlp
   chmod +x ~/Documents/bin/yt-dlp
   yt-dlp --version
   ```

   If the last command cannot find the executable, make sure `$HOME/Documents/bin` is on the a-Shell PATH. Both shortcuts invoke `yt-dlp` by name. Neither needs the Classic scripts, progress plugin or a global yt-dlp config.

3. Unzip the source in Files. Copy the chosen folder directly into **On My iPhone → a-Shell**. Keep the folder name unchanged. For example, `MediaPlus/run.sh` should be directly under `MediaPlus`. If upgrading, back up any unsaved downloads and replace only the source files.
4. Run the check for each installed folder.

   ```sh
   sh ~/Documents/MediaPlus/run.sh check
   ```

   Expect **Photo plugin OK** and **MediaPlus ready**. Check both `photos.py` and `galleries.py` are in [the extractor folder](../MediaPlus/plugins/local/yt_dlp_plugins/extractor/). The photo check exercises the direct image extractor.

   ```sh
   sh ~/Documents/MediaOne/run.sh check
   ```

   Expect **MediaOne ready**. Both versions were checked with yt-dlp `2026.12.12`. Both checks are local. A passing check cannot guarantee a particular site will respond.

## Import on iPhone

1. Open the iCloud link [at the top of this guide](#download-media-and-download-media) and tap **Add Shortcut**. Alternatively, open the matching file from the `Shortcuts` folder of the unzipped project. Pick one import method per shortcut.
2. Open the shortcut in the editor. In **Get File from Folder**, tap the folder field and select **On My iPhone → a-Shell → MediaPlus** or **MediaOne**. The included folder references came from another device. Keep the existing path variable.
3. In **Save to Photo Album**, select your local album. The names in the table are the defaults. Turn on **Show in Share Sheet** in the shortcut details if needed.
4. Share a short test link and grant the folder and Photos permissions you want. See [Verify and recover](#verify-and-recover) below. If a shortcut works, skip the manual instructions.

## Optional manual setup

To build a shortcut by hand, use the name in the table. Choose **Show in Share Sheet** in its details. When building both versions, duplicate the common actions before adding the separate steps below.

1. Receive **URLs and Text**. For no input, select **Get Clipboard**.
2. **Get URLs** from **Shortcut Input**. If the result is empty, show “No link found” and stop the shortcut.
3. Take the **First Item** from URLs, then **Get Text** from that item.
4. **Base64 Encode** that text with **Line Breaks → None**.
5. Add a-Shell **Execute Long Command** with the command for the selected shortcut below. Enable **Continue After Error** on the a-Shell actions to allow error messages through. Keep the normal stop-on-error behaviour for the Photos action.

In every command below, replace the bracketed placeholder, including its brackets, with the corresponding **Magic Variable** from Shortcuts. Keep the straight quotes. Use the folder picker to grant access when selecting a folder. Never paste a shared URL or a full filename into a shell command.

## Download Media Plus

Name the shortcut **Download Media+**. Use this first command.

```sh
sh ~/Documents/MediaPlus/run.sh "[Base64 Encoded]"
```

1. **Split Text** by **New Lines**, selecting the output of the first **Execute Long Command**. If there is no output, show an error and stop.
2. **Repeat with Each** item in **Split Text**. Inside the loop, **Match Text** on **Repeat Item** with `^(?:Downloads|Files)/media-[a-z0-9_]+/`. Keep the trailing slash.
3. If **Matches** has a value, **Get File from Folder**. Choose **MediaPlus** and use the entire **Repeat Item** as the path. Otherwise, **Show Result** with that line and skip the file actions for it.
4. Within the matched branch, if **Repeat Item begins with** `Files/`, use **Add to Variable** to append the **File** to **ShareItems**. Keep this file on disk.
5. In its **Otherwise** branch, **Save to Photo Album** with **File** and the **Download Media+** album. If **Saved Photo Media** has a value, append that saved item to **ShareItems** and run the following second **Execute Long Command**. Use **Matches** from step 2 of this iteration. If the save is unconfirmed, notify the user and leave that file alone.

   ```sh
   python3 ~/Documents/MediaPlus/files.py clean "[Matches]"
   ```

6. Close the conditions and the repeat. **After End Repeat**, if **ShareItems** has a value, **Share** it once. Use the same variable in both branches and keep the list across iterations.

## Download Media

Name the shortcut **Download Media**. Use this first command.

```sh
sh ~/Documents/MediaOne/run.sh "[Base64 Encoded]"
```

1. **Match Text** on the output of **Execute Long Command** with `^Downloads/(?:youtube|media)-[a-z0-9_]+/`.
2. If **Matches** is empty, show the command output and stop. Otherwise **Get File from Folder** using **MediaOne** and the full command output as the path.
3. **Save to Photo Album** with **File** and **YouTube-DLP**. If **Saved Photo Media** has no value, notify the user and stop with the local file intact.
4. Inside the confirmed-save branch, run a second **Execute Long Command** with **Matches** from step 1. Keep the trailing slash from the match.

   ```sh
   python3 ~/Documents/MediaOne/files.py clean "[Matches]"
   ```

5. In the same branch, **Share** the **Saved Photo Media** from step 3.

## Verify and recover

- Try a short video you have permission to save. Check the album, the Share Sheet and the temporary folder after the shortcut finishes. For Plus, try a post with two images and confirm both appear in one Share Sheet.
- Shortcuts decides when the Photos save succeeded. The cleanup command permanently removes only the matching, unchanged temporary item and its receipt. No **Delete Files** or **Delete Photos** action is needed. An interruption before cleanup can leave an extra copy.
- If the save fails, look in the relevant `Downloads/` folder. Plus keeps formats such as MP3, WebP and WebM in `MediaPlus/Files/` for sharing. Failed Plus jobs can leave diagnostic files in `MediaPlus/Work/`. The scripts create these folders as needed. Keep them out of Git because they can contain private links and media.
- For a failed gallery, check the full public post link and the plugin folder. Sites can change, require sign-in or return only some attachments. For YouTube, both scripts enable Node only if the embedded runtime passes their permission test. Some videos need a [supported JavaScript runtime](https://github.com/yt-dlp/yt-dlp/wiki/EJS).
- To distribute a shortcut, [export it as a file](https://support.apple.com/guide/shortcuts/apdf01f8c054/ios). For a public copy select **Anyone** and review the actions for private data before uploading. A recipient may need to reselect the local folder and album.
