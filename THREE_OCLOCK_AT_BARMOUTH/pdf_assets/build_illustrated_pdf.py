#!/usr/bin/env python3
"""Build the illustrated A5 edition without changing the original edition.

Requires reportlab, Pillow and pyphen. Run from any directory:
    python3 pdf_assets/build_illustrated_pdf.py
"""
import json
import os
import tempfile
from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib.units import mm
from reportlab.platypus import Image, PageBreak, Spacer
import build_pdf as book

ROOT = Path(book.ROOT)
ILLUSTRATIONS = ROOT / 'illustrations'
OUTPUT = ROOT / 'Three_OClock_at_Barmouth_Illustrated.pdf'
PAGE_MAP = Path(book.HERE) / 'illustrated_page_map.json'


def main():
    images = [ILLUSTRATIONS / f'chapter-{i:02d}.png' for i in range(1, 21)]
    missing = [str(p) for p in images if not p.is_file()]
    if missing:
        raise FileNotFoundError('Missing chapter illustrations:\n' + '\n'.join(missing))

    original_opener = book.chapter_opener
    with tempfile.TemporaryDirectory(prefix='barmouth-illustrations-') as temp:
        # High quality JPEG copies keep the reading edition reasonably sized while
        # retaining the original PNG artwork alongside the manuscript.
        jpgs = []
        for index, path in enumerate(images, 1):
            dest = Path(temp) / f'{index:02d}.jpg'
            with PILImage.open(path) as image:
                image.convert('RGB').save(dest, 'JPEG', quality=92, subsampling=0, optimize=True)
            jpgs.append(dest)

        def illustrated_opener(idx, num_word, title, date_line, label=None, epigraph=None):
            with PILImage.open(jpgs[idx - 1]) as image:
                width, height = image.size
            scale = min(105 * mm / width, 155 * mm / height)
            art = Image(str(jpgs[idx - 1]), width=width * scale, height=height * scale)
            art.hAlign = 'CENTER'
            illustration_page = [
                PageBreak(), book.SetMode('blank'),
                book.Anchor('ill%d' % idx, None, toc=False),
                Spacer(1, 5 * mm), art,
            ]
            return illustration_page + original_opener(idx, num_word, title, date_line, label, epigraph)

        book.chapter_opener = illustrated_opener
        pages = None
        blanks = set()
        nohead = set()
        for iteration in range(8):
            data, new_pages, new_blanks = book.build(
                iteration + 1, page_numbers=pages,
                known_nohead=nohead, known_blank=blanks,
            )
            new_blanks = set(new_blanks)
            stable = new_pages == pages and new_blanks == blanks
            pages, blanks = new_pages, new_blanks
            nohead = book.opener_set(pages) | {
                value for key, value in pages.items()
                if key.startswith('p') or key.startswith('ill')
            }
            if stable:
                break
        else:
            raise RuntimeError('Page numbering did not converge; no PDF was written')
        OUTPUT.write_bytes(data)
        PAGE_MAP.write_text(json.dumps({'pages': pages, 'blanks': sorted(blanks)}, indent=1) + '\n', encoding='utf-8')
        print(f'Wrote {OUTPUT} ({len(data)} bytes) after {iteration + 1} passes')


if __name__ == '__main__':
    main()
