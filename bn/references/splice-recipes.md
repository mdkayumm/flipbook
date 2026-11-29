# জোড়া দেওয়া ও কথা বসানোর নির্দেশ

`<খণ্ড-ক>` প্রথম খণ্ডের ফাইল, `<খণ্ড-খ>` দ্বিতীয় খণ্ডের ফাইল, `<শেষ-ফ্রেম>` প্রথম খণ্ড থেকে নেওয়া শেষ ফ্রেমের ছবি।

## শেষ ফ্রেম বের করা

```sh
ffmpeg -y -v error -ss <কাটার-সময়> -i <খণ্ড-ক> -frames:v 1 <শেষ-ফ্রেম>.png
```

## জোড়া দেওয়া

প্রথম অংশ: প্রথম খণ্ডের স্থির অংশ, শেষ ফ্রেমের সময় পর্যন্ত।

```sh
ffmpeg -y -v error -ss <শুরু> -t <দৈর্ঘ্য> -i <খণ্ড-ক> \
  -vf "fps=24,scale=1104:832,format=yuv420p" \
  -c:v libx264 -preset fast -crf 18 -an /tmp/pA.mp4
```

দ্রুত অংশ: দ্বিতীয় খণ্ডের বের করার অংশ, গতি বাড়িয়ে। `setpts=PTS/<গতি>`-তে গতি ১-এর বেশি হলে ভিডিও দ্রুত চলে।

```sh
ffmpeg -y -v error -ss 0 -t <দৈর্ঘ্য> -i <খণ্ড-খ> \
  -vf "setpts=PTS/<গতি>,fps=24,scale=1104:832,format=yuv420p" \
  -c:v libx264 -preset fast -crf 18 -an /tmp/pBf.mp4
```

ধরে রাখার অংশ: দ্বিতীয় খণ্ডের শেষের স্থির অংশ, সাধারণ গতিতে।

```sh
ffmpeg -y -v error -ss <শুরু> -t <দৈর্ঘ্য> -i <খণ্ড-খ> \
  -vf "fps=24,scale=1104:832,format=yuv420p" \
  -c:v libx264 -preset fast -crf 18 -an /tmp/pBh.mp4
```

তিন অংশের মোট দৈর্ঘ্য ঠিক ১০ সেকেন্ড হতে হবে। বইয়ে শুধু প্রথম ৮ সেকেন্ড যায়, তাই ৮ সেকেন্ডের ফ্রেমে জিনিস পুরো বের হওয়া ও খাড়া থাকতে হবে। জোড়া দেওয়ার আগে ওই সময়ের ফ্রেম দেখে নাও।

```sh
printf "file '/tmp/pA.mp4'\nfile '/tmp/pBf.mp4'\nfile '/tmp/pBh.mp4'\n" > /tmp/concat.txt
ffmpeg -y -v error -f concat -safe 0 -i /tmp/concat.txt -c:v copy /tmp/spliced.mp4
ffprobe -v error -show_entries format=duration -of csv=p=0 /tmp/spliced.mp4
```

## কথা বসানো

প্রতিটি কথার অংশ আলাদা শব্দ ফাইলে বানাও, তারপর `adelay`-তে মিলিসেকেন্ডে সময় দিয়ে বসাও।

```sh
ffmpeg -y -v error -i /tmp/spliced.mp4 \
  -i /tmp/kotha-1.mp3 -i /tmp/kotha-2.mp3 -i /tmp/kotha-3.mp3 -i /tmp/kotha-4.mp3 \
  -filter_complex "[1:a]adelay=<সময়১>:all=1[a1];[2:a]adelay=<সময়২>:all=1[a2];[3:a]adelay=<সময়৩>:all=1[a3];[4:a]adelay=<সময়৪>:all=1[a4];[a1][a2][a3][a4]amix=inputs=4:normalize=0,apad[aout]" \
  -map 0:v -map "[aout]" -c:v copy -c:a aac -b:a 192k -t 10 /tmp/final-video.mp4
```

## শব্দ যাচাই

প্রতিটি কথার জানালায় ও একটি নীরব জানালায় শব্দ মাপো।

```sh
ffmpeg -v info -ss <সময়> -t <দৈর্ঘ্য> -i /tmp/final-video.mp4 \
  -af volumedetect -vn -f null /dev/null 2>&1 | grep mean_volume
```

কথার জানালার মান নীরব জানালার চেয়ে স্পষ্ট বেশি হতে হবে। নীরব জানালায় সাধারণত -৯১ ডেসিবেলের কাছাকাছি থাকে।

## ফ্রেম দেখা

```sh
ffmpeg -y -v error -ss <সময়> -i /tmp/final-video.mp4 -frames:v 1 /tmp/check.png
```
