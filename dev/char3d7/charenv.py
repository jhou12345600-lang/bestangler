"""CHAR7=<id> switches every render script from the old male model to one of the five 2026-12-19 characters (char7.py)."""
import os
CID = os.environ.get('CHAR7')
URL = 'http://localhost:8790/' + ('render7.html' if CID else 'render.html')


def load(pg, model='m10/Male_Adult_10.fbx', prefix='m024'):
    if CID:
        import sys; sys.path.insert(0, '/home/claude/char3d'); import char7
        char7.build(pg, CID)
    else:
        pg.evaluate('o => setup(o)', {'model': model, 'prefix': prefix})


def out(default='/home/claude/char3d/out/'):
    if not CID: return default
    d = f'/home/claude/char3d/out7/{CID}/'; os.makedirs(d, exist_ok=True); return d
