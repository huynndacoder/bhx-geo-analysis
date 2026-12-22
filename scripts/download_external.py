"""Fetch only the pinned boundary and 100 m population inputs.
Do not silently substitute a different version of a raw dataset.
"""
from pathlib import Path
import hashlib, json, zipfile
from concurrent.futures import ThreadPoolExecutor
import requests

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'data/external'
OUT.mkdir(parents=True,exist_ok=True)
ITEMS=json.loads((OUT/'source_manifest.json').read_text())

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def fetch(item):
    path=OUT/item['name']
    if path.exists():
        if path.stat().st_size!=item['bytes'] or sha(path)!=item['sha256']:
            raise RuntimeError(f'Snapshot differs: {path}. Restore the pinned input before reproducing.')
    else:
        tmp=path.with_suffix(path.suffix+'.partial')
        try:
            with requests.get(item['download_url'],stream=True,timeout=(30,120)) as response:
                response.raise_for_status()
                with tmp.open('wb') as f:
                    for chunk in response.iter_content(1024*1024):
                        f.write(chunk)
            if tmp.stat().st_size!=item['bytes'] or sha(tmp)!=item['sha256']:
                raise RuntimeError(f'Pinned snapshot no longer matches downloaded data: {path.name}')
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
    print('Verified:', path.name, item['sha256'], flush=True)

if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(fetch,ITEMS))
    with zipfile.ZipFile(OUT/'vnm_admin_boundaries.geojson.zip') as z:
        (OUT/'vnm_admin1.geojson').write_bytes(z.read('vnm_admin1.geojson'))
    osm=json.loads((OUT/'osm_source.json').read_text())
    pbf=OUT/'vietnam-latest.osm.pbf'
    if not pbf.exists() or pbf.stat().st_size!=osm['bytes'] or sha(pbf)!=osm['sha256']:
        raise SystemExit('Restore the exact archived OSM PBF listed in osm_source.json; a new latest PBF is not the original snapshot.')
    print('Verified:', pbf.name, osm['sha256'])
