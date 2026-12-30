"""Makes the meshes and shaders in Content, then packs Content into nightclub.pak. python build.py [--plain]
--plain: without the New Year decorations.
Textures: tex.py (needs numpy and Pillow). Music: music.py. A new mesh or texture also needs its line in
MeshInfo.xml or TextureMaterialType.xml."""
import os
import lib, club, shaders, wingspak
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MESHES = os.path.join(REPO, 'Content', 'Art', '3dObj', 'Meshes', 'Misc')
EFFECTS = os.path.join(REPO, 'Content', 'Data', 'Effects')

assert len(shaders.SHADERS) <= 16      # the game loads 128 effect files at most, its own included
textures = set()
for name, make in club.MESHES.items():
    parts = make()
    textures |= {p.texture for p in parts}
    lib.write_x(os.path.join(MESHES, name + '.x'), parts)
for name, text in shaders.SHADERS.items():
    with open(os.path.join(EFFECTS, name + '.txt'), 'wb') as f:
        f.write(text.encode('ascii'))

row = lambda t: '(' + ', '.join('%.4g' % v if isinstance(v, (int, float)) else '"%s"' % v for v in t) + ')'
table = '# made by build.py, all in metres from the middle of the main hall\n# mesh, place\nPARTS = [\n%s]\n' % ''.join(
    '\t("%s", %s),\n' % (m, row(club.PLACES.get(m, (0, 0, 0)))) for m in club.MESHES if m != 'nc_box')
table += '# unseen boxes people bump into: middle, size, rotation\nSOLIDS = [\n%s]\n' % ''.join('\t(%s, %s, %s),\n' % tuple(row(t) for t in b) for b in club.solids)
table += '# place, heading, what they do\nGUESTS = [\n%s]\n' % ''.join('\t%s,\n' % row(g) for g in club.guests())
with open(os.path.join(REPO, 'Content', 'Data', 'Scripts', 'NightClubData.py'), 'wb') as f:
    f.write(table.replace('\n', '\r\n').encode('ascii'))

files = {}
for folder, _, names in os.walk(os.path.join(REPO, 'Content')):
    for n in names:
        if os.path.basename(os.path.dirname(folder)) == 'Textures' and n not in textures: continue
        path = os.path.join(folder, n)
        with open(path, 'rb') as f:
            files['\\' + os.path.relpath(path, REPO).replace(os.sep, '\\')] = f.read()
wingspak.write_pak(os.path.join(REPO, 'nightclub.pak'), files)
print('nightclub.pak: %d files' % len(files))
