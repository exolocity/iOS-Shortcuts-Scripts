#!/bin/sh
# General sites. The first argument is the private folder for this download.
yt-dlp --ignore-config --no-plugin-dirs --config-locations "$HOME/Documents/MediaOne/video.conf" -P "$1" --batch-file "$1/link.txt"
