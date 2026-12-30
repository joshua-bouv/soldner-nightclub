"""Makes the meshes and shaders in Content, then packs Content into nightclub.pak. python build.py
Textures: tex.py (needs numpy and Pillow). Music: music.py. A new mesh or texture also needs its line in
MeshInfo.xml or TextureMaterialType.xml, and the number of nc_solid meshes is SOLIDS in NightClub.py."""
import os
import lib, club, shaders, wingspak
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MESHES = os.path.join(REPO, 'Content', 'Art', '3dObj', 'Meshes', 'Misc')
EFFECTS = os.path.join(REPO, 'Content', 'Data', 'Effects')

for name, make in club.MESHES.items():
    lib.write_x(os.path.join(MESHES, name + '.x'), make())
for name, text in shaders.SHADERS.items():
    with open(os.path.join(EFFECTS, name + '.txt'), 'wb') as f:
        f.write(text.encode('ascii'))

files = {}
for folder, _, names in os.walk(os.path.join(REPO, 'Content')):
    for n in names:
        path = os.path.join(folder, n)
        with open(path, 'rb') as f:
            files['\\' + os.path.relpath(path, REPO).replace(os.sep, '\\')] = f.read()
wingspak.write_pak(os.path.join(REPO, 'nightclub.pak'), files)
print('nightclub.pak: %d files' % len(files))
