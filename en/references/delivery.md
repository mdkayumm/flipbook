# Delivery and versioning rules

## Versioned file names

Put the version number in every delivered file name. Example: video-version-6.mp4, flip-preview-version-6.mp4, 152-pages-version-6.pdf, 38-sheets-version-6.pdf, cover-version-6.pdf, guide-version-6.pdf, verification-version-6.txt, frames-version-6.zip.

## One current folder

- Make a separate folder per order, with the order date and story name in the folder name.
- Removing an older version's folder needs the user's explicit instruction.
- Never remove a different story's folder without being asked, because those are separate pieces of work.
- After uploading, read the folder's file list back and match names and counts.

## Check it yourself before delivering

- The whole video: no jump at the start, smooth splice point, every gesture separate, pulling out step by step, object orientation unchanged, face clear in the last frame.
- Pages: page 1, a middle page, the first message page, the last page, sheet 1, the cover.
- Preview: a frame at the same time is as large as the original video, and the preview has audio.
- Verification report: page count, numbers, sheet formula, last-frame stillness.

## Completion message

In the completion message, write: what was fixed, what limits remain (such as the lip-sync limit), the link to the single delivery folder, and ask the user to print it and report whether the pictures are fine and whether they run backwards.

## Uploading in this environment

In the environment where this workflow was built, files were uploaded to Google Drive with `/opt/hatch/bin/hatch_gws_cli`, with the version number in each file name and the real folder id in place of `<folder_id>`. In another environment, use the user's preferred delivery location. The Drive commands are not mandatory.
