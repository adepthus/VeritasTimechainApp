# -*- coding: utf-8 -*-
"""Seria 257–268. Dzikie żele cyberpunk powyżej banku 145–256.

Każdy preset ma własne ciało. Światło jest wspólne: rant fresnela,
rozszczepienie, kaustyka, wtrącenie i fala na powierzchni.
"""


def _shader(num, title, neon, fres, disp, caustic_pow, spin, body):
    return f"""#version 120
#ifdef GL_ES
precision mediump float;
#endif
/*
 * {num}. {title}
 * Zel cyberpunk: gestosc, zalamanienie, wtracenie, powierzchnia.
 */
varying vec2 v_uv;
uniform float u_time;
uniform vec2 u_resolution;
uniform vec3 u_rotation;
uniform float u_scale;
uniform float u_price;
uniform float u_txs;
uniform float u_fee;
uniform float u_weight;
uniform vec3 u_color_neon;
uniform float u_speed_mult;
uniform float u_warp_freq;
uniform float u_deform_amp;
uniform float u_glitch_val;
uniform float u_hue_shift;
uniform float u_show_texture;
uniform sampler2D u_texture;
uniform float u_lock_geometry;
uniform float u_lock_texture;
uniform float u_freeze_rotation;
uniform float u_bump_strength;
uniform float u_roughness;
uniform float u_glow_intensity;
uniform float u_crystal_refraction;
uniform float u_internal_fractures;
uniform float u_emboss_direction;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_waveform[64];
uniform float u_spectrum[64];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) {{ float c = cos(a), s = sin(a); return mat3(1.0,0.0,0.0, 0.0,c,-s, 0.0,s,c); }}
mat3 rotateY(float a) {{ float c = cos(a), s = sin(a); return mat3(c,0.0,s, 0.0,1.0,0.0, -s,0.0,c); }}
mat3 rotateZ(float a) {{ float c = cos(a), s = sin(a); return mat3(c,-s,0.0, s,c,0.0, 0.0,0.0,1.0); }}
float sdSphere(vec3 p, float r) {{ return length(p) - r; }}
float sdBox(vec3 p, vec3 b) {{ vec3 q = abs(p) - b; return length(max(q,0.0)) + min(max(q.x,max(q.y,q.z)),0.0); }}
float sdTorus(vec3 p, vec2 t) {{ vec2 q = vec2(length(p.xz)-t.x, p.y); return length(q)-t.y; }}
float sdOcta(vec3 p, float s) {{ p = abs(p); return (p.x+p.y+p.z-s)*0.57735; }}
float sdCapsule(vec3 pa, vec3 ba, float r) {{
    float h = clamp(dot(pa, ba) / max(dot(ba, ba), 0.0001), 0.0, 1.0);
    return length(pa - ba * h) - r;
}}
float smin(float a, float b, float k) {{
    float h = clamp(0.5 + 0.5*(b-a)/k, 0.0, 1.0);
    return mix(b, a, h) - k*h*(1.0-h);
}}
vec3 hueShift(vec3 col, float h) {{
    vec3 k = vec3(0.57735);
    float c = cos(h), s = sin(h);
    return col*c + cross(k,col)*s + k*dot(k,col)*(1.0-c);
}}
float gyroid(vec3 p, float s) {{
    p *= s;
    return abs(dot(sin(p), cos(p.zxy))) - 0.18;
}}

float map(vec3 p, float flow_t, float kick, float bass) {{
    if (u_lock_geometry < 0.5) {{
        float wave = sin(p.y * (3.0 + u_warp_freq) + flow_t * 1.3) * (0.012 + u_deform_amp * 0.02);
        p.x += wave;
        p.z += cos(p.x * 4.0 + flow_t * 0.8) * (0.01 + bass * 0.02);
        p *= 1.0 - bass * 0.04 - kick * 0.03;
    }}
{body}
}}

vec3 calcNormal(vec3 p, float flow_t, float kick, float bass) {{
    vec2 e = vec2(0.002, -0.002);
    return normalize(
        e.xyy * map(p + e.xyy, flow_t, kick, bass) +
        e.yyx * map(p + e.yyx, flow_t, kick, bass) +
        e.yxy * map(p + e.yxy, flow_t, kick, bass) +
        e.xxx * map(p + e.xxx, flow_t, kick, bass)
    );
}}

void main() {{
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float flow_t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * u_speed_mult * 0.65;
    float t_beat = fract(flow_t * 2.416667);
    float kick = exp(-8.0 * t_beat) * (0.75 + u_beat * 0.8);
    float bass = u_bass * 0.65 + kick * 0.25;

    mat3 rot = rotateZ(u_rotation.z * 0.3) * rotateY(u_rotation.y + flow_t * {spin}) * rotateX(u_rotation.x + flow_t * {spin} * 0.72);
    vec3 ro = rot * vec3(0.0, 0.02, -2.55 / max(u_scale, 0.15));
    vec3 rd = rot * normalize(vec3(uv, 1.15));

    vec3 neon = vec3({neon});
    neon = mix(neon, u_color_neon, 0.22);
    neon = hueShift(neon, u_hue_shift * 6.28318);
    vec3 hot = vec3(1.0, 0.08, 0.55);
    vec3 ice = vec3(0.15, 0.95, 1.0);

    float t = 0.0; float d = 0.0; vec3 p = vec3(0.0); bool hit = false;
    for (int i = 0; i < 48; i++) {{
        p = ro + rd * t;
        d = map(p, flow_t, kick, bass);
        if (d < 0.0015) {{ hit = true; break; }}
        t += d * 0.82;
        if (t > 8.0) break;
    }}

    float ruv = length(uv);
    vec3 col = vec3(0.012, 0.01, 0.028);
    col += ice * (0.035 / (ruv * 1.6 + 0.4));
    float grid = smoothstep(0.02, 0.0, abs(fract(uv.y * 18.0) - 0.5)) * 0.08;
    col += hot * grid * (0.25 + u_treble);

    if (hit) {{
        vec3 n = calcNormal(p, flow_t, kick, bass);
        vec3 l1 = normalize(vec3(0.45, 0.9, -0.55));
        float ndv = max(0.0, dot(-rd, n));
        float fres = pow(1.0 - ndv, {fres});
        float fres_r = pow(1.0 - max(0.0, dot(-rd, normalize(n + vec3({disp}, 0.0, 0.0)))), {fres});
        float fres_b = pow(1.0 - max(0.0, dot(-rd, normalize(n - vec3({disp}, 0.0, 0.0)))), {fres});
        vec3 rim = vec3(fres_r, fres * 0.85, fres_b);
        float diff = 0.35 + 0.55 * max(0.0, dot(n, l1));
        float spec = pow(max(0.0, dot(reflect(-l1, n), -rd)), {caustic_pow});
        float incl = smoothstep(0.42, 0.08, length(p));
        vec3 gel = mix(neon * 0.18, neon, diff);
        gel = mix(gel, hot, incl * 0.55);
        gel = mix(gel, vec3(0.02, 0.0, 0.04), incl * u_internal_fractures);
        col = gel;
        col += rim * (0.9 + u_glow_intensity * 0.8 + kick * 0.3);
        col += vec3(1.0, 0.95, 0.85) * spec * (0.55 + u_crystal_refraction * 0.15);
        col += ice * spec * bass * 0.2;
        float fog = 1.0 - exp(-t * 0.12);
        col = mix(col, vec3(0.02, 0.0, 0.05), fog * 0.4);
    }} else {{
        col += neon * pow(max(0.0, 1.0 - ruv), 5.0) * 0.18;
    }}
    col *= smoothstep(1.65, 0.35, ruv);
    gl_FragColor = vec4(col, 1.0);
}}
"""


_BODIES = {
    257: (
        "Cyber Gel Cyan Meniscus",
        "0.05, 0.95, 1.0",
        "3.4",
        "0.08",
        "18.0",
        "0.07",
        """    float box = sdBox(p, vec3(0.52));
    float sph = sdSphere(p, 0.70);
    float body = smin(box, sph, 0.32);
    body += sin(p.y * 10.0 + flow_t * 1.7) * 0.018;
    return body;""",
    ),
    258: (
        "Cyber Gel Magenta Caustic",
        "1.0, 0.05, 0.62",
        "2.4",
        "0.14",
        "10.0",
        "0.05",
        """    float shell = abs(sdSphere(p, 0.60)) - 0.045;
    float flake = sdOcta(p, 0.28 + kick * 0.04);
    return smin(shell, flake, 0.14);""",
    ),
    259: (
        "Cyber Gel Acid Rain Slab",
        "0.55, 1.0, 0.12",
        "4.2",
        "0.06",
        "22.0",
        "0.04",
        """    float slab = sdBox(p, vec3(0.72, 0.16, 0.72));
    vec3 q = p;
    q.x = mod(q.x + 0.35, 0.35) - 0.175;
    q.z = mod(q.z + 0.35, 0.35) - 0.175;
    float drip = sdCapsule(q - vec3(0.0, 0.12, 0.0), vec3(0.0, -0.62, 0.0), 0.03 + kick * 0.02);
    return smin(slab, drip, 0.09);""",
    ),
    260: (
        "Cyber Gel Chrome Void",
        "0.72, 0.82, 0.95",
        "5.0",
        "0.04",
        "40.0",
        "0.06",
        """    float room = sdBox(p, vec3(0.68));
    float hole = sdSphere(p, 0.40 + bass * 0.04);
    return max(room, -hole);""",
    ),
    261: (
        "Cyber Gel Dispersion Tear",
        "0.15, 0.85, 1.0",
        "2.2",
        "0.22",
        "14.0",
        "0.08",
        """    float tear = sdSphere(p - vec3(0.0, 0.16, 0.0), 0.46);
    tear = smin(tear, sdSphere(p - vec3(0.0, -0.34, 0.0), 0.15), 0.22);
    float ring = sdTorus(p, vec2(0.58, 0.028));
    return smin(tear, ring, 0.06);""",
    ),
    262: (
        "Cyber Gel Viscous Hotline",
        "1.0, 0.12, 0.42",
        "3.0",
        "0.1",
        "16.0",
        "0.045",
        """    vec3 a = vec3(sin(flow_t * 0.40), 0.08, cos(flow_t * 0.33)) * 0.36;
    vec3 b = vec3(cos(flow_t * 0.27), sin(flow_t * 0.36) * 0.4, 0.05);
    float d = sdSphere(p - a, 0.28 + bass * 0.05);
    d = smin(d, sdSphere(p - b * 0.55, 0.24), 0.24);
    d = smin(d, sdSphere(p, 0.20 + kick * 0.07), 0.26);
    return d;""",
    ),
    263: (
        "Cyber Gel Grid Fresnel",
        "0.1, 0.75, 1.0",
        "4.8",
        "0.05",
        "28.0",
        "0.09",
        """    float box = sdBox(p, vec3(0.56));
    float g = gyroid(p, 5.2);
    return box + g * 0.07;""",
    ),
    264: (
        "Cyber Gel Toxic Flake",
        "0.35, 1.0, 0.25",
        "2.8",
        "0.12",
        "12.0",
        "0.055",
        """    float gel = sdSphere(p, 0.66);
    vec3 q = fract(p * 2.6) - 0.5;
    float flake = sdOcta(q, 0.16);
    return smin(gel, flake, 0.1);""",
    ),
    265: (
        "Cyber Gel Night Market Mercury",
        "0.82, 0.9, 1.0",
        "6.2",
        "0.03",
        "48.0",
        "0.035",
        """    float rod = sdCapsule(p - vec3(-0.38, 0.0, 0.0), vec3(0.76, 0.0, 0.0), 0.2);
    float bulge = sdSphere(p + vec3(0.0, -0.04, 0.0), 0.32 + kick * 0.05);
    return smin(rod, bulge, 0.2);""",
    ),
    266: (
        "Cyber Gel Glitch Meniscus",
        "1.0, 0.0, 0.75",
        "3.6",
        "0.16",
        "20.0",
        "0.11",
        """    vec3 q = p;
    float slice = step(0.62, fract(sin(floor(p.y * 7.0) * 12.9898 + flow_t) * 43758.5453));
    q.x += (slice - 0.5) * 0.22;
    float d = sdBox(q, vec3(0.5, 0.64, 0.5));
    return d + sin(p.y * 16.0 + flow_t * 2.0) * 0.012;""",
    ),
    267: (
        "Cyber Gel Dual Rim Jelly",
        "0.0, 1.0, 0.85",
        "3.1",
        "0.11",
        "15.0",
        "0.05",
        """    float outer = sdBox(p, vec3(0.64));
    float inner = sdBox(p, vec3(0.36));
    float shell = max(outer, -inner);
    float core = sdSphere(p, 0.16 + kick * 0.06);
    return min(shell, core);""",
    ),
    268: (
        "Cyber Gel Black Ice Monolith",
        "0.35, 0.7, 1.0",
        "5.5",
        "0.07",
        "36.0",
        "0.03",
        """    float mono = sdBox(p, vec3(0.26, 0.86, 0.26));
    float chip = sdBox(p - vec3(0.0, 0.18, 0.28), vec3(0.16, 0.07, 0.02));
    float gel = smin(mono, chip, 0.05);
    gel += sin(p.y * 8.0 + flow_t) * 0.01;
    return gel;""",
    ),
}


GEL_CYBER_PRESETS = {}
for _num, (_title, _neon, _fres, _disp, _caust, _spin, _body) in _BODIES.items():
    GEL_CYBER_PRESETS[f"{_num}. {_title}"] = _shader(
        _num, _title, _neon, _fres, _disp, _caust, _spin, _body
    )
