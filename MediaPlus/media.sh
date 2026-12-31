#!/bin/sh
# Single posts get their attachments. Ordinary links keep the one-item limit.
root="$HOME/Documents/MediaPlus"
case "${1##*/}" in
    post-*) items="1:40" ;;
    *) items="1" ;;
esac
yt-dlp --ignore-config --no-plugin-dirs --plugin-dirs "$root/plugins" --config-locations "$root/media.conf" --playlist-items "$items" -P "$1" --batch-file "$1/link.txt"
