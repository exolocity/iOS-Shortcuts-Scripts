#!/bin/sh
# a-Shell can report a Node version yet reject the flags yt-dlp needs.
node_works() {
    answer=$(printf '%s\n' 'console.log("ready")' | node --permission - 2>/dev/null) || return 1
    [ "$answer" = ready ]
}
if [ "$1" = check ]; then
    if node_works; then
        echo "YouTube: Node permission test passed"
    else
        echo "YouTube: using default runtimes. Some videos may be unavailable."
    fi
    exit 0
fi
dir="$1"
set -- --check-formats
if node_works; then set -- "$@" --js-runtimes node; fi
yt-dlp --ignore-config --no-plugin-dirs --config-locations "$HOME/Documents/MediaOne/video.conf" -P "$dir" --batch-file "$dir/link.txt" "$@"
