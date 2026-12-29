"""python goster.py PDF SAYFA OLCEK CIKTI [x0 y0 x1 y1 oran]"""
import sys
import pypdfium2 as p
a = sys.argv
im = p.PdfDocument(a[1])[int(a[2]) - 1].render(scale=float(a[3])).to_pil()
if len(a) > 5:
    w, h = im.size
    x0, y0, x1, y1 = map(float, a[5:9])
    im = im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
im.save(a[4])
print(im.size)
