"""Verify a live checkpoint the way the RESUME path uses it."""
import json, sqlite3, sys
KN='/Users/brettgershon/.openclaw/skills/knowledge'
m=json.load(open(f'{KN}/library_all.faiss.partial.json'))
lay=m.get('layout') or {}
vectors=int(m.get('vectors') or 0)
c=sqlite3.connect(f'file:{KN}/library_all.db?mode=ro',uri=True,timeout=180)
rows=c.execute("SELECT note_id, chunk_id FROM chunks ORDER BY note_id, chunk_index").fetchall()
c.close()
by_book={}
for nid,cid in rows: by_book.setdefault(nid,[]).append(cid)
mapped=0; unmapped=[]; bad=[]
for nid,cids in by_book.items():
    info=lay.get(str(nid))
    base=int(info.get('base',-1)) if info else -1
    if base < 0 or base+len(cids) > vectors:
        unmapped.append(nid); continue
    if base != mapped:
        bad.append((nid, base, mapped))
    mapped += len(cids)
print(f"  the checkpoint: {len(lay):,} books in the layout map, {vectors:,} vectors")
print(f"  the DB now has {len(by_book):,} books")
print(f"  the resume path maps {mapped:,} vectors into ids 0..{mapped-1:,}")
print(f"  every book's base is exactly where the resume expects it: {not bad}")
if bad: print(f"  MISMATCHES: {bad[:5]}")
print(f"  vectors left unused: {vectors-mapped:,}")
print(f"  books with no layout entry (embedded after the checkpoint, so")
print(f"    they get re-embedded on a resume): {len(unmapped)}")
ok = not bad and mapped == min(vectors, mapped)
print(f"  VERDICT: {'the checkpoint maps back onto the chunk rows EXACTLY' if ok and not bad else 'MISMATCH'}")
