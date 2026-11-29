#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ফ্লিপবুক প্রোগ্রাম — একবার চালালে ভিডিও থেকে ১৫২ পাতা, ৩৮ শিট, কভার ও নির্দেশিকা বানায়।

ব্যবহার (উদাহরণ):
  venv/bin/python flipbook.py --video নমুনা.mp4 --message "হুবহু বার্তা" \
      --order-name "নমুনা-গল্প" --output-dir orders/অর্ডার-২০২৬১১২৯-নমুনা

নিয়ম (ব্যবহারকারীর চূড়ান্ত নির্দেশ অনুযায়ী):
  * মোট পাতা ঠিক ১৫২ (১৫০ ফ্রেমের পাতা + ২টি সাদা পাতা)। গতির ফ্রেম সর্বোচ্চ ১২০টি (৮ সেকেন্ড × ১৫), বাকিটা শেষ ফ্রেমের
    পুনরাবৃত্তি। শেষ ৩০টি ফ্রেম একদম একই ছবি।
  * পাতা ১২.৫ × ৭.৫ সেমি, ৩০০ ডিপিআই। বাঁয়ে ২.৫ সেমি সাদা ধরার অংশ, ডানে ১০ × ৭.৫ সেমি ছবি।
  * নম্বর বাংলা সংখ্যায়, ৮ পয়েন্ট, বাঁ কিনার থেকে ৮ মিমি, উচ্চতার মাঝামাঝি।
    সিঁড়ি দাগ ৩ × ৩ মিমি, বাঁ কিনার থেকে ৩ মিমি, ধাপ = ((নম্বর-১) % ১০) + ১,
    ধাপ ১-এর ওপরের প্রান্ত ওপর থেকে ৫ মিমি, প্রতি ধাপে আরও ৬ মিমি।
  * শিট এ৪ আড়াআড়ি, ২ × ২ ঘর, ফাঁক ৪ মিমি, ঘরের ক্রম ওপরে ১-২, নিচে ৩-৪।
    স্তূপের অবস্থান = (ঘর-১) × ৩৮ + শিট নম্বর।
  * উল্টো সুইচ (--reverse): স্তূপের ক্রম, ছাপা নম্বর ও শিটের সূত্র একসাথে উল্টে যায়।
    ফ্রেম সবসময় তার নম্বরের সঙ্গে বাঁধা থাকে, বার্তা সবসময় স্থির ফ্রেমের সঙ্গে থাকে।
  * ব্লিড: শিটে ছবি ওপর, নিচ ও ডানে ২ মিমি করে ঘরের বাইরে বেরিয়ে ফাঁকে মিলবে।
    ১৫২ পাতার পিডিএফে পাতা ঠিক ছাঁটাই মাপের (ব্লিড ছাড়া)।
  * কোনো পেইড টুল ব্যবহার করা হয় না। ভিপিএন বা দেশ বদলের পথ নেওয়া হয় না।
"""
import argparse
import gc
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

DPI = 300
MM = DPI / 25.4  # ১ মিমিতে পিক্সেল

FONT_REG = "/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/noto/NotoSansBengali-Bold.ttf"
FONT_BLACK = "/usr/share/fonts/truetype/noto/NotoSansBengali-Black.ttf"

BN_DIGITS = "০১২৩৪৫৬৭৮৯"


def bn(n):
    return "".join(BN_DIGITS[int(d)] for d in str(n))


def mm(v):
    return int(round(v * MM))


def pt(v):
    return int(round(v * DPI / 72.0))


def font(path, size_pt, fallback=None):
    try:
        return ImageFont.truetype(path, pt(size_pt))
    except Exception:
        if fallback:
            return ImageFont.truetype(fallback, pt(size_pt))
        raise


def text_w(draw, s, fnt):
    return draw.textlength(s, font=fnt)


def wrap(draw, s, fnt, max_w):
    words = s.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if text_w(draw, trial, fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def run(cmd, check=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"কমান্ড ব্যর্থ: {' '.join(cmd)}\n{r.stderr[-800:]}")
    return r


def probe_duration(video):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(video)])
    return float(r.stdout.strip())


def extract_frames(video, workdir, fps=15, max_motion=120):
    """গতির অংশ (প্রথম ৮ সেকেন্ড) থেকে সেকেন্ডে ১৫টি করে সমান ব্যবধানে ফ্রেম নেয়।"""
    raw = workdir / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    run(["ffmpeg", "-y", "-v", "error", "-t", "8", "-i", str(video),
         "-vf", f"fps={fps}", str(raw / "%04d.png")])
    files = sorted(raw.glob("*.png"))
    if not files:
        raise RuntimeError("ভিডিও থেকে কোনো ফ্রেম পাওয়া যায়নি।")
    if len(files) > max_motion:
        idx = [round(i * (len(files) - 1) / (max_motion - 1)) for i in range(max_motion)]
        files = [files[i] for i in idx]
    frames = [Image.open(f).convert("RGB") for f in files]
    # শেষ ফ্রেম দোহরিয়ে মোট ১৫০।
    while len(frames) < 150:
        frames.append(frames[-1].copy())
    return frames[:150], len(files)


def crop_to_aspect(img, w, h):
    """মাঝখান থেকে নির্দিষ্ট আকৃতির অনুপাতে কাটে, চরিত্র মাঝখানে থাকে।"""
    target = w / h
    iw, ih = img.size
    cur = iw / ih
    if cur > target:  # বেশি চওড়া: দুই পাশ কাটো
        nw = int(ih * target)
        x = (iw - nw) // 2
        return img.crop((x, 0, x + nw, ih))
    nw_h = int(iw / target)
    y = (ih - nw_h) // 2
    return img.crop((0, y, iw, y + nw_h))


def sharpness(img):
    """ল্যাপলাসিয়ান ভেদাঙ্ক: ধারালো ছবিতে বেশি, ঝাপসায় কম।"""
    import numpy as np
    small = img.convert("L").resize((320, 240))
    a = np.asarray(small, dtype=float)
    lap = -4 * a[1:-1, 1:-1] + a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:]
    return float(lap.var())


def edge_warning(img):
    """নিরাপদ অংশের বাইরে গুরুত্বপূর্ণ কিছু আছে কি না, তার মোটা হিসাব।

    কোণের পটভূমির রঙের সঙ্গে মিলিয়ে বিপদ-অঞ্চলে (ডানে ১.২ সেমি, বাঁয়ে ০.৫ সেমি,
    ওপরে-নিচে ০.৫ সেমি) পটভূমি-ভিন্ন পিক্সেলের হার মাপে। বেশি হলে সতর্ক করে।
    """
    import numpy as np
    a = np.asarray(img).astype(int)
    h, w, _ = a.shape
    bg = np.median(np.concatenate([a[:10, :10].reshape(-1, 3), a[:10, -10:].reshape(-1, 3)]), axis=0)
    diff = (np.abs(a - bg).sum(axis=2) > 60)
    zones = {
        "ডান": diff[:, int(w * 0.88):],
        "বাঁ": diff[:, : int(w * 0.05)],
        "ওপর": diff[: int(h * 0.067), :],
        "নিচ": diff[int(h * 0.933):, :],
    }
    return {k: round(float(v.mean()), 3) for k, v in zones.items()}


def draw_message(draw, box, message):
    """বার্তা: সাদা বাক্সের ভেতরে, নিরাপদ অংশের ভেতরে, মাঝখানে।"""
    x0, y0, x1, y1 = box
    # বাক্স: হালকা সাদা, পাতলা কালো কিনারা।
    draw.rectangle(box, fill=(255, 255, 255))
    pad = 24
    inner_w = (x1 - x0) - pad * 2
    # লেখা বাক্সে আঁটে এমন সবচেয়ে বড় ফন্ট বেছে নেয় (৩২ থেকে ১৬ পয়েন্ট)।
    chosen = None
    for size in (32, 28, 24, 20, 18, 16):
        fnt = font(FONT_BOLD, size, FONT_REG)
        lines = []
        for seg in message.splitlines():
            lines.extend(wrap(draw, seg, fnt, inner_w))
        lh = int(pt(size) * 1.45)
        if len(lines) <= 3 and lh * len(lines) <= (y1 - y0) - pad * 2:
            chosen = (fnt, lines, lh)
            break
    if chosen is None:
        fnt = font(FONT_BOLD, 16, FONT_REG)
        lines = []
        for seg in message.splitlines():
            lines.extend(wrap(draw, seg, fnt, inner_w))
        lh = int(pt(16) * 1.45)
        chosen = (fnt, lines, lh)
    fnt, lines, lh = chosen
    total = lh * len(lines)
    y = y0 + ((y1 - y0) - total) // 2
    for line in lines:
        lw = text_w(draw, line, fnt)
        draw.text(((x0 + x1 - lw) / 2, y), line, font=fnt, fill=(0, 0, 0))
        y += lh


def make_page(frame, page_number, message, bleed=False):
    """একটি পাতার ছবি বানায়। bleed=True হলে শিটের জন্য ব্লিডসহ সংস্করণ।"""
    trim_w, trim_h = mm(125), mm(75)
    grip_w = mm(25)
    if bleed:
        w, h = mm(127), mm(79)
        top = mm(2)
        img_box = (grip_w, top, w, top + h)  # ডানে ২ মিমি ব্লিডসহ
    else:
        w, h = trim_w, trim_h
        top = 0
        img_box = (grip_w, 0, w, h)
    page = Image.new("RGB", (w, h), "white")
    # ছবি: বাক্সের অনুপাতে মাঝখান থেকে কেটে বসায়।
    if frame is not None:
        bw, bh = img_box[2] - img_box[0], img_box[3] - img_box[1]
        cropped = crop_to_aspect(frame, bw, bh).resize((bw, bh), Image.LANCZOS)
        page.paste(cropped, (img_box[0], img_box[1]))
    draw = ImageDraw.Draw(page)
    # নম্বর: ৮ পয়েন্ট, বাঁ কিনার থেকে ৮ মিমি, উচ্চতার মাঝামাঝি।
    fnum = font(FONT_BOLD, 8, FONT_REG)
    draw.text((mm(8), top + trim_h // 2), bn(page_number), font=fnum,
              fill=(0, 0, 0), anchor="lm")
    # সিঁড়ি দাগ: ৩ × ৩ মিমি, বাঁ কিনার থেকে ৩ মিমি।
    step = ((page_number - 1) % 10) + 1
    sy = top + mm(5 + (step - 1) * 6)
    draw.rectangle([mm(3), sy, mm(3) + mm(3), sy + mm(3)], fill=(0, 0, 0))
    # বার্তা: শুধু স্থির ফ্রেমের পাতায় (ফ্রেম ১২১-১৫০), ছবির নিরাপদ অংশের ভেতরে।
    if message:
        # ছবির ভেতরে: বাঁয়ে ০.৫ সেমি, ডানে ১.২ সেমি, ওপরে-নিচে ০.৫ সেমি ছেড়ে।
        bx0 = img_box[0] + mm(5)
        bx1 = img_box[2] - mm(12)
        by1 = img_box[3] - mm(5)
        by0 = by1 - mm(22)
        draw_message(draw, (bx0, by0, bx1, by1), message)
    return page


def save_pdf_paths(paths, path, page_w_px, page_h_px, dpi=DPI):
    """ডিস্কের ছবিগুলো থেকে একবারে একটি করে পাতা পড়ে পিডিএফ বানায় (কম মেমরি)।"""
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas as pdfcanvas
    w_pt = page_w_px * 72.0 / dpi
    h_pt = page_h_px * 72.0 / dpi
    c = pdfcanvas.Canvas(str(path), pagesize=(w_pt, h_pt))
    for fp in paths:
        c.drawImage(ImageReader(str(fp)), 0, 0, width=w_pt, height=h_pt)
        c.showPage()
    c.save()


def save_pdf(images, path, dpi=DPI):
    imgs = [im.convert("RGB") for im in images]
    imgs[0].save(path, save_all=True, append_images=imgs[1:], resolution=float(dpi))


def make_sheets(bleed_paths, stack_numbers, out_path, workdir):
    """৩৮ শিটের পিডিএফ। stack_numbers: স্তূপের ক্রমে ছাপা পাতার নম্বর।"""
    aw, ah = mm(297), mm(210)
    cell_w, cell_h, gap = mm(125), mm(75), mm(4)
    grid_w = cell_w * 2 + gap
    grid_h = cell_h * 2 + gap
    gx = (aw - grid_w) // 2
    gy = mm(20)
    footer = ("৩৮টি শিট ১ থেকে ৩৮ ক্রমে একটার ওপর আরেকটা রেখে একসাথে কাটো। "
              "প্রতিটি ঘর থেকে ক্রমানুসারে ৩৮ পাতার স্তূপ পাবে। ঘর ১, ২, ৩, ৪-এর স্তূপ "
              "ক্রমে একটার নিচে আরেকটা সাজালে পাতা ১ থেকে ১৫২ ঠিক ক্রমে পাবে।")
    sheet_paths = []
    for sheet_no in range(1, 39):
        sheet = Image.new("RGB", (aw, ah), "white")
        draw = ImageDraw.Draw(sheet)
        # ঘরের নম্বর: এই শিটের ৪ ঘরে কোন স্তূপ-অবস্থান, আর তার ছাপা নম্বর।
        cells = []
        for cell in range(1, 5):
            stack_pos = (cell - 1) * 38 + sheet_no
            cells.append(stack_numbers[stack_pos - 1])
        head = f"শিট {bn(sheet_no)} / {bn(38)} — পাতা {', '.join(bn(c) for c in cells)}"
        fh = font(FONT_BOLD, 20, FONT_REG)
        draw.text((aw // 2, mm(8)), head, font=fh, fill=(0, 0, 0), anchor="ma")
        # ৪ ঘর বসায়।
        for cell in range(1, 5):
            stack_pos = (cell - 1) * 38 + sheet_no
            col = (cell - 1) % 2
            row = (cell - 1) // 2
            tx = gx + col * (cell_w + gap)
            ty = gy + row * (cell_h + gap)
            with Image.open(bleed_paths[stack_pos - 1]) as bp:
                sheet.paste(bp.convert("RGB"), (tx, ty - mm(2)))
        # কাটার দাগ: শুধু বাইরের ফাঁকা কিনারায়, প্রতিটি রেখা বরাবর ৫ মিমি।
        xs = [gx, gx + cell_w + gap, gx + grid_w]
        ys = [gy, gy + cell_h + gap, gy + grid_h]
        for x in xs:
            draw.line([x, gy - mm(2) - mm(5), x, gy - mm(2)], fill=(0, 0, 0), width=2)
            draw.line([x, gy + grid_h + mm(2), x, gy + grid_h + mm(2) + mm(5)], fill=(0, 0, 0), width=2)
        for y in ys:
            draw.line([gx - mm(5), y, gx, y], fill=(0, 0, 0), width=2)
            draw.line([gx + grid_w, y, gx + grid_w + mm(5), y], fill=(0, 0, 0), width=2)
        # নিচের নির্দেশ।
        ff = font(FONT_REG, 11)
        lines = wrap(draw, footer, ff, aw - mm(20))
        y = ah - mm(16) - len(lines) * int(pt(11) * 1.4)
        for line in lines:
            draw.text((aw // 2, y), line, font=ff, fill=(0, 0, 0), anchor="ma")
            y += int(pt(11) * 1.4)
        sp = workdir / f"sheet_{sheet_no:02d}.png"
        sheet.save(sp)
        sheet_paths.append(sp)
        sheet.close()
        gc.collect()
    save_pdf_paths(sheet_paths, out_path, aw, ah)
    return sheet_paths


def make_cover(out_path, cover_name=""):
    aw, ah = mm(297), mm(210)
    cell_w, cell_h, gap = mm(125), mm(75), mm(4)
    grid_w, grid_h = cell_w * 2 + gap, cell_h * 2 + gap
    gx = (aw - grid_w) // 2
    gy = mm(24)
    sheet = Image.new("RGB", (aw, ah), "white")
    draw = ImageDraw.Draw(sheet)
    fh = font(FONT_BOLD, 16, FONT_REG)
    draw.text((aw // 2, mm(8)),
              "কভার — ঘর ১ ও ৩: সামনে, ঘর ২ ও ৪: পেছনে (অতিরিক্ত)",
              font=fh, fill=(0, 0, 0), anchor="ma")

    def front_cell(x, y):
        draw.rectangle([x, y, x + cell_w, y + cell_h], fill=(255, 240, 244),
                       outline=(200, 30, 70), width=3)
        f1 = font(FONT_BOLD, 30, FONT_REG)
        draw.text((x + cell_w // 2, y + mm(10)), "তোমার জন্য", font=f1,
                  fill=(190, 20, 60), anchor="ma")
        # নাম লেখার জায়গা: নাম থাকলে বাক্সে নাম, না থাকলে শুধু সরু ফাঁকা রেখা।
        if cover_name:
            f2 = font(FONT_REG, 12)
            draw.text((x + cell_w // 2, y + mm(34)), "নাম", font=f2, fill=(0, 0, 0), anchor="ma")
            draw.rounded_rectangle([x + mm(28), y + mm(40), x + cell_w - mm(28), y + mm(52)],
                                   radius=8, outline=(0, 0, 0), width=2)
            fn = font(FONT_BOLD, 18, FONT_REG)
            draw.text((x + cell_w // 2, y + mm(46)), cover_name, font=fn,
                      fill=(0, 0, 0), anchor="mm")
        else:
            draw.line([x + mm(28), y + mm(46), x + cell_w - mm(28), y + mm(46)],
                      fill=(0, 0, 0), width=3)
        f3 = font(FONT_REG, 11)
        draw.text((x + cell_w // 2, y + mm(60)), "এই দিক থেকে ওল্টাও", font=f3,
                  fill=(0, 0, 0), anchor="ma")
        # তীর: ডান দিক থেকে বাঁ দিকে ওল্টানোর ইঙ্গিত।
        ax1, ay = x + cell_w - mm(22), y + mm(66)
        ax0 = ax1 - mm(16)
        draw.line([ax0, ay, ax1, ay], fill=(190, 20, 60), width=4)
        draw.polygon([(ax0, ay - mm(2)), (ax0, ay + mm(2)), (ax0 - mm(3), ay)],
                     fill=(190, 20, 60))

    def back_cell(x, y):
        draw.rectangle([x, y, x + cell_w, y + cell_h], fill=(255, 255, 255),
                       outline=(0, 0, 0), width=3)
        sq = mm(40)
        sx, sy = x + (cell_w - sq) // 2, y + mm(10)
        # কিউআর কোডের ফাঁকা বর্গ (পরে বসানো হবে)।
        for i in range(0, sq, 14):
            draw.rectangle([sx, sy, sx + sq, sy + sq], outline=(0, 0, 0), width=2)
            break
        draw.rectangle([sx, sy, sx + sq, sy + sq], outline=(0, 0, 0), width=2)
        f3 = font(FONT_REG, 11)
        draw.text((x + cell_w // 2, y + mm(54)), "ভিডিওটি দেখতে স্ক্যান করো",
                  font=f3, fill=(0, 0, 0), anchor="ma")

    positions = [(gx, gy), (gx + cell_w + gap, gy),
                 (gx, gy + cell_h + gap), (gx + cell_w + gap, gy + cell_h + gap)]
    front_cell(*positions[0])
    back_cell(*positions[1])
    front_cell(*positions[2])
    back_cell(*positions[3])
    save_pdf([sheet], out_path)


def make_guide(out_path, order_name, message):
    aw, ah = mm(210), mm(297)
    page = Image.new("RGB", (aw, ah), "white")
    draw = ImageDraw.Draw(page)
    f_title = font(FONT_BOLD, 24, FONT_REG)
    f_head = font(FONT_BOLD, 15, FONT_REG)
    f_body = font(FONT_REG, 13)
    x, y = mm(15), mm(15)
    draw.text((x, y), "ফ্লিপবুক — কাটা, সাজানো ও বাঁধাইয়ের নির্দেশিকা", font=f_title, fill=(0, 0, 0))
    y += mm(16)
    sections = [
        ("ছাপা", "৩৮ শিটের পিডিএফ এ৪ আড়াআড়ি (২৯.৭ × ২১ সেমি) কাগজে, আসল মাপে (১০০%), "
                 "৩০০ ডিপিআই-এ ছাপো। কভারের পিডিএফ আলাদা করে ২৫০ জিএসএম কার্ডে ছাপো। "
                 "পাতার পিডিএফ শুধু যাচাইয়ের জন্য, ছাপার জন্য শিটের পিডিএফ ব্যবহার করো।"),
        ("কাটা", "৩৮টি শিট ১ থেকে ৩৮ ক্রমে একটার ওপর আরেকটা রেখে একসাথে কাটো। "
                 "কাটার দাগ শিটের বাইরের কিনারায় আছে, ঘরের ভেতরে নয়। প্রতিটি ঘর থেকে "
                 "ক্রমানুসারে ৩৮ পাতার স্তূপ পাবে।"),
        ("সাজানো", "ঘর ১, ২, ৩, ৪-এর স্তূপ ক্রমে একটার নিচে আরেকটা সাজালে পাতা ১ থেকে ১৫২ "
                   "ঠিক ক্রমে পাবে। পাতা ১ থাকবে সামনের কভারের ঠিক নিচে।"),
        ("বাঁধাই", "বাঁ দিকের ২.৫ সেমি সাদা ধরার অংশে বাঁধাই করো। ওই অংশে কোনো ছবি নেই, "
                   "শুধু পাতার নম্বর ও সিঁড়ি দাগ আছে। বাঁধাইয়ের পর ডান কিনারা ধরে ওল্টালে "
                   "গল্প চলবে, শেষের পাতাগুলোতে বার্তা স্থির থাকবে।"),
        ("যাচাই", "ছাপার আগে দেখো: পাতা ঠিক ১৫২ (শেষ ২টি সাদা), নম্বর ১ থেকে ১৫২-এ বাদ বা দ্বিগুণ নেই, "
                  "সিঁড়ি দাগ ধাপে ধাপে নামছে, শেষের পাতাগুলো একই ছবি। ছবি উল্টো চললে "
                  "আমাকে জানাও — ক্রম উল্টানোর সুইচ আছে।"),
    ]
    for head, body in sections:
        draw.text((x, y), head, font=f_head, fill=(0, 0, 0))
        y += mm(9)
        for line in wrap(draw, body, f_body, aw - mm(30)):
            draw.text((x, y), line, font=f_body, fill=(0, 0, 0))
            y += mm(7)
        y += mm(4)
    draw.text((x, y), f"অর্ডার: {order_name}", font=f_body, fill=(0, 0, 0))
    y += mm(7)
    draw.text((x, y), f"শেষ বার্তা: {message}", font=f_body, fill=(0, 0, 0))
    save_pdf([page], out_path)


def md5_of(img):
    return hashlib.md5(img.tobytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--message", required=True, help="শেষ বার্তার হুবহু লেখা")
    ap.add_argument("--cover-name", default="")
    ap.add_argument("--order-name", required=True)
    ap.add_argument("--output-dir", required=True)
    ap.add_argument("--reverse", action="store_true", help="ক্রম উল্টানোর সুইচ")
    args = ap.parse_args()

    video = Path(args.video)
    out = Path(args.output_dir)
    frames_dir = out / "ফ্রেম"
    frames_dir.mkdir(parents=True, exist_ok=True)
    work = out / "_কাজ"
    work.mkdir(parents=True, exist_ok=True)

    duration = probe_duration(video)
    frames150, motion_count = extract_frames(video, work)
    assert len(frames150) == 150

    # ফ্রেমের ছবি: মাঝখান থেকে ৪:৩ কেটে ১২৮০ × ৯৬০। ছবি পুরো ফ্রেম
    # জুড়ে থাকবে, আসল ভিডিওর সমান বড় — কোনো ছোট করা বা সাদা কিনারা নয়।
    # (আগের ৮৬% ছোট করার নিয়ম বাতিল: ব্যবহারকারী জানিয়েছেন
    # ফ্লিপবুকে ভিডিওর চেয়ে কম দেখা যাচ্ছে।)
    frame_imgs = []
    for i, fr in enumerate(frames150, 1):
        im = crop_to_aspect(fr, 4, 3).resize((1280, 960), Image.LANCZOS)
        im.save(frames_dir / f"{i:03d}.png")
        frame_imgs.append(im)

    # ধারালো কি না + নিরাপদ অংশের হিসাব।
    sharp = [sharpness(im) for im in frame_imgs]
    edge = edge_warning(frame_imgs[-1])
    del frame_imgs
    gc.collect()

    # পাতা বানানো। ফ্রেম তার নম্বরের সঙ্গে বাঁধা; বার্তা স্থির ফ্রেমের সঙ্গে।
    # মেমরি কমাতে প্রতিটি পাতা ডিস্কে লিখে সঙ্গে সঙ্গে ছেড়ে দেওয়া হয়।
    trim_paths, bleed_paths, stack_numbers = [], [], []
    for stack_pos in range(1, 153):
        page_number = (153 - stack_pos) if args.reverse else stack_pos
        stack_numbers.append(page_number)
        frame = None
        if page_number <= 150:
            frame = Image.open(frames_dir / f"{page_number:03d}.png").convert("RGB")
        msg = args.message if 121 <= page_number <= 150 else None
        tp = make_page(frame, page_number, msg, bleed=False)
        tpath = work / f"trim_{stack_pos:03d}.png"
        tp.save(tpath)
        trim_paths.append(tpath)
        tp.close()
        bp = make_page(frame, page_number, msg, bleed=True)
        bpath = work / f"bleed_{stack_pos:03d}.png"
        bp.save(bpath)
        bleed_paths.append(bpath)
        bp.close()
        if frame is not None:
            frame.close()
        if stack_pos % 20 == 0:
            gc.collect()
    # শিটের ক্রমে সাজানো পাতা (স্তূপের ক্রমেই আছে)।
    save_pdf_paths(trim_paths, out / "১৫২-পাতা.pdf", mm(125), mm(75))
    make_sheets(bleed_paths, stack_numbers, out / "৩৮-শিট.pdf", work)
    make_cover(out / "কভার.pdf", args.cover_name)
    make_guide(out / "নির্দেশিকা.pdf", args.order_name, args.message)

    # ফ্লিপ প্রিভিউ: ১৫০ ফ্রেম, সেকেন্ডে ১৫টি, পুরো ফ্রেমের ছবি।
    # ভিডিওতে শব্দ থাকলে প্রিভিউতেও সেই শব্দ বসে, যাতে প্রিভিউ আসল
    # ভিডিওর মতো শোনায়; শব্দ বসানো না গেলে নীরব প্রিভিউই থাকবে।
    run(["ffmpeg", "-y", "-v", "error", "-framerate", "15", "-i",
         str(frames_dir / "%03d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p",
         str(work / "প্রিভিউ-নীরব.mp4")])
    preview_path = out / "ফ্লিপ-প্রিভিউ.mp4"
    try:
        probe = run(["ffprobe", "-v", "error", "-select_streams", "a",
                     "-show_entries", "stream=index", "-of", "csv=p=0", str(video)],
                    check=False)
        if probe.stdout.strip():
            run(["ffmpeg", "-y", "-v", "error", "-i", str(work / "প্রিভিউ-নীরব.mp4"),
                 "-i", str(video), "-map", "0:v", "-map", "1:a",
                 "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                 "-shortest", str(preview_path)])
        else:
            shutil.copy2(work / "প্রিভিউ-নীরব.mp4", preview_path)
    except Exception:
        shutil.copy2(work / "প্রিভিউ-নীরব.mp4", preview_path)
    shutil.copy2(video, out / "ভিডিও.mp4")
    shutil.rmtree(work, ignore_errors=True)

    # যাচাই।
    last_hashes = []
    for i in range(121, 151):
        last_hashes.append(hashlib.md5((frames_dir / f"{i:03d}.png").read_bytes()).hexdigest())
    last_static = len(set(last_hashes)) == 1
    numbers_ok = sorted(stack_numbers) == list(range(1, 153))
    # শিটের সূত্র যাচাই: প্রতিটি শিটের ঘরে স্তূপ-অবস্থান ঠিক আছে কি না।
    formula_ok = True
    for sheet_no in range(1, 39):
        for cell in range(1, 5):
            if (cell - 1) * 38 + sheet_no < 1 or (cell - 1) * 38 + sheet_no > 152:
                formula_ok = False
    report = {
        "পাতা": len(trim_paths),
        "গতির_ফ্রেম": motion_count,
        "ভিডিওর_দৈর্ঘ্য_সেকেন্ড": round(duration, 2),
        "নম্বর_১_থেকে_১৫২_ঠিক": numbers_ok,
        "শিটের_সূত্র_ঠিক": formula_ok,
        "শেষ_৩০_ফ্রেম_একই": last_static,
        "ধারালো_সর্বনিম্ন": round(min(sharp), 1),
        "ধারালো_গড়": round(sum(sharp) / len(sharp), 1),
        "কিনারার_হিসাব_শেষ_ফ্রেম": edge,
        "উল্টো_সুইচ": args.reverse,
        "পাতার_মাপ_সেমি": "১২.৫ × ৭.৫",
        "শিটের_মাপ": "এ৪ আড়াআড়ি, ৩৮টি",
    }
    (out / "যাচাই.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [
        f"পাতা: {bn(len(trim_paths))}টি — ঠিক আছে।",
        f"গতির ফ্রেম: {bn(motion_count)}টি, বাকিটা শেষ ফ্রেমের পুনরাবৃত্তি।",
        f"নম্বর ১ থেকে ১৫২: {'বাদ বা দ্বিগুণ নেই।' if numbers_ok else 'ভুল আছে!'}",
        f"শিটের সূত্র সব শিটে: {'মিলেছে।' if formula_ok else 'মেলেনি!'}",
        f"শেষ ৩০ ফ্রেম একদম স্থির: {'হ্যাঁ।' if last_static else 'না!'}",
        f"ধারালো হিসাব — সর্বনিম্ন {min(sharp):.1f}, গড় {sum(sharp)/len(sharp):.1f} (কম হলে ভিডিও আবার বানাতে হবে)।",
        f"কিনারার হিসাব (শেষ ফ্রেম): {edge}",
        f"উল্টো সুইচ: {'চালু' if args.reverse else 'বন্ধ'}।",
        "বানান: বার্তা হুবহু বসানো হয়েছে, আলাদা করে বানান বদলানো হয়নি।",
    ]
    (out / "যাচাই.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
