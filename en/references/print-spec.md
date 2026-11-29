# Print rules checklist

Agree every item below with the user and write it down before starting work. The numbers are an example, recompute them for every story.

- Video length: 10 seconds. Motion part: the first 8 seconds. The last 2 seconds are still.
- Frames per second: 15. Motion frames: 120. Total frames: 150.
- Total pages: 152 (150 frame pages and 2 white pages).
- Page size: 12.5 x 7.5 cm, 300 DPI. A 2.5 cm white grip on the left.
- Page number: Bengali digits in the original workflow, bold black, 8 pt, 7 to 12 mm from the left edge, mid-height. Use the script's digits for the target language.
- Stair mark: black, 3 x 3 mm, 3 mm in from the left edge. Step equals the remainder of (page number minus 1) divided by 10, plus 1. The first step is 5 mm from the top, each step 6 mm lower.
- Sheets: 38, A4 landscape, 4 cells per sheet (cells 1 and 2 on the top row, cells 3 and 4 on the bottom row).
- Sheet formula: page number equals cell number minus one, times 38, plus the sheet number.
- Each sheet header shows the sheet number and the page numbers, and the footer shows the cutting and stacking instruction.
- Final message: on the still-frame pages (pages 121 to 150 in this example), on the white strip at the bottom of the image, without covering the face or the object.
- Cover: a separate A4 landscape sheet, front and back 12.5 x 7.5 cm each, for 250 GSM card. The front has the large heading, the name area, the flip instruction, and an arrow. The back has the empty QR square and the scan instruction.
- Page 1 sits directly under the front cover.
- The image fills the whole frame, as large as the original video.

## Running the program

```sh
cd ~/workspace/flipbook
./venv/bin/python scripts/flipbook_propose.py --video <video> \
  --message "<final message>" --cover-name "<cover name or empty>" \
  --order-name "<order name>" --output-dir <folder>
```

The program builds: the 152-page PDF, the 38-sheet PDF, the cover, the guide, the frame folder, the flip preview, and the verification report.

## What the verification report must show

- Exactly 152 pages, with page numbers 1 to 152, no gaps or duplicates.
- The sheet formula matches on every sheet.
- The last 30 frames are exactly the same image.
- Sharpness is high enough, and the edge figures show whether the face or object is cut off.
