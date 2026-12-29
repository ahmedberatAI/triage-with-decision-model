cd ~/proje; ls -la sonuclar/pc/*Msd* 2>/dev/null | head; find . -maxdepth 5 -iname "*msd*" -not -path "./ortam/*" 2>/dev/null | head -20
