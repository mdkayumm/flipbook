# Romantic Flipbook: From Cartoon Video to Printed Book

The full method for turning a romantic cartoon video into a paper-printed flipbook. It covers making the video, adding speech, building the page and sheet print files, verifying, and delivering.

## Agree the story and print rules first

- Take the timing of every scene from the user and write it down before starting work.

- Make the character image first and get the user's approval, then make the video. Do not make the video without approval.

- Only one adult character stays on screen, never two. The character looks at the camera and gives directly to the viewer.

- The art style is bright flat 2D cartoon, thick clear outline, flat colour. Do not use a blurry or 3D look.

- The background is one flat colour, usually pure white. Keep body proportions and movement natural and realistic.

- Agree the print numbers before starting: video length, frames per second, total frames, total pages, number of sheets, cells per sheet, the final message text, and the cover text.

- Derive the page count like this: total pages equal total frames plus white pages. Derive the sheet formula like this: page number equals cell number minus one, times the number of sheets, plus the sheet number. Recompute the numbers for every new story, never copy the previous story's numbers.

- Make only samples until the user prints one and says it is fine. When something is unclear, ask instead of guessing.

## Make the video: two segments spliced together

- In the first segment, make the gestures and sitting scene. Keep the hands empty and never show the gift object in this segment.

- Start the second segment from the first segment's last frame. The hand goes inside the clothing, then slowly pulls the object out. The pulling out must be shown step by step, never appearing suddenly.

- Keep the gift object's orientation the same from the first moment it emerges until the end. An upright object stays upright, never tilts, rotates, or flips.

- Keep the camera still from the very first frame. Finish the final zoom before the motion part ends, so the face and the object stay clear in the book's last frame.

- The splice rules live in `references/splice-recipes.md`. The first segment's last frame and the second segment's first frame must be the same image, or the splice point will jump.

- Verify the video by watching the whole video, not a single still. Watch the first two seconds at 0.25 second intervals, and cut the unstable head if a frame suddenly grows or shrinks.

- Check that every gesture is separate and clear. Check that the pulling out is gradual. Check that the object's orientation is the same in every frame.

- When a segment is bad, remake only that segment and keep the good one.

## Add the speech

- Video generation tools cannot speak Bengali with lip sync. So make the speech in a separate voice and place it at the right times.

- Match every spoken part to its gesture time. Make each spoken part a separate audio file and place it with `adelay`, as shown in `references/splice-recipes.md`.

- Measure audibility in every speech window with `volumedetect`. Speech windows must be clearly louder than the silent parts.

- Tell the user the truth: the lips will not match the words perfectly, because that is a tool limit.

## Build the print files

- Build the print files with `scripts/flipbook_propose.py`. Its usage rules are written at the top of the file.

- The image fills the whole frame, as large as the original video. Never shrink the image with a white border.

- The program builds the page PDF, the sheet PDF, the cover, the guide, the frame folder, the flip preview, and the verification report. When the numbers differ, change the program's constants, never guess.

- Build the flip preview from full-frame images, and put the video's audio in the preview when the video has audio.

- Page 1 sits directly under the front cover. When the printed pictures run backwards, the order-reversing switch is the program's `--reverse`.

- The final message goes on the still-frame pages, on the white strip at the bottom of the image, not inside the video. The message must not cover the face, hands, or gift object.

## Verify and deliver

- Before delivering, check all of this yourself: no jump at the start or the splice point, every gesture separate, pulling out step by step, object orientation unchanged, face clear in the last frame.

- Look at page 1, one middle page, the first message page, the last page, sheet 1, and the cover. Check the verification report for missing or doubled page numbers.

- Compare a preview frame with a video frame at the same time to confirm the preview is as large as the original video. Measure whether the preview has audio.

- Put the version number in every delivered file name, so earlier and later versions stay distinguishable.

- Removing an older version's folder needs the user's explicit instruction. Never remove a different story's folder without being asked.

- In the completion message, say what was fixed, what limits remain, the link to the single delivery folder, and ask the user to print it and report whether the pictures are fine and whether they run backwards.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- When a single-segment video is already right in every way, use that one segment and skip the splice.

- When lip sync matters more, use a silent video with a written message, and disclose the limit in advance.

- Before changing the print numbers, write the new calculation down and get the user's approval.
