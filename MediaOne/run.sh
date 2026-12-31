#!/bin/sh
# The only command Shortcuts calls. Return one path or one error message.
umask 077
root="$HOME/Documents/MediaOne"
cd "$root" || exit 1
if [ "$1" = check ]; then
    sh -n "$root/media.sh" && sh -n "$root/youtube.sh" || exit 1
    status=$(python3 "$root/files.py" check) || exit 1
    [ "$status" = "Routing and file access OK" ] || { echo "Could not read the Python result."; exit 1; }
    echo "$status"
    yt-dlp --ignore-config --no-plugin-dirs --config-locations "$root/video.conf" --version || exit 1
    ffmpeg -version >/dev/null 2>&1 || { echo "Missing FFmpeg"; exit 1; }
    sh "$root/youtube.sh" check || exit 1
    echo "MediaOne ready"
    exit 0
fi

job=$(python3 "$root/files.py" start "$1") || exit 1
case "$job" in
    youtube-*) script=youtube.sh ;;
    media-*)   script=media.sh ;;
    *) echo "Could not start the download."; exit 1 ;;
esac
dir="$root/Downloads/$job"
sh "$root/$script" "$dir" >"$dir/log.txt" 2>&1
rc=$?
python3 "$root/files.py" finish "$job" "$rc"
