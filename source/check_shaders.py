"""Assemble every vertex and pixel shader with the PC's own D3DX (catches typing mistakes before the game does)."""
import ctypes, re, sys
import shaders
d3dx = ctypes.WinDLL('C:/Windows/System32/d3dx9_43.dll')
class Buf(ctypes.Structure): pass
def text(p):
    vt = ctypes.cast(ctypes.cast(p, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
    get = ctypes.WINFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p)(vt[3])
    return ctypes.string_at(get(p)).decode('latin-1')
bad = 0
for name, fx in shaders.SHADERS.items():
    for ver in ('vs.1.1', 'ps.1.1'):
        body = fx[fx.index(ver) + 6:]; body = body[:body.index('};')].replace('\r', '')
        src = ver.replace('.', '_') + '\n'
        if ver[0] == 'v':
            src += 'dcl_position v0\ndcl_normal v1\ndcl_texcoord0 v2\n' + ('dcl_texcoord1 v3\n' if 'v3[2]' in fx else '')
        src = (src + body).encode()
        out, err = ctypes.c_void_p(), ctypes.c_void_p()
        hr = d3dx.D3DXAssembleShader(src, len(src), None, None, 0, ctypes.byref(out), ctypes.byref(err))
        if hr:
            bad += 1
            print(name, ver, hex(hr & 0xffffffff), text(err.value) if err.value else '')
print('%d shaders, %d errors' % (len(shaders.SHADERS), bad))
