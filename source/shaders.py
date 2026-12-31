"""The club's shaders: D3DX8 effects (vs.1.1 / ps.1.1) put together from shared pieces.

All motion is worked out in the vertex shader from the engine's clock (Time.x, seconds), so
it runs at the full frame rate and costs the script nothing. 140 beats a minute, like the music."""
import os
BPS = float(os.environ.get('NCBPM', 140)) / 60.0
# FEED: the script sends every object three numbers in its Scale (NightClub.py, Feed):
# x = 1 + colour step + .9 * level, y and z = 1 + the beats (of 16, on the lights' clock) at which the lamps of group 0 and 1 are hit
FEED = os.environ.get('NCFEED', '1') == '1'
HIT = .75                                   # beats a hit takes to fade

HEAD = '''texture tex0;
dword mch0;
matrix Transform;
matrix World;
matrix View;
vector Time;
vector EyePosition;

VertexShader VS =
decl
{
	float v0[3];	// position
	float v1[3];	// normal
	d3dcolor v4[1];	// the loader puts two colours here (meshes with 2 texture coordinate sets)
	d3dcolor v5[1];
	float v2[2];	// corner / uv
%s}
asm
{
	vs.1.1
%s
};

PixelShader PS =
asm
{
	ps.1.1
	tex t0
	mul%s r0, t0, v0
};

technique t0
{
	pass p0
	{
		CullMode = None;
		FillMode = Solid;
		FogEnable = False;
		Lighting = False;
		ColorVertex = False;
		SpecularEnable = False;
		AlphaTestEnable = False;
%s
		Texture[0] = <tex0>;
		TexCoordIndex[0] = <mch0>;
		MagFilter[0] = Linear;
		MinFilter[0] = Linear;
		MipFilter[0] = %s;
		ColorOp[1] = Disable;
		AlphaOp[1] = Disable;
		VertexShaderConstant[0] = <Transform>;
		VertexShaderConstant[4] = <World>;
		VertexShaderConstant[8] = <Time>;
		VertexShaderConstant[9] = { 0.5, 1.0, 2.0, 8.0 };
		VertexShaderConstant[12] = <EyePosition>;
		VertexShaderConstant[16] = <View>;
		VertexShaderConstant[20] = { 0.0, 0.3333333, 0.6666667, 0.0 };
		VertexShaderConstant[21] = { 6.0, 1.0, 0.0, 0.27 };
		VertexShaderConstant[22] = { %.6f, %.6f, 0.65, 0.0 };
%s
		VertexShader = <VS>;
		PixelShader = <PS>;
	}
}
'''
if FEED: HEAD = HEAD.replace('%s\n\t\tVertexShader = <VS>', '\t\tVertexShaderConstant[30] = { %.7f, %.7f, %.7f, 0.27 };\n%%s\n\t\tVertexShader = <VS>' % (1 / .9, BPS / 16, 16 / HIT))
SOLID = '\t\tAlphaBlendEnable = False;'
ADD = '''\t\tZWriteEnable = False;
		AlphaBlendEnable = True;
		SrcBlend = One;
		DestBlend = One;'''


def effect(body, consts, blend=ADD, two=True, x2=True, mip='Linear'):
    k = '\n'.join('\t\tVertexShaderConstant[%d] = { %s };' % (i, ', '.join('%.7f' % c for c in v))
                  for i, v in sorted(consts.items()))
    body = '\n'.join('\t' + l.strip() for l in body.strip().split('\n') if l.strip())
    text = HEAD % ('\tfloat v3[2];	// extra\n' if two else '', body, '_x2' if x2 else '', blend, mip,
                   BPS / 4, BPS, k)
    n = sum((dict(m4x4=4, m4x3=3, m3x3=3).get(l.split()[0], 1)) for l in body.split('\n')
            if l.strip() and not l.strip().startswith('//'))
    assert n <= 128, n
    return text.replace('\n', '\r\n')


def sine(r, tmp, comp='.xy'):
    """r = turns -> r = -sin(turn), two components at once (frc only writes .xy)."""
    return f'''
	frc {r}.xy, {r}.xy
	add {r}.xy, {r}, -c9.x
	max {tmp}.xy, {r}, -{r}
	mad {tmp}.xy, -{tmp}, c9.z, c9.y
	mul {r}.xy, {r}, {tmp}
	mul {r}.xy, {r}, c9.w
'''


def feed(group='c21.z'):
    """r11 = (level, hit 1..0, colour step); group: 0 or .5, which lamps: the same as their hue (r9, r10 used)"""
    return f'''
	mov r11.x, c4.x
	add r11.x, r11.x, -c9.y
	frc r10.xy, r11.x
	add r11.z, r11.x, -r10.x
	mul r11.x, r10.x, c30.x
	mov r10.x, c8.x
	mul r10.x, r10.x, c30.y
	mov r9.x, c5.y
	mov r9.y, c6.z
	add r10.xy, r10.x, -r9
	frc r10.xy, r10.xy
	add r10.z, r10.y, -r10.x
	mov r9.x, {group}
	add r9.x, r9.x, r9.x
	mad r10.x, r10.z, r9.x, r10.x
	mul r10.x, r10.x, c30.z
	add r10.x, c9.y, -r10.x
	max r10.x, r10.x, c21.z
	mul r11.y, r10.x, r10.x
'''


def bright(floor, base, hit):
    """r10.x = (floor + level) * (base + hit)"""
    return ('''
	add r10.x, r11.x, c29.x
	mad r10.y, r11.y, c29.z, c29.y
	mul r10.x, r10.x, r10.y
''', {29: (floor, base, hit, 5.0)})


# a normal is one long: .7 * two numbers in x and y, z fills up
# a lamp comes on once the level is above its number x
RANK = '''
	mad r10.y, r11.x, c25.x, -v1.x
	mul r10.y, r10.y, c25.y
	max r10.y, r10.y, c21.z
	min r10.y, r10.y, c9.y
	mul r10.x, r10.x, r10.y
'''


def hue(src, step=True, fed=FEED, real=False):
    """r9.xyz = full colour for the hue r8.x = src; steps on every bar when step. real: the way round of the real lights (NightClub.py, Hue)"""
    if fed: s = f'\tmad r8.x, r11.z, c21.w, {src}\n'
    else: s = '''
	mov r8, c8.x
	mul r8.x, r8.x, c22.x
''' + ('''
	frc r9.xy, r8.x
	add r8.x, r8.x, -r9.x
''' if step else '') + f'''
	mul r8.x, r8.x, c21.w
	add r8.x, r8.x, {src}
'''
    s += '\tadd r8.xyz, r8.x, c20%s\n' % ('', '.xzyw')[real] + '''
	frc r9.xy, r8.xy
	frc r8.xy, r8.z
	mov r9.z, r8.x
	add r9.xyz, r9, -c9.x
	max r9.xyz, r9, -r9
	mad r9.xyz, r9, c21.x, -c21.y
	max r9.xyz, r9, c21.z
	min r9.xyz, r9, c21.y
	mov r9.w, c9.y
'''
    return s


# brightness 1 on the beat falling to 0.35: r10.x
PULSE = '''
	mov r10, c8.x
	mul r10.x, r10.x, c22.y
	frc r10.xy, r10.x
	mul r10.x, r10.x, c22.z
	add r10.x, c9.y, -r10.x
'''

# pan and tilt of a moving head: r2 = direction with y = -1, not normalised
HEADDIR = '''
	mov r0, c8.x
	mul r0.xy, r0, c10.xy
	add r0.x, r0.x, v3.x
	mov r1, v3.x
	mad r0.y, r1.x, c10.z, r0.y
''' + sine('r0', 'r1') + '''
	mul r2, r0.xyyy, c11
	mov r2.y, -c9.y
'''
HEADC = {10: (0.107, 0.151, 1.7, 0), 11: (0.85, 0, 0.6, 0)}

OUT = ('''	rcp r9.x, c4.x
	rcp r9.y, c5.y
	rcp r9.z, c6.z
	mul r4.xyz, r4, r9
''' if FEED else '') + '\tm4x4 oPos, r4, c0\n'            # the Scale is only a letter box: undone here
FLAT = '\tmov r4, v0\n' + OUT if FEED else '\tm4x4 oPos, v0, c0\n'
BILL = '''
	mul r5.xyz, c16, r7.x
	mul r5.xyz, r5, v2.x
	add r4.xyz, r4, r5
	mul r5.xyz, c17, r7.x
	mul r5.xyz, r5, -v2.y
	add r4.xyz, r4, r5
'''
CORNERUV = '\tmad oT0.xy, v2, c9.x, c9.x\n'


def particles(size, grow, gravity, spread, up, life, period, duty, colours, streak=0.0, beatphase=0.0, uvflip=False, ball=0.0, tint=False, level=False):
    """Fountain with no state: age = frac(clock / life + seed). uv2 = (seed 0..1, second seed)."""
    a, b = colours
    body = '''
	mov r0, c8.x
	mul r0.x, r0.x, c24.x
	add r0.x, r0.x, v3.x
	frc r0.xy, r0.x
	// birth time of this particle: only alive when born inside the burst
	mov r1, c8.x
	mul r3.x, r0.x, c24.y
	add r1.x, r1.x, -r3.x
	mul r1.x, r1.x, c24.z
	add r1.x, r1.x, c27.w
	frc r1.xy, r1.x
	slt r11.x, r1.x, c24.w
	// random direction out of the second seed
	mov r2, v3.y
	mul r2.xy, r2, c23.xy
	frc r2.xy, r2.xy
	add r2.xy, r2, -c9.x
	mov r2.z, r2.y
	mov r2.y, c9.y
	mul r2.xyz, r2, c25
'''
    if FEED and not level: body = body.replace('add r1.x, r1.x, c27.w', 'add r1.x, r1.x, -c5.y')        # burst when the script says so
    if ball:                                    # in all directions
        body = body.replace('	mov r2.y, c9.y\n', '''
	mov r3.y, v3.y
	mul r3.y, r3.y, c23.w
	frc r5.xy, r3.y
	add r2.y, r5.x, -c9.x
	dp3 r2.w, r2, r2
	rsq r2.w, r2.w
	mul r2.xyz, r2, r2.w
	max r3.z, v2.x, -v2.x
	mul r2.xyz, r2, r3.z
''')
    if streak:
        body += '''
	// a streak: the lower corners lag behind
	mov r3.y, v2.y
	mad r3.x, -r3.y, c23.z, r3.x
	max r3.x, r3.x, c21.z
'''
    body += '''
	mul r4.xyz, r2, r3.x
	mul r3.y, r3.x, r3.x
	mad r4.y, r3.y, c26.z, r4.y
	add r4.xyz, r4, v0
	mov r4.w, c9.y
	mad r7.x, r0.x, c26.y, c26.x
	mul r7.x, r7.x, r11.x
'''
    if streak:
        body += '''
	mul r5.xyz, c16, r7.x
	mul r5.xyz, r5, v2.x
	add r4.xyz, r4, r5
'''
    else:
        body += BILL
    body += OUT + CORNERUV + '''
	// from the first colour to the second over its life, faded in and out
	add r6.x, c9.y, -r0.x
	mul r5, c27, r6.x
	mul r6.y, r0.x, r6.x
	mad r5, c28, r0.x, r5
	mul r6.y, r6.y, c28.w
	min r6.y, r6.y, c9.y
	mul r5.xyz, r5, r6.y
	mul r5.xyz, r5, r11.x
''' + (feed() + '\tadd r10.x, r11.x, c22.w\n\tmul r5.xyz, r5, r10.x\n' if level else '') + ('\tmul r5.xyz, r5, v1\n' if tint else '') + '''
	mov r5.w, c9.y
	mov oD0, r5
'''
    # metres to world units happens in the World matrix? no: the mesh loader scales the vertices
    u = 0.1
    c = {23: (17.31, 41.77, streak, ball), 24: (1 / life, life, 1 / period, duty),
         25: (spread[0] * u, up * u, spread[1] * u, 0), 26: (size * u, grow * u, -gravity / 2 * u, 0),
         27: tuple(a) + (beatphase,), 28: tuple(b) + (6.0,)}
    return effect(body, c)


SHADERS = {}
# draws nothing: every corner lands on one point behind the picture
SHADERS['ncnv'] = effect('\tmov r0, c21.z\n\tmov oPos, r0\n\tmov oT0, v2\n\tmov oD0, r0\n', {})
# ---- picture sheet: 8 x 8 frames, 8 frames a beat, so 64 frames = 8 beats. Normal x = speed ---
SHEET = '''
	mov r0, c8.x
	mul r0.x, r0.x, c10.x
	add r0.x, r0.x, v3.x
	frc r0.xy, r0.x
	mul r0.x, r0.x, c10.y
	frc r1.xy, r0.x
	add r0.x, r0.x, -r1.x
	add r0.x, r0.x, c9.x
	mul r0.x, r0.x, c10.z
	frc r1.xy, r0.x
	add r1.y, r0.x, -r1.x
	mul r1.y, r1.y, c10.z
	add r1.x, r1.x, -c10.w
	mad oT0.xy, v2, c10.z, r1
'''
SHC = {10: (BPS / 8, 64.0, 0.125, 0.0625)}
DIMMED, DIMC = bright(0, .82, .22)
PIC = feed() + DIMMED + '\tmul oD0, v3.y, r10.x\n' + FLAT if FEED else '\tmov oD0, v3.y\n\tm4x4 oPos, v0, c0\n'
if FEED: SHC.update(DIMC)
SHADERS['ncsc'] = effect(SHEET.replace('	mul r0.x, r0.x, c10.x\n', '	mul r0.x, r0.x, c10.x\n	mul r0.x, r0.x, v1.x\n') + PIC, SHC, SOLID, mip='None')

# 16 x 16 frames = 32 beats
WIDE = {10: (BPS / 32, 256.0, 0.0625, 0.03125)}
SHADERS['ncsx'] = effect(SHEET + PIC, {**WIDE, **(DIMC if FEED else {})}, SOLID, mip='None')

# ---- LED blades: turn about their own upright axis and go up and down (uv2 = pivot x, place in the wave).
# Both are the fifth power of a sine: most of the time the blades stand as one flat screen, then a wave runs through
SHADERS['ncmv'] = effect(SHEET.replace('	add r0.x, r0.x, v3.x\n', '') + '''
	mov r0, c8.x
	mul r0.xy, r0, c11.xy
	add r0.xy, r0, v3.y
''' + sine('r0', 'r1') + '''
	mul r2.xy, r0, r0
	mul r2.xy, r2, r2
	mul r0.xy, r0, r2
	mul r3.x, r0.x, c13.x
	mad r3.x, v3.x, c11.w, r3.x
	add r3.y, r3.x, c11.z
''' + sine('r3', 'r1') + '''
	mov r4, v0
	mov r5.x, v3.x
	add r4.x, r4.x, -r5.x
	mul r6.x, r4.x, -r3.y
	mul r6.z, r4.x, r3.x
	mad r6.x, r4.z, r3.x, r6.x
	mad r6.z, r4.z, -r3.y, r6.z
	add r4.x, r6.x, r5.x
	mul r5.y, r5.x, r5.x
	mad r4.z, r5.y, c13.w, r6.z
	mad r4.y, r0.y, c13.y, r4.y
	mov r4.w, c9.y
''' + OUT + (feed() + DIMMED + '\tmul oD0, r10.x, c13.z\n' if FEED else '\tmov oD0, c13.z\n'), {**WIDE, **(DIMC if FEED else {}), 11: (BPS / 64, BPS / 32, 0.25, 0.079), 13: (0.5, 0.055, 0.62, 0.25)}, SOLID, mip='None')

# ---- mirror ball round its own middle: every mirror flashes when it faces one of the lamps (uv2.x = its colour)
SPIN = 0.05                                 # turns a second, the spots on the walls go round with it
SHADERS['ncbl'] = effect('''
	mov r0, c8.x
	mul r0.x, r0.x, c10.x
	add r0.y, r0.x, c10.y
''' + sine('r0', 'r1') + '''
	mul r4.x, v0.x, -r0.y
	mul r4.z, v0.x, -r0.x
	mov r5, v0
	mad r4.x, r5.z, r0.x, r4.x
	mad r4.z, r5.z, -r0.y, r4.z
	mov r4.y, r5.y
	mov r4.w, c9.y
	mul r3.x, v1.x, -r0.y
	mul r3.z, v1.x, -r0.x
	mov r5, v1
	mad r3.x, r5.z, r0.x, r3.x
	mad r3.z, r5.z, -r0.y, r3.z
	mov r3.y, r5.y
''' + OUT + '''	mov oT0, v2
	dp3 r6.x, r3, c11
	dp3 r6.y, r3, c13
	dp3 r6.z, r3, c14
	max r6.xyz, r6, c21.z
	mul r6.xyz, r6, r6
	mul r6.xyz, r6, r6
	mul r6.xyz, r6, r6
	mul r6.xyz, r6, r6
	add r11.x, r6.x, r6.y
	add r11.x, r11.x, r6.z
''' + hue('v3.x', fed=False) + '''
	add r9.xyz, r9, c9.x
	mul r9.xyz, r9, r11.x
	max r7.x, r3.y, c21.z
	mad r9.xyz, r7.x, c15.w, r9
	add r9.xyz, r9, c15
	mov r9.w, c9.y
	mov oD0, r9
''', {10: (SPIN, 0.25, 0, 0), 11: (0.6, 0.2, 0.775, 0), 13: (-0.8, 0.35, 0.487, 0), 14: (0.1, -0.35, 0.93, 0), 15: (.06, .065, .085, .10)}, SOLID)

# ---- light beams ----------------------------------------------------------------------------
BEAM = '''
	dp3 r2.w, r2, r2
	rsq r2.w, r2.w
	mul r2.xyz, r2, r2.w
	mul r4.xyz, r2, c13.z
	mul r4.xyz, r4, v2.y
	add r4.xyz, r4, v0
	mov r4.w, c9.y
''' + ('	mov r5, r4\n	add r5.x, r5.x, c4.w\n	add r5.y, r5.y, c5.w\n	add r5.z, r5.z, c6.w\n' if FEED else '	m4x3 r5.xyz, r4, c4\n') + '''	add r5.xyz, c12, -r5
	mul r6.xyz, r2.yzxw, r5.zxyw
	mad r6.xyz, -r2.zxyw, r5.yzxw, r6
	dp3 r6.w, r6, r6
	rsq r6.w, r6.w
	mul r6.xyz, r6, r6.w
	mov r7.x, v2.y
	mad r7.x, r7.x, c13.x, c13.y
	mul r7.x, r7.x, v2.x
	mad r4.xyz, r6, r7.x, r4
''' + OUT
LAMP, LAMPC = bright(.12, .16, 1.25)
# ---- the looks (looks.py): 16 at most, their rows in c32, c48, c64 and c80. The whole part of the Scale's z says from which look (1..16), of y to which;
# the rest of z = when (in 16 beats, half a turn on), of y the next drum hit, as ever. a0 rounds down by itself
# r5.x = the clock in 16 beats; r0.x = since the change (-.5 to .5), r0.y = 0 at the change, else 1 (how much the heads swing); r1 = from, to, how far it is, the one that counts now
TWO = {23: (16.0, 10.6666667, 32.0, 0.25)}
DECODE = '''
	mov r1.x, c6.z
	mov r1.y, c5.y
	mov r5.x, c8.x
	mul r5.x, r5.x, c30.y
	add r0.x, r5.x, -r1.x
	frc r0.xy, r0.x
	add r0.x, r0.x, -c9.x
	slt r1.w, r0.x, c21.z
	add r1.z, r1.x, -r1.y
	mad r1.w, r1.w, r1.z, r1.y
'''
# r3 = the first row, on its way from one look to the other: the more often a look swings the quicker it is there, 8 beats (0) to half a beat (16)
GLIDE = '''
	max r0.y, r0.x, -r0.x
	mul r0.y, r0.y, c23.y
	min r0.y, r0.y, c9.y
	mov a0.x, r1.x
	mov r3, c[a0.x + 31]
	mov a0.x, r1.y
	add r4, c[a0.x + 31], -r3
	mov r1.z, c[a0.x + %d].w
	mad r1.z, r1.z, c9.z, c9.z
	mul r1.z, r0.x, r1.z
	max r1.z, r1.z, c21.z
	min r1.z, r1.z, c9.y
	add r2.w, c9.z, -r1.z
	mul r1.z, r1.z, r2.w
	mad r3, r4, r1.z, r3
	mov a0.x, r1.w
'''
# r2 = where the head points, y = -1
AIM = GLIDE % 47 + '''
	add r4.xyz, v0, -c26
	mul r2.xz, r4, r3.xxyy
	mad r2.x, r4.z, r3.z, r2.x
	mad r2.z, r4.x, -r3.z, r2.z
	add r2.z, r2.z, r3.w
	mov r3, c[a0.x + 47]
	mul r4.xy, r5.x, r3.w
	mad r4.xy, v3.x, r3.z, r4
	add r4.y, r4.y, c23.w
''' + sine('r4', 'r6') + '''
	mul r4.xy, r4, r3
	mul r4.xy, r4, r0.y
	add r2.xz, r2, r4.xxyy
	mov r2.y, -c9.y
'''
# r11 = level, hit, colour step; r10.x = how bright, r8 = the paint (its w stays)
SHINE = '''
	mov r11.x, c4.x
	add r11.x, r11.x, -c9.y
	frc r10.xy, r11.x
	add r11.z, r11.x, -r10.x
	mul r11.x, r10.x, c30.x
	add r10.x, r5.x, -c5.y
	frc r10.xy, r10.x
	mul r10.x, r10.x, c30.z
	add r10.x, c9.y, -r10.x
	max r10.x, r10.x, c21.z
	mul r11.y, r10.x, r10.x
	mov r6, c[a0.x + 63]
	mul r7.x, r5.x, r6.w
	mad r7.x, %s, -r6.z, r7.x
	frc r7.xy, r7.x
	add r7.x, c9.y, -r7.x
	mul r7.x, r7.x, r7.x
	mad r10.x, r7.x, r6.y, r6.x
	mov r8, c[a0.x + 79]
	mad r10.x, r11.y, r8.y, r10.x
	mul r10.x, r10.x, r11.x
	mul r10.z, %s, r8.x
'''
import looks
LOOKS = {**TWO, 26: (0, 0, .05, 0), **looks.table([((a * 10, b * 10, t * 10, z), *more) for (a, b, t, z), *more in looks.HEADS.values()])}       # the meshes are in 10 m
WHITE = '\tadd r9.xyz, r9, r8.w\n'
if FEED:
    ZOOM = BEAM.replace('mul r7.x, r7.x, v2.x', 'mul r7.x, r7.x, v2.x\n\tmul r7.x, r7.x, r8.z'); assert ZOOM != BEAM
    SHADERS['ncbm'] = effect(DECODE + AIM + SHINE % ('v3.x', 'v3.y') + ZOOM + hue('r10.z', real=True) + WHITE + '''
	mul oD0, r9, r10.x
	mad oT0.x, v2.x, c9.x, c9.x
	mul r1.y, v2.y, c13.w
	max oT0.y, v2.y, r1.y
''', {**LOOKS, 13: (0.085, 0.006, 1.15, -0.25)})
else:
    SHADERS['ncbm'] = effect(HEADDIR + BEAM + hue('v3.y') + PULSE + '''
	mul oD0, r9, r10.x
	mov r0, v2
	mad oT0.x, r0.x, c9.x, c9.x
	mul r1.y, r0.y, c13.w
	max oT0.y, r0.y, r1.y
''', {**HEADC, 13: (0.085, 0.006, 1.15, -0.25)})          # length below 0: a searchlight, up into the sky

# where those beams land on the floor: same head, same phase
SHADERS['ncsp'] = effect((DECODE + AIM + SHINE % ('v3.x', 'v3.y') if FEED else HEADDIR) + '''
	mov r3, v0
	mul r2.xz, r2, r3.y
	add r4.xz, r2, r3
	mov r5, v2
	mad r4.xz, r5.xxyy, c13.x, r4
	mov r4.y, c13.y
	mov r4.w, c9.y
''' + OUT + CORNERUV + (hue('r10.z', real=True) + WHITE if FEED else hue('v3.y') + PULSE) + '\tmul oD0, r9, r10.x\n', {**(LOOKS if FEED else HEADC), 13: (0.105, 0.0035, 0, 0)})

# ---- laser fans: a flat fan of rays that rocks and opens (uv2 = phase, hue) ------------------
if FEED:
    # uv2 = (phase, colour); the rows: opening, roll, roll swing, swings; height, up and down, -, its swings
    SHADERS['nclz'] = effect(DECODE + GLIDE % 47 + '''
	mov r6, c[a0.x + 47]
	mov r4.x, r3.w
	mov r4.y, r6.w
	mul r4.xy, r4, r5.x
	add r4.xy, r4, v3.x
''' + sine('r4', 'r7') + '''
	mul r4.xy, r4, r0.y
	mad r3.y, r4.x, r3.z, r3.y
	// left and right mirror each other
	slt r7.x, v0.x, c21.z
	mad r7.x, r7.x, -c9.z, c9.y
	mul r2.x, r3.y, r7.x
	add r2.y, r2.x, c23.w
	mad r8.y, r4.y, r6.y, r6.x
''' + sine('r2', 'r7') + '''
	mul r3.x, r3.x, v2.x
	mul r4.x, r3.x, -r2.y
	mad r4.y, r3.x, r2.x, r8.y
	mov r4.z, c11.z
	mul r4.xyz, r4, v2.y
	add r4.xyz, r4, v0
	mov r4.w, c9.y
''' + OUT + feed() + '\tmad r10.x, r11.y, c9.x, c9.y\n\tmul r11.x, r11.x, r10.x\n' + hue('v3.y', real=True) + '''
	mul r9.xyz, r9, r11.x
	mov oD0, r9
	mad oT0.x, v2.x, c9.x, c9.x
	mov oT0.y, v2.y
''', {**TWO, 11: (0.5, 0.95, 2.3, 0), **looks.table(looks.LASERS.values())})
else:
    SHADERS['nclz'] = effect('''
	mov r0, c8.x
	mul r0.xy, r0, c10.xy
	add r0.xy, r0, v3.x
''' + sine('r0', 'r1') + '''
	mov r2, r0.x
	mul r2.x, r2.x, c10.z
	add r2.y, r2.x, c10.w
''' + sine('r2', 'r1') + '''
	// across the fan: (cos, sin) of the roll times the opening
	mad r3.x, r0.y, c11.x, c11.y
	mul r3.x, r3.x, v2.x
	mul r4.x, r3.x, -r2.y
	mul r4.y, r3.x, r2.x
	mad r4.y, r0.y, c13.y, r4.y
	add r4.y, r4.y, -c13.x
	mov r4.z, c11.z
	mul r4.xyz, r4, v2.y
	add r4.xyz, r4, v0
	mov r4.w, c9.y
''' + OUT + (feed() if FEED else '') + hue('v3.y') + '''
	// on for six bars out of eight
	mov r10, c8.x
	mul r10.x, r10.x, c13.z
	frc r10.xy, r10.x
	slt r10.x, r10.x, c13.w
	mul r9.xyz, r9, r10.x
''' + ('\tmad r10.x, r11.y, c9.x, c9.x\n\tmul r10.x, r10.x, r11.x\n\tmul r9.xyz, r9, r10.x\n' if FEED else '') + '''	mov oD0, r9
	mad oT0.x, v2.x, c9.x, c9.x
	mov oT0.y, v2.y
''', {10: (0.0666667, 0.1333333, 0.12, 0.25), 11: (0.5, 0.95, 2.3, 0), 13: (0.08, 0.28, BPS / 32, 2.0 if FEED else 0.75)})

# ---- mirror ball spots: each ray is followed to the wall it hits (position = ray) ------------
# room in world units round the ball: c10 = far corner - ball, c11 = near corner - ball
SHADERS['ncmb'] = effect('''
	// uv2 = (heading in turns, height -1..1) of the ray; the headings go round with the ball
	mov r0, c8.x
	mul r0.x, r0.x, c13.x
	add r0.x, r0.x, v3.x
	add r0.y, r0.x, c13.y
''' + sine('r0', 'r1') + '''
	mov r3, v3.y
	mad r3.x, -r3.y, r3.y, c9.y
	rsq r3.z, r3.x
	mul r3.x, r3.x, r3.z
	mul r2.x, r3.x, r0.y
	mul r2.z, r3.x, r0.x
	mov r2.y, r3.y
	rcp r5.x, r2.x
	rcp r5.y, r2.y
	rcp r5.z, r2.z
	mul r6.xyz, r5, c10
	mul r7.xyz, r5, c11
	max r6.xyz, r6, r7
	min r6.x, r6.x, r6.y
	min r6.x, r6.x, r6.z
	mul r4.xyz, r2, r6.x
	add r4.xyz, r4, v0
	mov r4.w, c9.y
	mov r7.x, c13.z
''' + BILL + OUT + CORNERUV + (feed() + '\tmul r8.y, v3.x, c14.x\n' if FEED else '') + hue('r8.y' if FEED else 'v3.x', real=FEED) + ('\tmad r9.xyz, r9, c13.w, c13.w\n\tadd r10.x, r11.x, c14.y\n\tmul oD0, r9, r10.x\n' if FEED else '\tmad oD0, r9, c13.w, c13.w\n'),
    {14: (.12, .02, 0, 0), 10: (1.985, 0.185, 1.335, 0), 11: (-1.985, -0.695, -1.435, 0), 13: (SPIN, 0.25, 0.0125, 0.36)})

# ---- soft glow of a lamp (uv2 = hue, size). Normal (1, 0, 0): a blinder, that flashes on every beat, z = how much later (NightClub.py shows it at the drops)
if FEED:
    # normal: z -1 = a blinder, y -1 = a blinder of the bursts, else a lamp; a blinder's uv2.x = its delay in the rush
    SHADERS['ncgl'] = effect('''
	mov r4, v0
	mov r7.x, v3.y
''' + BILL + OUT + CORNERUV + DECODE + '\tmov a0.x, r1.w\n' + SHINE % ('v1.x', 'v3.x') + '\tmov r7.y, r11.y\n' + hue('r10.z', real=True) + WHITE + '''
	slt r5.w, v1.x, c21.z
	mul r5.w, r5.w, r11.x
	max r10.x, r10.x, r5.w
	slt r5.z, v1.z, -c9.x
	slt r5.y, v1.y, -c9.x
	add r5.x, c9.y, -r5.y
	add r5.x, r5.x, -r5.z
	mul r9.xyz, r9, r10.x
	mul r9.xyz, r9, r5.x
	// a burst: from beat y, z long, every lamp once a beat, short, a quarter after the one before
	mov r1.x, c8.x
	mul r1.x, r1.x, c30.y
	add r1.x, r1.x, -c5.y
	frc r1.xy, r1.x
	mov r3.y, c6.z
	add r3.y, r3.y, -c9.y
	slt r3.y, r1.x, r3.y
	mul r1.x, r1.x, c24.z
	add r1.x, r1.x, -v3.x
	frc r1.xy, r1.x
	mul r1.x, r1.x, c24.w
	add r1.x, c9.y, -r1.x
	max r1.x, r1.x, c21.z
	mul r1.x, r1.x, r1.x
	mul r3.x, r1.x, r5.y
	mul r3.x, r3.x, r3.y
	mad r3.x, r7.y, r5.z, r3.x
	mad oD0, c11, r3.x, r9
''', {**LOOKS, 11: (1.0, .90, .74, .75), 24: (.25, .5, 16.0, 2.6)})
else:
    SHADERS['ncgl'] = effect('''
	mov r4, v0
	mov r7.x, v3.y
''' + BILL + OUT + CORNERUV + hue('v3.x') + PULSE + '''
	mul r9.xyz, r9, r10.x
	mul r9.xyz, r9, v1.y
	mov r1, c8.x
	mul r1.x, r1.x, c22.y
	add r1.x, r1.x, v1.z
	frc r1.xy, r1.x
	add r1.x, c9.y, -r1.x
	mul r1.x, r1.x, r1.x
	mul r3.x, r1.x, v1.x
	mad oD0, c11, r3.x, r9
''', {11: (1.0, .90, .74, 0)})

# ---- lit sign or strip: plain texture, colour by uv2.x, pulse with the beat; uv2.y = brightness
TUBE, TUBEC = bright(.03, .6, .5)
SHADERS['ncne'] = effect('\tmov oT0, v2\n' + FLAT + (feed() if FEED else '') + hue('v3.x', step=False) + (TUBE if FEED else PULSE) + '''
	mul r9.xyz, r9, r10.x
	// texture left of 0: a plain picture
	slt r1.x, v2.x, c21.z
	add r1.y, c9.y, -r1.x
	mad r9.xyz, r9, r1.y, r1.x
	mul oD0, r9, v3.y
''', TUBEC if FEED else {})

# ---- machines -------------------------------------------------------------------------------
BAR = 4 / BPS
# haze: slow puffs in the lights' colours
SHADERS['ncfg'] = particles(1.6, 1.8, 0, (1.6, 1.2), 0.10, 9.0, 1.0, 2.0, ((.060, .030, .095), (.025, .048, .10)), level=FEED)
# CO2 cannons: a white blast every 4 bars
SHADERS['ncco'] = particles(0.25, 2.2, 1.0, (1.5, 1.5), 6.5, 1.1, BAR * 4, 0.12, ((.42, .45, .50), (.07, .08, .11)))
# flame jets: every 2 bars, a third of a second
SHADERS['ncfr'] = particles(0.30, 0.55, -2.0, (0.8, 0.8), 5.5, 0.62, BAR * (4 if FEED else 2), 0.05 if FEED else 0.10, ((1.0, .62, .18), (.55, .08, .0)), beatphase=0.5)
# fireworks and confetti: for half of every 8 bars. Small corners (uv 0.1) make a small, slow square of confetti
SHADERS['ncfw'] = particles(0.75, -0.45, 3.0, (8.0, 8.0), 8.0, BAR * 8 / 6, BAR * 8, 3 / 6, ((1, 1, 1), (.75, .75, .75)), beatphase=1 / 6, ball=71.3, tint=True)
# sparkler fountains: 1 bar in 4
SHADERS['ncsk'] = particles(0.035, -0.02, 9.8, (1.5, 1.5), 7.2, 1.25, BAR * 4, 0.45, ((1.0, .85, .55), (.9, .45, .12)), streak=0.035, beatphase=0.25)

import os, re
if os.environ.get('NCDEBUG') == '1':                 # paint the corner values: red = v2.x, green = v2.y, blue = v3.x
    for _k in ('ncsc', 'ncbm', 'ncsp', 'ncgl'):
        t = re.sub(r'\tm(ov|ul|ad) oD0[^\r]*\r\n', '', SHADERS[_k])
        t = t.replace('};\r\n\r\nPixelShader', '\tmov r11, v2\r\n\tmov r11.z, c9.x\r\n\tmov oD0, r11\r\n};\r\n\r\nPixelShader', 1)
        t = re.sub(r'mul(_x2)? r0, t0, v0', 'mov r0, v0', t)
        SHADERS[_k] = t.replace('AlphaBlendEnable = True', 'AlphaBlendEnable = False')
