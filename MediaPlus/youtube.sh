#!/bin/sh
# Enable Node only when it accepts the options needed by yt-dlp.
dir="$1"
set -- --playlist-items 1 --check-formats
if answer=$(printf '%s\n' 'console.log("ready")' | node --permission - 2>/dev/null) && [ "$answer" = ready ]; then
    set -- "$@" --js-runtimes node
fi
yt-dlp --ignore-config --no-plugin-dirs --config-locations "$HOME/Documents/MediaPlus/media.conf" -P "$dir" --batch-file "$dir/link.txt" "$@"
