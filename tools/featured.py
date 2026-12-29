#!/usr/bin/env python3
"""Offline cache of unmodified open source launcher thumbnails for featured apps."""
import json, gzip, urllib.request, concurrent.futures, base64
from pathlib import Path
targets="""com.aurora.store org.breezyweather org.schabi.newpipe org.videolan.vlc de.danoeh.antennapod
com.google.android.stardroid com.rtbishop.look4sat com.jacquesb.planetario_a org.fossify.gallery com.termux
net.osmand.plus org.kde.kdeconnect_tp io.anuke.mindustry com.unciv.app com.shatteredpixel.shatteredpixeldungeon
org.akanework.gramophone org.andstatus.game2048 org.fdroid.fdroid org.mozilla.fennec_fdroid com.nextcloud.client
org.supertuxkart.stk com.poupa.vinylmusicplayer com.fsck.k9""".split()
rows={a['id']:a for a in map(json.loads,gzip.open('catalog/fdroid.jsonl.gz')) if a['source']=='F-Droid'}
def fetch(pid):
    row=rows.get(pid,{})
    if not row.get('icon'):return
    try:
        with urllib.request.urlopen(row['icon'],timeout=20) as res: data=res.read(1000000)
        if not data.startswith(b'\x89PNG') or len(data)>400000: return
        return 'data:image/png;base64,'+base64.b64encode(data).decode()
    except OSError as e: print(pid,e)
with concurrent.futures.ThreadPoolExecutor(5) as pool:
    icons={k:v for k,v in zip(targets,pool.map(fetch,targets)) if v}
print(len(icons), 'icons', sum(len(v) for v in icons.values()))
Path('app/src/main/assets/featured.js').write_text('window.icons='+json.dumps(icons)+';\n')
notes=['# Featured launcher icons','','These unmodified application identifiers are cached from F-Droid to label links to their respective projects. All trademarks belong to their owners. Each package page links to its sources and license.','']
for pid in icons:
    r=rows[pid]
    notes.append('- [%s](%s) · [%s](%s) · %s'%(pid,r['url'],r['license'],r['icon'],r.get('author',r['name'])))
Path('catalog/ICONS.md').write_text('\n'.join(notes)+'\n')
