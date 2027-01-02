"""Zip icerigi: yalniz uzanti, derinlik, boyut, sifreleme turu. Dosya adi YAZILMAZ (etiketi ele verebilir)."""
import sys, zipfile, collections, os
z = zipfile.ZipFile(sys.argv[1]); I = [i for i in z.infolist() if not i.is_dir()]
K = collections.defaultdict(list)
for i in I: K[(os.path.splitext(i.filename)[1].lower(), i.filename.count("/"), i.compress_type, bool(i.flag_bits & 1))].append(i.file_size)
for k, v in sorted(K.items()): print("uzanti %s derinlik %d sikistirma %d sifreli %s: %d dosya, toplam %.2f GB, ortanca %.2f MB, en kucuk %.3f MB" % (*k, len(v), sum(v) / 1e9, sorted(v)[len(v) // 2] / 1e6, min(v) / 1e6))
