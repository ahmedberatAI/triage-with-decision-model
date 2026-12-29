# bash dizgi.sh ad  -> rapor/ad.pdf ; dizgi durursa hatayi basar ve eski PDF'yi kopyalamaz
cd $HOME/triage-with-decision-model/rapor; rm -f /tmp/$1.pdf
~/proje/ortam/tectonic/tectonic --keep-logs --outdir /tmp $1.tex > /tmp/$1.cikti 2>&1
[ -s /tmp/$1.pdf ] || { echo "DIZGI DURDU"; grep -n -A6 "^!" /tmp/$1.log | head -20; tail -4 /tmp/$1.cikti; exit 1; }
cp /tmp/$1.pdf .; echo "sayfa: $(grep -a -o 'Output written on [^(]*([0-9]* pages' /tmp/$1.log | tail -1)"; grep -E "Overfull|undefined|Undefined|Missing character" /tmp/$1.log | sort | uniq -c | head -20
