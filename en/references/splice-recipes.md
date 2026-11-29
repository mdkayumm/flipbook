# Splicing and speech instructions

`<segment-a>` is the first segment file, `<segment-b>` is the second segment file, and `<last-frame>` is the last-frame image taken from the first segment.

## Extracting the last frame

```sh
ffmpeg -y -v error -ss <cut-time> -i <segment-a> -frames:v 1 <last-frame>.png
```

## Splicing

First part: the still part of the first segment, up to the last-frame time.

```sh
ffmpeg -y -v error -ss <start> -t <length> -i <segment-a> \
  -vf "fps=24,scale=1104:832,format=yuv420p" \
  -c:v libx264 -preset fast -crf 18 -an /tmp/pA.mp4
```

Fast part: the pulling-out part of the second segment, sped up. In `setpts=PTS/<speed>`, a speed above 1 makes the video run faster.

```sh
ffmpeg -y -v error -ss 0 -t <length> -i <segment-b> \
  -vf "setpts=PTS/<speed>,fps=24,scale=1104:832,format=yuv420p" \
  -c:v libx264 -preset fast -crf 18 -an /tmp/pBf.mp4
```

Hold part: the still part at the end of the second segment, at normal speed.

```sh
ffmpeg -y -v error -ss <start> -t <length> -i <segment-b> \
  -vf "fps=24,scale=1104:832,format=yuv420p" \
  -c:v libx264 -preset fast -crf 18 -an /tmp/pBh.mp4
```

The three parts must total exactly 10 seconds. Only the first 8 seconds go into the book, so at the 8-second frame the object must be fully out and upright. Check that frame before splicing.

```sh
printf "file '/tmp/pA.mp4'\nfile '/tmp/pBf.mp4'\nfile '/tmp/pBh.mp4'\n" > /tmp/concat.txt
ffmpeg -y -v error -f concat -safe 0 -i /tmp/concat.txt -c:v copy /tmp/spliced.mp4
ffprobe -v error -show_entries format=duration -of csv=p=0 /tmp/spliced.mp4
```

## Adding speech

Make each spoken part a separate audio file, then place it with `adelay` in milliseconds.

```sh
ffmpeg -y -v error -i /tmp/spliced.mp4 \
  -i /tmp/speech-1.mp3 -i /tmp/speech-2.mp3 -i /tmp/speech-3.mp3 -i /tmp/speech-4.mp3 \
  -filter_complex "[1:a]adelay=<time1>:all=1[a1];[2:a]adelay=<time2>:all=1[a2];[3:a]adelay=<time3>:all=1[a3];[4:a]adelay=<time4>:all=1[a4];[a1][a2][a3][a4]amix=inputs=4:normalize=0,apad[aout]" \
  -map 0:v -map "[aout]" -c:v copy -c:a aac -b:a 192k -t 10 /tmp/final-video.mp4
```

## Checking the audio

Measure the volume in each speech window and in one silent window.

```sh
ffmpeg -v info -ss <time> -t <length> -i /tmp/final-video.mp4 \
  -af volumedetect -vn -f null /dev/null 2>&1 | grep mean_volume
```

Speech windows must be clearly louder than the silent window. A silent window is usually near -91 dB.

## Viewing a frame

```sh
ffmpeg -y -v error -ss <time> -i /tmp/final-video.mp4 -frames:v 1 /tmp/check.png
```
