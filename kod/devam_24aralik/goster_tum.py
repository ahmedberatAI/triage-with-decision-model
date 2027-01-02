import pypdfium2 as p,sys
d=p.PdfDocument(sys.argv[1])
for i in range(len(d)): d[i].render(scale=float(sys.argv[3])).to_pil().save("%s%d.png"%(sys.argv[2],i+1))
print(len(d))
