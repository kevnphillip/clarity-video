#!/bin/bash
set -euo pipefail

usage() {
  cat <<'EOF'
Clarity 4K Mac Converter

Usage:
  ./clarity-4k-mac.sh INPUT [whatsapp-safe|whatsapp-max|instagram] [detail|balanced]

Examples:
  ./clarity-4k-mac.sh "$HOME/Movies/clip.MOV" whatsapp-safe
  ./clarity-4k-mac.sh "$HOME/Movies/clip.MOV" whatsapp-max
  ./clarity-4k-mac.sh "$HOME/Movies/clip.MOV" instagram detail

The result is saved in: ~/Documents/Clarity-Mac/Exports
EOF
}

if [ "$#" -lt 1 ] || [ "$#" -gt 3 ]; then
  usage
  exit 2
fi

INPUT=$1
DESTINATION=${2:-whatsapp-safe}
QUALITY=${3:-detail}

case "$DESTINATION" in
  whatsapp-safe|whatsapp-max|whatsapp|instagram) ;;
  *) echo "Profile must be whatsapp-safe, whatsapp-max or instagram." >&2; exit 2 ;;
esac

case "$QUALITY" in
  detail|balanced|safe) ;;
  *) echo "Quality must be detail or balanced." >&2; exit 2 ;;
esac

if [ ! -f "$INPUT" ]; then
  echo "Input file not found: $INPUT" >&2
  exit 1
fi

for COMMAND in ffmpeg ffprobe; do
  if ! command -v "$COMMAND" >/dev/null 2>&1; then
    echo "$COMMAND is required. Install FFmpeg first with: brew install ffmpeg" >&2
    exit 1
  fi
done

OUTPUT_DIR="$HOME/Documents/Clarity-Mac/Exports"
mkdir -p "$OUTPUT_DIR"

BASE_NAME=$(basename "$INPUT")
STEM=${BASE_NAME%.*}
STAMP=$(date +%Y%m%d-%H%M%S)
OUTPUT="$OUTPUT_DIR/${STEM}-${DESTINATION}-${STAMP}.mp4"

WIDTH=$(ffprobe -v error -select_streams v:0 -show_entries stream=width -of default=nw=1:nk=1 "$INPUT" | head -n 1)
HEIGHT=$(ffprobe -v error -select_streams v:0 -show_entries stream=height -of default=nw=1:nk=1 "$INPUT" | head -n 1)
TRANSFER=$(ffprobe -v error -select_streams v:0 -show_entries stream=color_transfer -of default=nw=1:nk=1 "$INPUT" | head -n 1)
TRANSFER=${TRANSFER:-unknown}

# The old "whatsapp detail" command remains compatible and maps to Maximum.
if [ "$DESTINATION" = "whatsapp" ]; then
  if [ "$QUALITY" = "safe" ]; then
    DESTINATION="whatsapp-safe"
  else
    DESTINATION="whatsapp-max"
  fi
fi

case "$DESTINATION" in
  whatsapp-safe)
    PROFILE_LABEL="WhatsApp Safe HD (recommended)"
    TARGET_WIDTH=720
    TARGET_HEIGHT=1280
    CRF=18
    MAXRATE=4200k
    BUFSIZE=8400k
    AUDIO_BITRATE=128k
    H264_LEVEL=3.1
    AQ_STRENGTH=0.80
    SHARPEN_FILTER=""
    ;;
  whatsapp-max)
    PROFILE_LABEL="WhatsApp Maximum"
    TARGET_WIDTH=1080
    TARGET_HEIGHT=1920
    CRF=18
    MAXRATE=8000k
    BUFSIZE=16000k
    AUDIO_BITRATE=160k
    H264_LEVEL=4.1
    AQ_STRENGTH=0.85
    SHARPEN_FILTER=""
    ;;
  instagram)
    PROFILE_LABEL="Instagram Story / Reel"
    TARGET_WIDTH=1080
    TARGET_HEIGHT=1920
    AUDIO_BITRATE=160k
    H264_LEVEL=4.1
    AQ_STRENGTH=0.90
    SHARPEN_FILTER=",unsharp=5:5:0.05:3:3:0"
    case "$QUALITY" in
      detail)
    CRF=17
        MAXRATE=12000k
        BUFSIZE=24000k
        ;;
      balanced)
        CRF=19
        MAXRATE=8000k
        BUFSIZE=16000k
        ;;
    esac
    ;;
esac

COMMON_FILTER="scale=${TARGET_WIDTH}:${TARGET_HEIGHT}:force_original_aspect_ratio=decrease:flags=lanczos,pad=${TARGET_WIDTH}:${TARGET_HEIGHT}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,fps=30${SHARPEN_FILTER},format=yuv420p"

case "$TRANSFER" in
  smpte2084|arib-std-b67)
    if ! ffmpeg -hide_banner -filters 2>/dev/null | grep -q zscale; then
      echo "This HDR video needs an FFmpeg build containing zscale and tonemap." >&2
      exit 1
    fi
    VIDEO_FILTER="zscale=t=linear:npl=100,format=gbrpf32le,tonemap=tonemap=hable:desat=0,zscale=p=bt709:t=bt709:m=bt709:r=tv,$COMMON_FILTER"
    HDR_NOTE="HDR detected; converting safely to SDR/BT.709"
    ;;
  *)
    VIDEO_FILTER="$COMMON_FILTER"
    HDR_NOTE="SDR source detected"
    ;;
esac

echo "Clarity 4K conversion"
echo "Source: ${WIDTH:-unknown}x${HEIGHT:-unknown}, transfer: $TRANSFER"
echo "$HDR_NOTE"
echo "Profile: $PROFILE_LABEL"
echo "Target: ${TARGET_WIDTH}x${TARGET_HEIGHT}, H.264, 30 fps"
echo "This may take several minutes for a 4K video."

ffmpeg -hide_banner -y -i "$INPUT" \
  -map 0:v:0 -map '0:a?' -map_metadata -1 \
  -vf "$VIDEO_FILTER" \
  -c:v libx264 -preset slow -crf "$CRF" \
  -maxrate "$MAXRATE" -bufsize "$BUFSIZE" \
  -profile:v high -level:v "$H264_LEVEL" -pix_fmt yuv420p \
  -g 60 -keyint_min 60 -sc_threshold 0 \
  -x264-params "aq-mode=3:aq-strength=${AQ_STRENGTH}:deblock=-1,-1" \
  -c:a aac -b:a "$AUDIO_BITRATE" -ar 48000 \
  -movflags +faststart \
  "$OUTPUT"

echo
echo "Finished: $OUTPUT"
echo "Upload this exported MP4 from WhatsApp or Instagram."
