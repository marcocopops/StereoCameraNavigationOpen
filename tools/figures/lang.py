"""Text of the figures: English by default, Spanish with LANG_ES=1."""
import os
ES=bool(os.environ.get('LANG_ES'))
T=lambda en,es: es if ES else en
num=lambda s: s.replace('.',',') if ES else s      # decimal comma in Spanish
