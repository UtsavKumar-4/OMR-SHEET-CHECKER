"""Local scan decoding and printable forms. Coordinates are in half-points."""

import io
from copy import deepcopy
from pathlib import Path

import cv2
import fitz
import numpy as np
from PIL import Image, ImageOps
from reportlab.pdfgen.canvas import Canvas

from src.defaults import CONFIG_DEFAULTS
from src.template import Template
from src.utils.parsing import get_concatenated_response

SAMPLES = Path(__file__).resolve().parent / "samples"
LAYOUTS = {50: "ABCD", 100: "ABCD", 5: "ABCDE", 11: "ABCD"}
CORNERS = [(54, 54), (1136, 54), (1136, 1630), (54, 1630)]


def positions(n):
    cols = n // 25
    for i in range(n):
        x = 90 + (i // 25 + 0.5) * 1010 / cols - 110
        yield round(x), 310 + (i % 25) * 52


def form(n):
    stream = io.BytesIO()
    c = Canvas(stream, pagesize=(595, 842))
    c.scale(0.5, 0.5)
    for x, y in CORNERS:
        c.rect(x - 19, 1684 - y - 19, 38, 38, fill=1)
    # A horizontal registration bar identifies the layout and top edge.
    c.rect(910 if n == 50 else 1000, 1540, 70, 22, fill=1, stroke=0)
    c.setFont("Helvetica-Bold", 34)
    c.drawString(100, 1550, f"OMR Sheet Checker    /    {n} questions")
    c.setFont("Helvetica", 19)
    c.drawString(
        100,
        1498,
        "Name ________________________    Roll no. ______________    Exam __________________",
    )
    c.drawString(
        100,
        1450,
        "Fill one circle completely per row. Scan upright with all four black squares visible.",
    )
    for i, (x, y) in enumerate(positions(n)):
        c.setFont("Helvetica-Bold", 19)
        c.drawRightString(x + 38, 1677 - y, str(i + 1))
        for j, letter in enumerate("ABCD"):
            xx = x + 68 + 46 * j
            if i % 25 == 0:
                c.drawCentredString(xx, 1412, letter)
            c.circle(xx, 1684 - y, 14)
    c.showPage()
    c.save()
    return stream.getvalue()


def decode(data):
    try:
        if data.startswith(b"%PDF"):
            with fitz.open(stream=data, filetype="pdf") as doc:
                if len(doc) != 1 or doc.needs_pass:
                    raise ValueError
                page = doc[0]
                scale = 2400 / max(page.rect.width, page.rect.height)
                pix = page.get_pixmap(
                    matrix=fitz.Matrix(scale, scale), colorspace=fitz.csGRAY
                )
                return np.frombuffer(pix.samples, np.uint8).reshape(
                    pix.height, pix.width
                )
        with Image.open(io.BytesIO(data), formats=["PNG", "JPEG"]) as im:
            if im.width * im.height > 20000000:
                raise ValueError
            im = ImageOps.exif_transpose(im).convert("L")
            im.thumbnail((3000, 3000))
            return np.asarray(im)
    except Exception as exc:
        raise ValueError(
            "Use a JPG or PNG up to 20 MP, or a single-page unlocked PDF."
        ) from exc


def align(image):
    h, w = image.shape
    mask = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
    found = {}
    for contour in cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[
        0
    ]:
        x, y, a, b = cv2.boundingRect(contour)
        cx, cy = x + a / 2, y + b / 2
        if not (
            0.013 * w < a < 0.075 * w
            and 0.63 < a / b < 1.55
            and cv2.contourArea(contour) > 0.68 * a * b
        ):
            continue
        if 0.21 * w < cx < 0.79 * w or 0.19 * h < cy < 0.81 * h:
            continue
        k = (cx > w / 2) if cy < h / 2 else 3 - (cx > w / 2)
        if k not in found or a * b > found[k][0]:
            found[k] = (a * b, (cx, cy))
    if len(found) != 4:
        raise ValueError(
            "Cannot locate all four corners. Use the matching printable sheet, upright and uncropped."
        )
    src = np.float32([found[i][1] for i in range(4)])
    matrix = cv2.getPerspectiveTransform(src, np.float32(CORNERS))
    return cv2.warpPerspective(image, matrix, (1190, 1684), borderValue=255)


def scan(image, n):
    if n in (5, 11):
        folder = "answer-key/using-csv" if n == 5 else "sample4"
        template = Template(
            SAMPLES / folder / "template.json", deepcopy(CONFIG_DEFAULTS)
        )
        ops = template.image_instance_ops
        page = ops.apply_preprocessors("scan.png", image, template)
        if page is None:
            raise ValueError(
                "Sheet boundary not found. Check the selected sample layout."
            )
        raw, _, _, _ = ops.read_omr_response(template, image=page, name="scan.png")
        answers = get_concatenated_response(raw, template)
        return [answers[f"q{i+1}"] for i in range(n)]
    page = align(image)
    bars = [page[127:139, x + 12 : x + 58].mean() for x in (910, 1000)]
    if bars[n // 50 - 1] + 60 >= bars[2 - n // 50]:
        raise ValueError("Wrong sheet layout or orientation.")
    answers = []
    for x, y in positions(n):
        marks = ""
        for j, letter in enumerate("ABCD"):
            xx = x + 68 + j * 46
            inner = page[y - 8 : y + 9, xx - 8 : xx + 9]
            background = np.percentile(page[y - 21 : y + 22, xx - 21 : xx + 22], 85)
            if inner.mean() < background * 0.68:
                marks += letter
        answers.append(marks)
    return answers
