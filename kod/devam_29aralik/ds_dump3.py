# -*- coding: utf-8 -*-
"""ds_dump.py'yi degistirmeden onerilen duzenle calistirir: canli2'nin siniflari yerine canli3'unkiler."""
import sys

import canli2
import canli3
import ds_dump

canli2.Motor2, canli2.Karar2 = canli3.Motor3, canli3.Karar3
sys.exit(ds_dump.main())
