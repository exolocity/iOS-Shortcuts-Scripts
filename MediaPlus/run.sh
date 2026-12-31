#!/bin/sh
# Returns only the relative paths of complete files, or a short diagnostic.
umask 077
root="$HOME/Documents/MediaPlus"
cd "$root" || exit 1
if [ "$1" = check ]; then
    sh -n "$root/youtube.sh" && sh -n "$root/media.sh" || exit 1
    python3 "$root/files.py" check || exit 1
    yt-dlp --ignore-config --no-plugin-dirs --version || exit 1
    ffmpeg -version >/dev/null 2>&1 || { echo "Missing FFmpeg"; exit 1; }
    # Uses an in-memory format, never downloads this placeholder.
    result=$(yt-dlp --ignore-config --no-plugin-dirs --plugin-dirs "$root/plugins" --use-extractors MediaPlusImage --config-locations "$root/media.conf" --simulate --no-check-formats --print "%(extractor)s" "https://pbs.twimg.com/media/MediaPlusCheck.png") || exit 1
    [ "$result" = MediaPlusImage ] || { echo "Check the MediaPlus/plugins folder"; exit 1; }
    echo "Photo plugin OK"
    echo "MediaPlus ready"
    exit 0
fi

job=$(python3 "$root/files.py" start "$1") || exit 1
case "$job" in
    youtube-*) script=youtube.sh ;;
    media-*|post-*) script=media.sh ;;
    *) echo "Could not start the download."; exit 1 ;;
esac
dir="$root/Work/$job"
sh "$root/$script" "$dir" >"$dir/log.txt" 2>&1
rc=$?
python3 "$root/files.py" finish "$job" "$rc"
