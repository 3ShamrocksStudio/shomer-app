#!/usr/bin/env bash
# Shrinks the film parts, the sound and the stills, and prints them into the log as base64 (VIDB64 name n data),
# because the files cannot be fetched from GitHub's storage where they are read. (c) 2026 3Shamrocks Studio (Dave Markovich).
cd video-out || exit 0
mkdir -p send
for f in part1 part2; do
  [ -f $f.mp4 ] || continue
  ffprobe -hide_banner $f.mp4 2>&1 | grep -E 'Duration|Stream'
  ffmpeg -y -loglevel error -i $f.mp4 -vf "scale=720:-2,fps=30" -c:v libx264 -preset slow -crf 27 -pix_fmt yuv420p -an send/$f.mp4
done
[ -f audio.raw ] && ffmpeg -y -loglevel error -f s16le -ar 48000 -ac 2 -i audio.raw -c:a aac -b:a 96k send/audio.m4a
[ -f emu.wav ] && { ffprobe -hide_banner emu.wav 2>&1 | grep -E 'Duration|Stream'; ffmpeg -y -loglevel error -i emu.wav -c:a aac -b:a 96k send/audio.m4a; }
[ -f send/audio.m4a ] && ffmpeg -hide_banner -i send/audio.m4a -af volumedetect -f null - 2>&1 | grep -E 'mean_volume|max_volume'
for p in shots/*.png; do [ -f "$p" ] && ffmpeg -y -loglevel error -i "$p" -vf scale=540:-2 "send/shot-$(basename "$p")"; done
ls -la send
for t in marks.txt steps.log logcat-all.txt hits.txt parec.err; do [ -f $t ] && { echo "===== $t"; cat $t; }; done
for f in send/*; do n=$(basename "$f"); base64 -w 8000 "$f" | awk -v n="$n" '{print "VIDB64 " n " " NR " " $0}'; done
echo VIDB64-END
