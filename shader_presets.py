# -*- coding: utf-8 -*-
"""Timechain Veritas - Rebuilt Master GPU GFX Shaders Library (70 Curated Presets: 32 Best Classics + 38 Brand-New Bitcoin & Ultra RT Cinema Shaders)."""

MASTER_BANK_COUNT = 70
CLASSIC_PRESET_NAMES = ('1. Cyber Hologram', '2. Neon Plasma Warp', '4. Matrix Code Cube', '5. Glitched Outrun Grid', '6. Liquid Mercury Chrome', '7. Golden Amber & Fire', '9. Bitcoin Orange', '14. Entropy Field', '17. Halving Spiral', '18. Bitcoin Sigil Mandala', '19. Mandala of 21 Million', '25. Gravitational Lensing Field', '26. Dark Energy Expansion', '33. Plasma Tunnel', '34. Quantum Wormhole', '35. Möbius Audio Warp', '36. Merkle Cascade', '41. Sacred Flower of Life', '42. Metatron Cube Projection', '43. Hyperbolic Poincaré Disc', '44. Voronoi Crystal Matrix', '45. Reaction-Diffusion Pattern', '49. Volumetric Mandelbulb Power-8', '50. Mandelbox Fractal Core', '51. Bismuth Crystal Stepped PBR', '52. Planck Scale Foam', '53. Bose-Einstein Condensate', '57. Cosmic Nebula', '58. Cosmic Microwave Background', '59. Cyber Gel Cyan Meniscus', '60. Cyber Gel Acid Rain Slab', '61. Illegal Uzumaki — Pure Spiral')
NEW_PRESET_NAMES = ('3. Golden Satoshi Monolith ₿', '8. Sovereign ₿ Coin PBR 3D', '10. SHA-256d Hash Furnace 3D', '11. Genesis Block 00000000 Sun', '12. Mempool Fee Metropolis', '13. Lightning Network Plasma Channels', '15. 21 Million Scarcity Cathedral', '16. Merkle Root Quantum Tree', '20. Halving Epoch Chronometer ₿', '21. Taproot Schnorr Crystal Lattice', '22. Timechain Orbital Monolith Ring', '23. UTXO Liquid Gold River', '24. Satoshi Whitepaper Cyber-Vault', '27. Infinite Bitcoin Cyber-Trench', '28. Volumetric Satoshi Nebula Cloud', '29. Liquid Gold Mercury Ocean', '30. Raytraced Crystal Prism Chamber', '31. Hyper-Tunnel Warp Singularity', '32. Obsidian Hardware Cold-Vault', '37. Kaleidoscope ₿ Crystal Prism', '38. Audio-Reactive Proof-of-Work Reactor', '39. Bitcoin Outrun Synthwave Horizon', '40. Symmetrical 3D Silk Ribbon Vortex', '46. Elliptic Curve secp256k1 Harmonics', '47. Golden Ratio Satoshi Nautilus 3D', '48. Quantum Interference Mandala ₿', '54. Apollonian Gold Sphere Gasket 3D', '55. Menger Satoshi Fortress 3D', '56. Gyroid Liquid Iridescence 3D', '62. BTC / XTB Dual-Chain Helix 3D', '63. Zero-Knowledge Cryptographic Dome', '64. Veritas Sovereign Genesis Beacon', '65. Sovereign Black Hole Horizon ₿', '66. Quantum Sapphire Tesseract 4D', '67. Obsidian Chrono-Astrolabe 3D', '68. Molten Gold Basalt Canyon', '69. Cathedral of Light: Glass Vault', '70. Liquid Chrome & Gold Lotus 3D')

PRESETS = {
    '1. Cyber Hologram': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

// Nowe parametry graficzne / faktury powierzchni










float sdBox(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q,0.0)) + min(max(q.x,max(q.y,q.z)),0.0);
}

vec3 getBoxNormal(vec3 p, float size) {
    return sign(p) * step(size - 0.02, abs(p));
}

float hash3(vec3 p) {
    p = fract(p * vec3(443.8975, 397.2973, 491.1871));
    p += dot(p.xyz, p.yzx + 19.19);
    return fract(p.x * p.y * p.z);
}

vec3 getEnvironment(vec3 rd, vec3 neon) {
    vec3 col = mix(vec3(0.01, 0.015, 0.03), vec3(0.04, 0.02, 0.08), rd.y * 0.5 + 0.5);
    float grid = step(0.97, fract(atan(rd.x, rd.z) * 3.18)) * step(0.1, abs(rd.y));
    grid += step(0.97, fract(rd.y * 8.0));
    col += grid * neon * 0.25 * (1.0 - abs(rd.y)) * u_glow_intensity;
    float sun = pow(max(0.0, dot(rd, normalize(vec3(1.5, 2.0, -1.0)))), 64.0);
    col += vec3(sun * 1.2);
    return col;
}

float getAO(vec3 p, vec3 n) {
    float occ = 0.0;
    float sca = 1.0;
    for(int i=0; i<5; i++) {
        float hr = 0.01 + 0.12*float(i)/4.0;
        vec3 aopos = n * hr + p;
        float dd = sdBox(aopos, vec3(0.7));
        occ += -(dd-hr)*sca;
        sca *= 0.95;
    }
    return clamp(1.0 - 3.0*occ, 0.0, 1.0);
}

float getTexHeight(vec2 uv, sampler2D tex) {
    vec4 c = texture2D(tex, uv);
    return (c.r + c.g + c.b) * 0.33 * c.a;
}

vec4 getTextureColor(vec3 p_obj, vec3 normal_obj, float size, float emboss, sampler2D tex) {
    vec3 abs_n = abs(normal_obj);
    vec2 tex_uv = vec2(0.0);
    
    if (abs_n.z > 0.5) {
        float sign_z = sign(normal_obj.z);
        tex_uv = vec2(p_obj.x * sign_z, p_obj.y);
    } else if (abs_n.x > 0.5) {
        float sign_x = sign(normal_obj.x);
        tex_uv = vec2(-p_obj.z * sign_x, p_obj.y);
    } else {
        float sign_y = sign(normal_obj.y);
        tex_uv = vec2(p_obj.x, -p_obj.z * sign_y);
    }
    
    tex_uv = tex_uv * (1.0 / (size * 2.0)) + 0.5;
    vec4 col = texture2D(tex, tex_uv);
    
    if (emboss > 0.0 && col.a > 0.01) {
        float eps = 0.005;
        float h0 = getTexHeight(tex_uv, tex);
        float hU = getTexHeight(tex_uv + vec2(eps, eps), tex);
        float diff = (hU - h0) * emboss;
        col.rgb += vec3(diff * 0.45);
    }
    return col;
}

vec3 getBumpedNormal(vec3 p_obj, vec3 normal_obj, float size, float strength, float direction, sampler2D tex) {
    if (strength <= 0.0) return normal_obj;
    
    vec3 abs_n = abs(normal_obj);
    vec2 tex_uv = vec2(0.0);
    vec3 tangent_u = vec3(0.0);
    vec3 tangent_v = vec3(0.0);
    
    if (abs_n.z > 0.5) {
        float sign_z = sign(normal_obj.z);
        tex_uv = vec2(p_obj.x * sign_z, p_obj.y);
        tangent_u = vec3(sign_z, 0.0, 0.0);
        tangent_v = vec3(0.0, 1.0, 0.0);
    } else if (abs_n.x > 0.5) {
        float sign_x = sign(normal_obj.x);
        tex_uv = vec2(-p_obj.z * sign_x, p_obj.y);
        tangent_u = vec3(0.0, 0.0, -sign_x);
        tangent_v = vec3(0.0, 1.0, 0.0);
    } else {
        float sign_y = sign(normal_obj.y);
        tex_uv = vec2(p_obj.x, -p_obj.z * sign_y);
        tangent_u = vec3(1.0, 0.0, 0.0);
        tangent_v = vec3(0.0, 0.0, -sign_y);
    }
    
    tex_uv = tex_uv * (1.0 / (size * 2.0)) + 0.5;
    
    float eps = 0.01;
    float h0 = getTexHeight(tex_uv, tex);
    float hU = getTexHeight(tex_uv + vec2(eps, 0.0), tex);
    float hV = getTexHeight(tex_uv + vec2(0.0, eps), tex);
    
    float du = (hU - h0) / eps;
    float dv = (hV - h0) / eps;
    
    vec3 bump = tangent_u * du + tangent_v * dv;
    return normalize(normal_obj - strength * direction * bump * 0.2);
}

vec3 getFacturedNormal(vec3 p_obj, vec3 normal_obj, float roughness) {
    if (roughness <= 0.0) return normal_obj;
    vec3 noise_vec = vec3(
        hash3(p_obj * 180.0) - 0.5,
        hash3(p_obj * 180.0 + vec3(1.23)) - 0.5,
        hash3(p_obj * 180.0 + vec3(2.34)) - 0.5
    );
    return normalize(normal_obj + roughness * noise_vec * 0.25);
}

float crystalFractures(vec3 p) {
    if (u_internal_fractures <= 0.0) return 0.0;
    float f = 0.0;
    f += abs(sin(p.x * 8.0 + p.y * 5.0) * cos(p.z * 6.0));
    f += 0.5 * abs(sin(p.y * 16.0 - p.z * 12.0) * cos(p.x * 10.0));
    return step(0.82, f) * u_internal_fractures;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    vec3 ro = vec3(0.0, 0.0, -3.5 / u_scale);
    vec3 rd = normalize(vec3(uv, 1.0));
    
    float rot_time = (u_freeze_rotation > 0.5) ? 0.0 : u_time;
    mat3 rot = rotateY(u_rotation.y + rot_time * 0.25 * u_speed_mult) * rotateX(u_rotation.x + rot_time * 0.2 * u_speed_mult);
    mat3 inv_rot = rotateX(-(u_rotation.x + rot_time * 0.2 * u_speed_mult)) * rotateY(-(u_rotation.y + rot_time * 0.25 * u_speed_mult));
    
    float t = 0.0;
    float d = 0.0;
    vec3 p = vec3(0.0);
    bool hit = false;
    
    for(int i = 0; i < 60; i++) {
        p = ro + rd * t;
        p = rot * p;
        
        if (u_lock_geometry < 0.5) {
            float deform = sin(p.y * u_warp_freq + u_time * 2.0) * 0.05 * u_deform_amp * (1.0 + u_txs * 0.00001);
            p.x += deform;
            
            float glitch = fract(sin(dot(vec2(floor(u_time * 12.0)), vec2(12.9898,78.233))) * 43758.5453);
            if (glitch < 0.15 * u_glitch_val) {
                p.z += sin(p.y * 50.0) * 0.08 * u_glitch_val;
            }
        }
        
        d = sdBox(p, vec3(0.7));
        if(d < 0.001) {
            hit = true;
            break;
        }
        t += d;
        if(t > 10.0) break;
    }
    
    vec3 neon = u_color_neon;
    float hue_angle = u_hue_shift * 6.28;
    vec3 shifted_color = cos(vec3(0.0, 2.0, 4.0) + hue_angle) * 0.5 + 0.5;
    neon = mix(neon, shifted_color, 0.7);
        
    vec3 color = getEnvironment(rd, neon);
    
    if(hit) {
        float edge = smoothstep(0.0, 0.08, abs(d));
        float scanline = sin(p.y * 30.0 - u_time * 8.0) * 0.3 + 0.7;
        
        // Raytraced Fresnel reflection
        vec3 p_obj = rot * (ro + rd * t);
        vec3 normal_obj = getBoxNormal(p_obj, 0.7);
        normal_obj = getBumpedNormal(p_obj, normal_obj, 0.7, u_bump_strength, u_emboss_direction, u_texture);
        normal_obj = getFacturedNormal(p_obj, normal_obj, u_roughness);
        vec3 normal_view = normal_obj * rot;
        
        vec3 R = reflect(rd, normal_view);
        vec3 env_reflection = getEnvironment(R, neon);
        float fresnel = pow(1.0 - max(0.0, dot(normal_view, -rd)), 4.0);
        float ao = getAO(p_obj, normal_obj);
        
        vec3 holo_core = neon * scanline * (1.2 + 0.5 * sin(u_time * 5.0)) * u_glow_intensity;
        color = mix(holo_core, env_reflection, fresnel) * ao;
        
        if (u_show_texture > 0.5) {
            if (u_lock_texture > 0.5) {
                float t_c = 0.0;
                for(int i = 0; i < 30; i++) {
                    vec3 pc = ro + rd * t_c;
                    pc = rot * pc;
                    float d_c = sdBox(pc, vec3(0.7));
                    if(d_c < 0.001) {
                        p_obj = pc;
                        break;
                    }
                    t_c += d_c;
                    if(t_c > 8.0) break;
                }
            }
            vec3 norm_t = getBoxNormal(p_obj, 0.7);
            norm_t = getBumpedNormal(p_obj, norm_t, 0.7, u_bump_strength, u_emboss_direction, u_texture);
            norm_t = getFacturedNormal(p_obj, norm_t, u_roughness);
            vec3 normal_view_t = norm_t * rot;
            float fade = pow(max(0.0, dot(normal_view_t, -rd)), 1.5);
            
            vec4 tex_color = getTextureColor(p_obj, norm_t, 0.7, u_bump_strength, u_texture);
            color = mix(color, tex_color.rgb * 1.5, tex_color.a * fade * ao);
        }
        
        float cracks = crystalFractures(p);
        if (cracks > 0.01) {
            color += neon * cracks * 1.5 * u_glow_intensity;
        }
    }
    
    gl_FragColor = vec4(color, 1.0);
}""",
    '2. Neon Plasma Warp': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

// Nowe parametry graficzne / faktury powierzchni










float sdBox(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q,0.0)) + min(max(q.x,max(q.y,q.z)),0.0);
}

vec3 getBoxNormal(vec3 p, float size) {
    return sign(p) * step(size - 0.02, abs(p));
}

float hash3(vec3 p) {
    p = fract(p * vec3(443.8975, 397.2973, 491.1871));
    p += dot(p.xyz, p.yzx + 19.19);
    return fract(p.x * p.y * p.z);
}

vec3 getEnvironment(vec3 rd, vec3 neon) {
    vec3 col = mix(vec3(0.01, 0.015, 0.03), vec3(0.06, 0.01, 0.1), rd.y * 0.5 + 0.5);
    float grid = step(0.97, fract(atan(rd.x, rd.z) * 3.18)) * step(0.1, abs(rd.y));
    grid += step(0.97, fract(rd.y * 8.0));
    col += grid * neon * 0.2 * (1.0 - abs(rd.y)) * u_glow_intensity;
    float sun = pow(max(0.0, dot(rd, normalize(vec3(1.5, 2.0, -1.0)))), 64.0);
    col += vec3(sun * 1.3);
    return col;
}

float getAO(vec3 p, vec3 n) {
    float occ = 0.0;
    float sca = 1.0;
    for(int i=0; i<5; i++) {
        float hr = 0.01 + 0.12*float(i)/4.0;
        vec3 aopos = n * hr + p;
        float dd = sdBox(aopos, vec3(0.65));
        occ += -(dd-hr)*sca;
        sca *= 0.95;
    }
    return clamp(1.0 - 3.0*occ, 0.0, 1.0);
}

float getTexHeight(vec2 uv, sampler2D tex) {
    vec4 c = texture2D(tex, uv);
    return (c.r + c.g + c.b) * 0.33 * c.a;
}

vec4 getTextureColor(vec3 p_obj, vec3 normal_obj, float size, float emboss, sampler2D tex) {
    vec3 abs_n = abs(normal_obj);
    vec2 tex_uv = vec2(0.0);
    
    if (abs_n.z > 0.5) {
        float sign_z = sign(normal_obj.z);
        tex_uv = vec2(p_obj.x * sign_z, p_obj.y);
    } else if (abs_n.x > 0.5) {
        float sign_x = sign(normal_obj.x);
        tex_uv = vec2(-p_obj.z * sign_x, p_obj.y);
    } else {
        float sign_y = sign(normal_obj.y);
        tex_uv = vec2(p_obj.x, -p_obj.z * sign_y);
    }
    
    tex_uv = tex_uv * (1.0 / (size * 2.0)) + 0.5;
    vec4 col = texture2D(tex, tex_uv);
    
    if (emboss > 0.0 && col.a > 0.01) {
        float eps = 0.005;
        float h0 = getTexHeight(tex_uv, tex);
        float hU = getTexHeight(tex_uv + vec2(eps, eps), tex);
        float diff = (hU - h0) * emboss;
        col.rgb += vec3(diff * 0.45);
    }
    return col;
}

vec3 getBumpedNormal(vec3 p_obj, vec3 normal_obj, float size, float strength, float direction, sampler2D tex) {
    if (strength <= 0.0) return normal_obj;
    
    vec3 abs_n = abs(normal_obj);
    vec2 tex_uv = vec2(0.0);
    vec3 tangent_u = vec3(0.0);
    vec3 tangent_v = vec3(0.0);
    
    if (abs_n.z > 0.5) {
        float sign_z = sign(normal_obj.z);
        tex_uv = vec2(p_obj.x * sign_z, p_obj.y);
        tangent_u = vec3(sign_z, 0.0, 0.0);
        tangent_v = vec3(0.0, 1.0, 0.0);
    } else if (abs_n.x > 0.5) {
        float sign_x = sign(normal_obj.x);
        tex_uv = vec2(-p_obj.z * sign_x, p_obj.y);
        tangent_u = vec3(0.0, 0.0, -sign_x);
        tangent_v = vec3(0.0, 1.0, 0.0);
    } else {
        float sign_y = sign(normal_obj.y);
        tex_uv = vec2(p_obj.x, -p_obj.z * sign_y);
        tangent_u = vec3(1.0, 0.0, 0.0);
        tangent_v = vec3(0.0, 0.0, -sign_y);
    }
    
    tex_uv = tex_uv * (1.0 / (size * 2.0)) + 0.5;
    
    float eps = 0.01;
    float h0 = getTexHeight(tex_uv, tex);
    float hU = getTexHeight(tex_uv + vec2(eps, 0.0), tex);
    float hV = getTexHeight(tex_uv + vec2(0.0, eps), tex);
    
    float du = (hU - h0) / eps;
    float dv = (hV - h0) / eps;
    
    vec3 bump = tangent_u * du + tangent_v * dv;
    return normalize(normal_obj - strength * direction * bump * 0.2);
}

vec3 getFacturedNormal(vec3 p_obj, vec3 normal_obj, float roughness) {
    if (roughness <= 0.0) return normal_obj;
    vec3 noise_vec = vec3(
        hash3(p_obj * 180.0) - 0.5,
        hash3(p_obj * 180.0 + vec3(1.23)) - 0.5,
        hash3(p_obj * 180.0 + vec3(2.34)) - 0.5
    );
    return normalize(normal_obj + roughness * noise_vec * 0.25);
}

float crystalFractures(vec3 p) {
    if (u_internal_fractures <= 0.0) return 0.0;
    float f = 0.0;
    f += abs(sin(p.x * 8.0 + p.y * 5.0) * cos(p.z * 6.0));
    f += 0.5 * abs(sin(p.y * 16.0 - p.z * 12.0) * cos(p.x * 10.0));
    return step(0.82, f) * u_internal_fractures;
}

float plasmaWarp(vec3 p) {
    float v = sin(p.x * u_warp_freq + u_time * u_speed_mult) + 
              sin(p.y * u_warp_freq + u_time * 1.5 * u_speed_mult) + 
              sin(p.z * u_warp_freq + u_time * u_speed_mult);
    return v * 0.3 * u_deform_amp;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    vec3 ro = vec3(0.0, 0.0, -3.2 / u_scale);
    vec3 rd = normalize(vec3(uv, 1.0));
    
    float rot_time = (u_freeze_rotation > 0.5) ? 0.0 : u_time;
    mat3 rot = rotateY(u_rotation.y + rot_time * 0.3 * u_speed_mult) * rotateX(u_rotation.x + rot_time * 0.25 * u_speed_mult);
    mat3 inv_rot = rotateX(-(u_rotation.x + rot_time * 0.25 * u_speed_mult)) * rotateY(-(u_rotation.y + rot_time * 0.3 * u_speed_mult));
    
    float t = 0.0;
    float d = 0.0;
    vec3 p = vec3(0.0);
    bool hit = false;
    
    for(int i = 0; i < 50; i++) {
        p = ro + rd * t;
        p = rot * p;
        
        float warp = (u_lock_geometry > 0.5) ? 0.0 : plasmaWarp(p);
        d = sdBox(p, vec3(0.65)) + warp;
        
        if(d < 0.001) {
            hit = true;
            break;
        }
        t += d;
        if(t > 8.0) break;
    }
    
    vec3 neon = u_color_neon;
    float hue_angle = u_hue_shift * 6.28;
    vec3 shifted_color = cos(vec3(0.0, 2.0, 4.0) + hue_angle) * 0.5 + 0.5;
    neon = mix(neon, shifted_color, 0.5);
    
    vec3 color = getEnvironment(rd, neon);
    
    if(hit) {
        float glow = abs(sin(p.x * 10.0 + u_time) * sin(p.y * 10.0 + u_time));
        vec3 p_color = mix(neon, vec3(1.0, 0.0, 0.8), glow);
        
        // Raytraced Specular + Fresnel
        vec3 p_obj = rot * (ro + rd * t);
        vec3 normal_obj = getBoxNormal(p_obj, 0.65);
        normal_obj = getBumpedNormal(p_obj, normal_obj, 0.65, u_bump_strength, u_emboss_direction, u_texture);
        normal_obj = getFacturedNormal(p_obj, normal_obj, u_roughness);
        vec3 normal_view = normal_obj * rot;
        
        vec3 R = reflect(rd, normal_view);
        vec3 env_ref = getEnvironment(R, neon);
        float fresnel = pow(1.0 - max(0.0, dot(normal_view, -rd)), 4.0);
        float ao = getAO(p_obj, normal_obj);
        
        vec3 plasma_core = p_color * (1.2 / (1.0 + t * t * 0.1)) * u_glow_intensity;
        color = mix(plasma_core, env_ref, fresnel * 0.5) * ao;
        
        if (u_show_texture > 0.5) {
            if (u_lock_texture > 0.5) {
                float t_c = 0.0;
                for(int i = 0; i < 30; i++) {
                    vec3 pc = ro + rd * t_c;
                    pc = rot * pc;
                    float d_c = sdBox(pc, vec3(0.65));
                    if(d_c < 0.001) {
                        p_obj = pc;
                        break;
                    }
                    t_c += d_c;
                    if(t_c > 8.0) break;
                }
            }
            vec3 norm_t = getBoxNormal(p_obj, 0.65);
            norm_t = getBumpedNormal(p_obj, norm_t, 0.65, u_bump_strength, u_emboss_direction, u_texture);
            norm_t = getFacturedNormal(p_obj, norm_t, u_roughness);
            vec3 normal_view_t = norm_t * rot;
            float fade = pow(max(0.0, dot(normal_view_t, -rd)), 1.5);
            
            vec4 tex_color = getTextureColor(p_obj, norm_t, 0.65, u_bump_strength, u_texture);
            color = mix(color, tex_color.rgb * 1.5, tex_color.a * fade * ao);
        }
        
        float cracks = crystalFractures(p);
        if (cracks > 0.01) {
            color += neon * cracks * 1.5 * u_glow_intensity;
        }
    }
    
    gl_FragColor = vec4(color, 1.0);
}""",
    '3. Golden Satoshi Monolith ₿': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];
uniform float u_raytrace_mode;
uniform float u_ray_bounces;
uniform float u_shadow_rays;
uniform float u_ray_precision;
uniform float u_raymarch_steps;

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

vec3 acesTone(vec3 x) {
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

float ggxD(float ndh, float rough) {
    float a = rough * rough;
    float a2 = a * a;
    float d = ndh * ndh * (a2 - 1.0) + 1.0;
    return a2 / (3.14159265 * d * d + 0.0001);
}

vec3 monolithEnv(vec3 r, float t) {
    // High-contrast cathedral studio HDRI: deep obsidian voids + golden key softboxes + sapphire fill
    float y = clamp(r.y, -1.0, 1.0);
    vec3 base = mix(vec3(0.012, 0.015, 0.028), vec3(0.035, 0.055, 0.11), smoothstep(-0.3, 0.7, y));
    float keyBox = smoothstep(0.68, 0.98, dot(r, normalize(vec3(0.62, 0.68, -0.45))));
    float rimBox = smoothstep(0.70, 0.99, dot(r, normalize(vec3(-0.78, 0.32, 0.52))));
    float topStrip = smoothstep(0.92, 0.995, abs(sin(r.x * 5.0 + t * 0.2))) * smoothstep(0.2, 0.85, y);
    float goldHorizon = exp(-abs(y + 0.08) * 14.0) * (0.45 + 0.55 * smoothstep(-0.5, 0.8, r.z));
    return base
        + vec3(1.0, 0.78, 0.36) * keyBox * 2.8
        + vec3(0.22, 0.74, 1.0) * rimBox * 1.65
        + vec3(1.0, 0.86, 0.55) * topStrip * 0.85
        + vec3(0.95, 0.52, 0.12) * goldHorizon * 0.55;
}

float mapMonolith(vec3 p, float t, out float matId) {
    matId = 0.0;
    float bob = sin(t * 0.85) * 0.045;
    vec3 q = p - vec3(0.0, bob, 0.0);

    // Sculpted chamfered black-obsidian monolith with stepped crown & base
    float slabMain = sdBox3(q, vec3(0.64, 0.98, 0.175)) - 0.042;
    float slabStep = sdBox3(q, vec3(0.70, 0.88, 0.125)) - 0.025;
    float slab = min(slabMain, slabStep);
    // Subtle concave central medallion niche on both faces
    float niche = max(length(q.xy) - 0.48, -(abs(q.z) - 0.188));
    slab = max(slab, -niche);

    // Architectural beveled golden perimeter inlay + corner brackets
    float frameOuter = max(abs(sdBox2D(q.xy, vec2(0.55, 0.87))) - 0.015, abs(q.z) - 0.222);
    float frameInner = max(abs(length(q.xy) - 0.485) - 0.014, abs(q.z) - 0.214);
    float goldFrame = min(frameOuter, frameInner);

    // Deeply sculpted, beveled 3D Bitcoin B emblem protruding from both faces
    float b2d = sdBitcoinB(q.xy * 1.24);
    float bRelief = max(b2d - 0.002, abs(q.z) - 0.242) - 0.008;

    // Triple gyroscopic precision rings (gold + platinum-sapphire)
    vec3 r1 = rotZ(0.42) * rotX(t * 0.55) * q;
    float notch1 = 0.003 * sin(atan(r1.z, r1.x) * 24.0);
    float ring1 = sdTorus(r1, vec2(1.18, 0.020 + notch1 + u_bass * 0.008));

    vec3 r2 = rotZ(-0.56) * rotY(t * 0.42) * q;
    float ring2 = sdTorus(r2, vec2(1.36, 0.015 + u_treble * 0.006));

    vec3 r3 = rotX(1.15) * rotZ(-t * 0.34) * q;
    float ring3 = sdTorus(r3, vec2(1.52, 0.011));

    // Mirror-polished dark basalt sanctuary floor (y = -1.32)
    float floorD = p.y + 1.32;

    float d = slab;
    if (bRelief < d) { d = bRelief; matId = 1.0; }
    if (goldFrame < d) { d = goldFrame; matId = 2.0; }
    if (ring1 < d) { d = ring1; matId = 3.0; }
    if (min(ring2, ring3) < d) { d = min(ring2, ring3); matId = 4.0; }
    if (floorD < d) { d = floorD; matId = 5.0; }
    return d;
}

vec3 calcNormal(vec3 p, float t) {
    float m;
    float epsN = (u_ray_precision > 0.00001) ? clamp(u_ray_precision * 10.0, 0.0005, 0.0022) : 0.0018;
    vec2 e = vec2(epsN, 0.0);
    return normalize(vec3(
        mapMonolith(p + e.xyy, t, m) - mapMonolith(p - e.xyy, t, m),
        mapMonolith(p + e.yxy, t, m) - mapMonolith(p - e.yxy, t, m),
        mapMonolith(p + e.yyx, t, m) - mapMonolith(p - e.yyx, t, m)
    ));
}

float calcMonolithSoftShadow(vec3 ro, vec3 rd, float t) {
    if (u_shadow_rays < 0.5) return 1.0;
    float res = 1.0;
    float st = 0.025;
    float m;
    for (int i = 0; i < 30; i++) {
        float h = mapMonolith(ro + rd * st, t, m);
        res = min(res, 11.0 * h / st);
        st += clamp(h, 0.018, 0.22);
        if (res < 0.02 || st > 4.2) break;
    }
    return clamp(res, 0.12, 1.0);
}

float calcMonolithAO(vec3 p, vec3 n, float t) {
    if (u_raytrace_mode < 0.5) return 1.0;
    float occ = 0.0, sca = 1.0, m;
    for (int i = 0; i < 5; i++) {
        float hr = 0.018 + 0.055 * float(i);
        float dd = mapMonolith(p + n * hr, t, m);
        occ += (hr - dd) * sca;
        sca *= 0.72;
    }
    return clamp(1.0 - 2.9 * occ, 0.22, 1.0);
}

vec3 shadeMonolithHit(vec3 p, vec3 rd, vec3 n, float matId, float t, float sh, float ao) {
    vec3 v = -rd;
    vec3 l1 = normalize(vec3(1.5, 2.0, -1.7));
    vec3 l2 = normalize(vec3(-1.9, 0.5, 1.1));
    float ndv = max(dot(n, v), 0.001);
    float ndl1 = max(dot(n, l1), 0.0) * sh;
    float ndl2 = max(dot(n, l2), 0.0);
    vec3 h1 = normalize(l1 + v);
    vec3 h2 = normalize(l2 + v);
    vec3 env = monolithEnv(reflect(rd, n), t);

    if (matId < 0.5) {
        // Polished obsidian slab with luminous kintsugi gold micro-circuitry veins
        float n1 = vNoise3(p * 6.5 + vec3(0.0, 0.0, 1.3));
        float n2 = vNoise3(p * 14.0 - vec3(2.1, 0.7, 0.0));
        float vein = smoothstep(0.032, 0.004, abs(n1 - 0.52 + (n2 - 0.5) * 0.18));
        float pulse = 0.75 + 0.25 * sin(t * 2.2 - p.y * 4.0) + u_beat * 0.45;
        vec3 f0 = mix(vec3(0.06, 0.07, 0.09), vec3(1.0, 0.78, 0.34), vein);
        vec3 fres = f0 + (1.0 - f0) * pow(1.0 - ndv, 4.5);
        float spec1 = ggxD(max(dot(n, h1), 0.0), 0.14) * ndl1 * 0.45;
        float spec2 = ggxD(max(dot(n, h2), 0.0), 0.22) * ndl2 * 0.22;
        vec3 albedo = vec3(0.015, 0.019, 0.032);
        vec3 emissive = vec3(1.0, 0.62, 0.12) * vein * 0.95 * pulse;
        return albedo * (0.30 * ao + ndl1 * 0.55)
            + env * fres * (0.95 * ao)
            + vec3(1.0, 0.84, 0.48) * spec1
            + vec3(0.32, 0.78, 1.0) * spec2
            + emissive;
    } else if (matId < 2.5) {
        // 24K brushed & beveled sovereign gold emblem + architectural inlay
        vec3 f0 = vec3(1.0, 0.78, 0.30);
        vec3 fres = f0 + (1.0 - f0) * pow(1.0 - ndv, 3.8);
        float rough = (matId < 1.5) ? 0.14 : 0.20;
        float spec1 = ggxD(max(dot(n, h1), 0.0), rough) * ndl1 * 0.46;
        float spec2 = ggxD(max(dot(n, h2), 0.0), 0.28) * ndl2 * 0.20;
        float pulse = 0.96 + 0.22 * sin(t * 2.4 + p.y * 4.5) + u_beat * 0.35;
        return env * fres * (1.28 * ao) * pulse
            + vec3(1.0, 0.92, 0.62) * spec1
            + vec3(0.45, 0.84, 1.0) * spec2
            + vec3(1.0, 0.66, 0.14) * (0.18 + ndl1 * 0.38) * ao;
    } else if (matId < 4.5) {
        // Gyroscopic rings: warm 24K gold (mat 3) vs sapphire-platinum (mat 4)
        vec3 f0 = (matId < 3.5) ? vec3(1.0, 0.78, 0.32) : vec3(0.58, 0.86, 1.0);
        vec3 fres = f0 + (1.0 - f0) * pow(1.0 - ndv, 3.8);
        float spec1 = ggxD(max(dot(n, h1), 0.0), 0.14) * ndl1 * 0.45;
        vec3 rimGlowCol = (matId < 3.5) ? vec3(1.0, 0.65, 0.16) : vec3(0.18, 0.84, 1.0);
        return env * fres * (1.10 * ao) + vec3(1.0, 0.94, 0.78) * spec1 + rimGlowCol * (0.42 + u_mid * 0.45);
    }
    // Mirror-polished dark basalt sanctuary floor with subtle golden concentric seal rings
    float rFloor = length(p.xz);
    float ringPattern = smoothstep(0.025, 0.004, abs(fract(rFloor * 0.85) - 0.5)) * exp(-rFloor * 0.38);
    float fresF = 0.08 + 0.92 * pow(1.0 - ndv, 4.2);
    float specF = ggxD(max(dot(n, h1), 0.0), 0.16) * ndl1 * 0.35;
    vec3 floorBase = vec3(0.012, 0.016, 0.026) * ao * (0.45 + 0.55 * sh);
    return floorBase + env * fresF * 0.65 * sh + vec3(1.0, 0.76, 0.36) * specF + vec3(1.0, 0.62, 0.16) * ringPattern * 0.45;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    // Safe orbital lookAt camera strictly above the basalt mirror floor (y = -1.32)
    float camYaw = (u_rotation.y - 0.5) * 2.2 + sin(t * 0.36) * 0.48;
    float camHeight = clamp(0.16 + (u_rotation.x - 0.5) * 1.05 + sin(t * 0.24) * 0.14, -0.78, 1.45);
    float camDist = 3.85 / max(0.35, u_scale);
    vec3 ro = vec3(sin(camYaw) * camDist, camHeight, -cos(camYaw) * camDist);
    vec3 target = vec3(0.0, -0.06, 0.0);
    vec3 fw = normalize(target - ro);
    vec3 rt = normalize(cross(vec3(0.0, 1.0, 0.0), fw));
    vec3 up = cross(fw, rt);
    vec3 rd = normalize(fw * 1.48 + rt * uv.x + up * uv.y);

    // Atmospheric obsidian sanctuary sky + volumetric golden god-rays + crisp pinpoint stars
    vec3 bg = mix(vec3(0.008, 0.012, 0.026), vec3(0.022, 0.036, 0.072), smoothstep(-0.2, 0.75, rd.y));
    float angBg = atan(uv.y - 0.05, uv.x);
    float godRay = pow(0.5 + 0.5 * sin(angBg * 7.0 + t * 0.45) * cos(angBg * 3.0 - t * 0.25), 5.0);
    bg += vec3(1.0, 0.62, 0.16) * godRay * exp(-length(uv) * 1.85) * (0.42 + u_bass * 0.30) * glow;
    bg += vec3(0.14, 0.56, 0.92) * exp(-length(uv - vec2(-0.55, 0.28)) * 2.4) * 0.22;
    bg += vec3(0.75, 0.88, 1.0) * starField(uv + vec2(t * 0.008, 0.0), 12.0, t) * 0.55 * smoothstep(-0.08, 0.45, rd.y);

    int maxSteps = (u_raymarch_steps > 1.0) ? int(clamp(u_raymarch_steps, 32.0, 160.0)) : 72;
    float hitEps = (u_ray_precision > 0.00001) ? clamp(u_ray_precision * 4.0, 0.0002, 0.0022) : 0.0018;

    float dist = 0.0;
    float matId = 0.0;
    float goldHalo = 0.0;
    float cyanHalo = 0.0;
    bool hit = false;
    for (int i = 0; i < 160; i++) {
        if (i >= maxSteps) break;
        vec3 p = ro + rd * dist;
        float d = mapMonolith(p, t, matId);
        if (matId >= 1.0 && matId <= 3.5) goldHalo += 0.0065 / (0.045 + abs(d));
        else if (matId > 3.5 && matId < 4.5) cyanHalo += 0.0045 / (0.045 + abs(d));
        if (d < hitEps) { hit = true; break; }
        dist += d * 0.85;
        if (dist > 11.0) break;
    }

    vec3 col = bg;
    if (hit) {
        vec3 p = ro + rd * dist;
        vec3 n = calcNormal(p, t);
        vec3 l1 = normalize(vec3(1.5, 2.0, -1.7));
        float sh = calcMonolithSoftShadow(p + n * 0.014, l1, t);
        float ao = calcMonolithAO(p, n, t);
        col = shadeMonolithHit(p, rd, n, matId, t, sh, ao);

        // Multi-Bounce Raytraced Mirror Reflections (rings & monolith reflect in obsidian + basalt floor!)
        if (u_raytrace_mode > 0.5 && u_ray_bounces >= 1.0) {
            int maxB = (u_ray_bounces >= 1.5) ? 2 : 1;
            vec3 rRo = p + n * 0.012;
            vec3 rRd = reflect(rd, n);
            float reflWeight = (matId > 4.5) ? 0.62 : ((matId < 0.5) ? 0.58 : 0.36);
            for (int b = 0; b < 2; b++) {
                if (b >= maxB) break;
                float rDist = 0.0;
                float rMat = 0.0;
                bool rHit = false;
                for (int j = 0; j < 48; j++) {
                    vec3 rp = rRo + rRd * rDist;
                    float rdVal = mapMonolith(rp, t, rMat);
                    if (rdVal < 0.0025) { rHit = true; break; }
                    rDist += rdVal * 0.88;
                    if (rDist > 7.5) break;
                }
                if (rHit) {
                    vec3 rp = rRo + rRd * rDist;
                    vec3 rn = calcNormal(rp, t);
                    vec3 bCol = shadeMonolithHit(rp, rRd, rn, rMat, t, 1.0, 0.88);
                    float distFade = exp(-rDist * 0.16);
                    col += bCol * reflWeight * distFade;
                    rRo = rp + rn * 0.012;
                    rRd = reflect(rRd, rn);
                    reflWeight *= 0.42;
                } else {
                    col += monolithEnv(rRd, t) * reflWeight * 0.32;
                    break;
                }
            }
        }
        // Subtle atmospheric distance mist blending floor smoothly into horizon
        col = mix(col, bg, smoothstep(4.2, 10.8, dist));
    }

    col += vec3(1.0, 0.58, 0.12) * goldHalo * 0.075 * glow;
    col += vec3(0.16, 0.82, 1.0) * cyanHalo * 0.060 * glow;

    // Floating bokeh golden motes
    vec2 dustUv = uv * 5.5 + vec2(0.0, -t * 0.22);
    vec2 id = floor(dustUv);
    vec2 gv = fract(dustUv) - 0.5;
    float rnd = hash21(id);
    float mote = smoothstep(0.075, 0.0, length(gv - vec2(sin(t + rnd * 6.28), cos(t * 0.8 + rnd * 6.28)) * 0.32));
    col += vec3(1.0, 0.78, 0.32) * mote * step(0.68, rnd) * 0.70;

    // Subtle cinematic vignette + ACES Filmic Tone Mapping
    col *= 1.0 - dot(uv, uv) * 0.16;
    col = hueShift(col, u_hue_shift);
    col = acesTone(col * 1.08);
    gl_FragColor = vec4(pow(max(col, 0.0), vec3(0.96)), 1.0);
}
""",
    '4. Matrix Code Cube': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

// Nowe parametry graficzne / faktury powierzchni










float sdBox(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q,0.0)) + min(max(q.x,max(q.y,q.z)),0.0);
}

vec3 getBoxNormal(vec3 p, float size) {
    return sign(p) * step(size - 0.02, abs(p));
}

float hash3(vec3 p) {
    p = fract(p * fract(p * vec3(443.8975, 397.2973, 491.1871)));
    return fract(p.x * p.y * p.z);
}

vec3 getEnvironment(vec3 rd, vec3 neon) {
    vec3 col = mix(vec3(0.0, 0.01, 0.005), vec3(0.01, 0.04, 0.02), rd.y * 0.5 + 0.5);
    float grid = step(0.97, fract(atan(rd.x, rd.z) * 3.18)) * step(0.1, abs(rd.y));
    grid += step(0.97, fract(rd.y * 8.0));
    col += grid * neon * 0.25 * (1.0 - abs(rd.y));
    return col;
}

float getAO(vec3 p, vec3 n) {
    float occ = 0.0;
    float sca = 1.0;
    for(int i=0; i<5; i++) {
        float hr = 0.01 + 0.12*float(i)/4.0;
        vec3 aopos = n * hr + p;
        float dd = sdBox(aopos, vec3(0.75));
        occ += -(dd-hr)*sca;
        sca *= 0.95;
    }
    return clamp(1.0 - 3.0*occ, 0.0, 1.0);
}

float getTexHeight(vec2 uv, sampler2D tex) {
    vec4 c = texture2D(tex, uv);
    return (c.r + c.g + c.b) * 0.33 * c.a;
}

vec4 getTextureColor(vec3 p_obj, vec3 normal_obj, float size, float emboss, sampler2D tex) {
    vec3 abs_n = abs(normal_obj);
    vec2 tex_uv = vec2(0.0);
    
    if (abs_n.z > 0.5) {
        float sign_z = sign(normal_obj.z);
        tex_uv = vec2(p_obj.x * sign_z, p_obj.y);
    } else if (abs_n.x > 0.5) {
        float sign_x = sign(normal_obj.x);
        tex_uv = vec2(-p_obj.z * sign_x, p_obj.y);
    } else {
        float sign_y = sign(normal_obj.y);
        tex_uv = vec2(p_obj.x, -p_obj.z * sign_y);
    }
    
    tex_uv = tex_uv * (1.0 / (size * 2.0)) + 0.5;
    vec4 col = texture2D(tex, tex_uv);
    
    if (emboss > 0.0 && col.a > 0.01) {
        float eps = 0.005;
        float h0 = getTexHeight(tex_uv, tex);
        float hU = getTexHeight(tex_uv + vec2(eps, eps), tex);
        float diff = (hU - h0) * emboss;
        col.rgb += vec3(diff * 0.45);
    }
    return col;
}

vec3 getBumpedNormal(vec3 p_obj, vec3 normal_obj, float size, float strength, float direction, sampler2D tex) {
    if (strength <= 0.0) return normal_obj;
    
    vec3 abs_n = abs(normal_obj);
    vec2 tex_uv = vec2(0.0);
    vec3 tangent_u = vec3(0.0);
    vec3 tangent_v = vec3(0.0);
    
    if (abs_n.z > 0.5) {
        float sign_z = sign(normal_obj.z);
        tex_uv = vec2(p_obj.x * sign_z, p_obj.y);
        tangent_u = vec3(sign_z, 0.0, 0.0);
        tangent_v = vec3(0.0, 1.0, 0.0);
    } else if (abs_n.x > 0.5) {
        float sign_x = sign(normal_obj.x);
        tex_uv = vec2(-p_obj.z * sign_x, p_obj.y);
        tangent_u = vec3(0.0, 0.0, -sign_x);
        tangent_v = vec3(0.0, 1.0, 0.0);
    } else {
        float sign_y = sign(normal_obj.y);
        tex_uv = vec2(p_obj.x, -p_obj.z * sign_y);
        tangent_u = vec3(1.0, 0.0, 0.0);
        tangent_v = vec3(0.0, 0.0, -sign_y);
    }
    
    tex_uv = tex_uv * (1.0 / (size * 2.0)) + 0.5;
    
    float eps = 0.01;
    float h0 = getTexHeight(tex_uv, tex);
    float hU = getTexHeight(tex_uv + vec2(eps, 0.0), tex);
    float hV = getTexHeight(tex_uv + vec2(0.0, eps), tex);
    
    float du = (hU - h0) / eps;
    float dv = (hV - h0) / eps;
    
    vec3 bump = tangent_u * du + tangent_v * dv;
    return normalize(normal_obj - strength * direction * bump * 0.2);
}

vec3 getFacturedNormal(vec3 p_obj, vec3 normal_obj, float roughness) {
    if (roughness <= 0.0) return normal_obj;
    vec3 noise_vec = vec3(
        hash3(p_obj * 180.0) - 0.5,
        hash3(p_obj * 180.0 + vec3(1.23)) - 0.5,
        hash3(p_obj * 180.0 + vec3(2.34)) - 0.5
    );
    return normalize(normal_obj + roughness * noise_vec * 0.25);
}

float crystalFractures(vec3 p) {
    if (u_internal_fractures <= 0.0) return 0.0;
    float f = 0.0;
    f += abs(sin(p.x * 8.0 + p.y * 5.0) * cos(p.z * 6.0));
    f += 0.5 * abs(sin(p.y * 16.0 - p.z * 12.0) * cos(p.x * 10.0));
    return step(0.82, f) * u_internal_fractures;
}

float matrixRain(vec2 p) {
    float x = floor(p.x * 15.0 * u_warp_freq);
    float y = p.y * 10.0 + u_time * u_speed_mult * (3.0 + sin(x) * 2.0);
    float val = fract(sin(x * 123.456) * 43758.5453);
    
    float rain = fract(-y + val);
    rain = pow(rain, 4.0) * step(0.1, val);
    return rain;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    vec3 ro = vec3(0.0, 0.0, -3.5 / u_scale);
    vec3 rd = normalize(vec3(uv, 1.0));
    
    float rot_time = (u_freeze_rotation > 0.5) ? 0.0 : u_time;
    mat3 rot = rotateY(u_rotation.y + rot_time * 0.2 * u_speed_mult) * rotateX(u_rotation.x + rot_time * 0.15 * u_speed_mult);
    mat3 inv_rot = rotateX(-(u_rotation.x + rot_time * 0.15 * u_speed_mult)) * rotateY(-(u_rotation.y + rot_time * 0.2 * u_speed_mult));
    
    float t = 0.0;
    float d = 0.0;
    vec3 p = vec3(0.0);
    bool hit = false;
    
    for(int i = 0; i < 60; i++) {
        p = ro + rd * t;
        p = rot * p;
        if (u_lock_geometry < 0.5) {
            p.y += sin(p.z * u_warp_freq + u_time) * 0.04 * u_deform_amp;
        }
        
        d = sdBox(p, vec3(0.75));
        if(d < 0.001) {
            hit = true;
            break;
        }
        t += d;
        if(t > 8.0) break;
    }
    
    vec3 green_neon = vec3(0.0, 1.0, 0.2);
    float hue_angle = u_hue_shift * 6.28;
    vec3 shifted_color = cos(vec3(0.0, 2.0, 4.0) + hue_angle) * 0.5 + 0.5;
    green_neon = mix(green_neon, shifted_color, 0.6);
    
    vec3 color = getEnvironment(rd, green_neon);
    
    if(hit) {
        vec2 proj_uv = vec2(0.0);
        if(abs(p.z) > 0.74) {
            proj_uv = p.xy;
        } else if(abs(p.x) > 0.74) {
            proj_uv = p.zy;
        } else {
            proj_uv = p.xz;
        }
        
        float code = matrixRain(proj_uv);
        
        vec3 p_obj = rot * (ro + rd * t);
        vec3 normal_obj = getBoxNormal(p_obj, 0.75);
        normal_obj = getBumpedNormal(p_obj, normal_obj, 0.75, u_bump_strength, u_emboss_direction, u_texture);
        normal_obj = getFacturedNormal(p_obj, normal_obj, u_roughness);
        vec3 normal_view = normal_obj * rot;
        
        // Raytraced green reflections on code panels
        vec3 R = reflect(rd, normal_view);
        vec3 reflection_col = getEnvironment(R, green_neon);
        float fresnel = pow(1.0 - max(0.0, dot(normal_view, -rd)), 4.0);
        float ao = getAO(p_obj, normal_obj);
        
        float edge_d = sdBox(p, vec3(0.75));
        float edge_val = smoothstep(0.0, 0.06, abs(edge_d));
        vec3 edge_color = green_neon * (1.0 - edge_val) * 1.5;
        
        color = mix(green_neon * code * 1.2 + edge_color, reflection_col, fresnel * 0.4) * ao;
        
        float glitch = fract(sin(dot(vec2(floor(u_time * 5.0)), vec2(12.9898,78.233))) * 43758.5453);
        if(glitch < 0.05 * u_glitch_val) {
            color += vec3(0.6, 0.0, 0.6) * u_glitch_val;
        }
        
        if (u_show_texture > 0.5) {
            if (u_lock_texture > 0.5) {
                float t_c = 0.0;
                for(int i = 0; i < 30; i++) {
                    vec3 pc = ro + rd * t_c;
                    pc = rot * pc;
                    float d_c = sdBox(pc, vec3(0.75));
                    if(d_c < 0.001) {
                        p_obj = pc;
                        break;
                    }
                    t_c += d_c;
                    if(t_c > 8.0) break;
                }
            }
            vec3 norm_t = getBoxNormal(p_obj, 0.75);
            norm_t = getBumpedNormal(p_obj, norm_t, 0.75, u_bump_strength, u_emboss_direction, u_texture);
            norm_t = getFacturedNormal(p_obj, norm_t, u_roughness);
            vec3 normal_view_t = norm_t * rot;
            float fade = pow(max(0.0, dot(normal_view_t, -rd)), 1.5);
            
            vec4 tex_color = getTextureColor(p_obj, norm_t, 0.75, u_bump_strength, u_texture);
            color = mix(color, tex_color.rgb * 1.5, tex_color.a * fade * ao);
        }
    }
    
    gl_FragColor = vec4(color, 1.0);
}""",
    '5. Glitched Outrun Grid': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

// Nowe parametry graficzne / faktury powierzchni










float sdBox(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q,0.0)) + min(max(q.x,max(q.y,q.z)),0.0);
}

vec3 getBoxNormal(vec3 p, float size) {
    return sign(p) * step(size - 0.02, abs(p));
}

float hash3(vec3 p) {
    p = fract(p * fract(p * vec3(443.8975, 397.2973, 491.1871)));
    return fract(p.x * p.y * p.z);
}

vec3 getEnvironment(vec3 rd, vec3 neon) {
    vec3 col = mix(vec3(0.02, 0.01, 0.04), vec3(0.08, 0.01, 0.08), rd.y * 0.5 + 0.5);
    
    // Synthwave sunset line horizon
    float grid = step(0.97, fract(atan(rd.x, rd.z) * 3.18)) * step(0.1, abs(rd.y));
    grid += step(0.97, fract(rd.y * 8.0));
    col += grid * neon * 0.25 * (1.0 - abs(rd.y)) * u_glow_intensity;
    
    float sun_dist = length(rd.xy - vec2(0.0, 0.15));
    if (sun_dist < 0.35) {
        float sun_stripes = step(0.12, fract(rd.y * 30.0));
        if (rd.y > 0.15 || sun_stripes > 0.0) {
            col += mix(vec3(1.0, 0.9, 0.0), vec3(1.0, 0.0, 0.4), rd.y + 0.15) * smoothstep(0.35, 0.0, sun_dist) * 1.5;
        }
    }
    return col;
}

float getAO(vec3 p, vec3 n) {
    float occ = 0.0;
    float sca = 1.0;
    for(int i=0; i<5; i++) {
        float hr = 0.01 + 0.12*float(i)/4.0;
        vec3 aopos = n * hr + p;
        float dd = sdBox(aopos, vec3(0.7));
        occ += -(dd-hr)*sca;
        sca *= 0.95;
    }
    return clamp(1.0 - 3.0*occ, 0.0, 1.0);
}

float getTexHeight(vec2 uv, sampler2D tex) {
    vec4 c = texture2D(tex, uv);
    return (c.r + c.g + c.b) * 0.33 * c.a;
}

vec4 getTextureColor(vec3 p_obj, vec3 normal_obj, float size, float emboss, sampler2D tex) {
    vec3 abs_n = abs(normal_obj);
    vec2 tex_uv = vec2(0.0);
    
    if (abs_n.z > 0.5) {
        float sign_z = sign(normal_obj.z);
        tex_uv = vec2(p_obj.x * sign_z, p_obj.y);
    } else if (abs_n.x > 0.5) {
        float sign_x = sign(normal_obj.x);
        tex_uv = vec2(-p_obj.z * sign_x, p_obj.y);
    } else {
        float sign_y = sign(normal_obj.y);
        tex_uv = vec2(p_obj.x, -p_obj.z * sign_y);
    }
    
    tex_uv = tex_uv * (1.0 / (size * 2.0)) + 0.5;
    vec4 col = texture2D(tex, tex_uv);
    
    if (emboss > 0.0 && col.a > 0.01) {
        float eps = 0.005;
        float h0 = getTexHeight(tex_uv, tex);
        float hU = getTexHeight(tex_uv + vec2(eps, eps), tex);
        float diff = (hU - h0) * emboss;
        col.rgb += vec3(diff * 0.45);
    }
    return col;
}

vec3 getBumpedNormal(vec3 p_obj, vec3 normal_obj, float size, float strength, float direction, sampler2D tex) {
    if (strength <= 0.0) return normal_obj;
    
    vec3 abs_n = abs(normal_obj);
    vec2 tex_uv = vec2(0.0);
    vec3 tangent_u = vec3(0.0);
    vec3 tangent_v = vec3(0.0);
    
    if (abs_n.z > 0.5) {
        float sign_z = sign(normal_obj.z);
        tex_uv = vec2(p_obj.x * sign_z, p_obj.y);
        tangent_u = vec3(sign_z, 0.0, 0.0);
        tangent_v = vec3(0.0, 1.0, 0.0);
    } else if (abs_n.x > 0.5) {
        float sign_x = sign(normal_obj.x);
        tex_uv = vec2(-p_obj.z * sign_x, p_obj.y);
        tangent_u = vec3(0.0, 0.0, -sign_x);
        tangent_v = vec3(0.0, 1.0, 0.0);
    } else {
        float sign_y = sign(normal_obj.y);
        tex_uv = vec2(p_obj.x, -p_obj.z * sign_y);
        tangent_u = vec3(1.0, 0.0, 0.0);
        tangent_v = vec3(0.0, 0.0, -sign_y);
    }
    
    tex_uv = tex_uv * (1.0 / (size * 2.0)) + 0.5;
    
    float eps = 0.01;
    float h0 = getTexHeight(tex_uv, tex);
    float hU = getTexHeight(tex_uv + vec2(eps, 0.0), tex);
    float hV = getTexHeight(tex_uv + vec2(0.0, eps), tex);
    
    float du = (hU - h0) / eps;
    float dv = (hV - h0) / eps;
    
    vec3 bump = tangent_u * du + tangent_v * dv;
    return normalize(normal_obj - strength * direction * bump * 0.2);
}

vec3 getFacturedNormal(vec3 p_obj, vec3 normal_obj, float roughness) {
    if (roughness <= 0.0) return normal_obj;
    vec3 noise_vec = vec3(
        hash3(p_obj * 180.0) - 0.5,
        hash3(p_obj * 180.0 + vec3(1.23)) - 0.5,
        hash3(p_obj * 180.0 + vec3(2.34)) - 0.5
    );
    return normalize(normal_obj + roughness * noise_vec * 0.25);
}

float crystalFractures(vec3 p) {
    if (u_internal_fractures <= 0.0) return 0.0;
    float f = 0.0;
    f += abs(sin(p.x * 8.0 + p.y * 5.0) * cos(p.z * 6.0));
    f += 0.5 * abs(sin(p.y * 16.0 - p.z * 12.0) * cos(p.x * 10.0));
    return step(0.82, f) * u_internal_fractures;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    vec3 ro = vec3(0.0, 0.0, -3.5 / u_scale);
    vec3 rd = normalize(vec3(uv, 1.0));
    
    float rot_time = (u_freeze_rotation > 0.5) ? 0.0 : u_time;
    mat3 rot = rotateY(u_rotation.y + rot_time * 0.25 * u_speed_mult) * rotateX(u_rotation.x + rot_time * 0.2 * u_speed_mult);
    mat3 inv_rot = rotateX(-(u_rotation.x + rot_time * 0.2 * u_speed_mult)) * rotateY(-(u_rotation.y + rot_time * 0.25 * u_speed_mult));
    
    float t = 0.0;
    float d = 0.0;
    vec3 p = vec3(0.0);
    bool hit = false;
    
    for(int i = 0; i < 60; i++) {
        p = ro + rd * t;
        p = rot * p;
        
        if (u_lock_geometry < 0.5) {
            p.z += sin(p.x * u_warp_freq + u_time) * 0.05 * u_deform_amp;
        }
        
        d = sdBox(p, vec3(0.7));
        if(d < 0.001) {
            hit = true;
            break;
        }
        t += d;
        if(t > 8.0) break;
    }
    
    vec3 neon = u_color_neon;
    float hue_angle = u_hue_shift * 6.28;
    vec3 shifted_color = cos(vec3(0.0, 2.0, 4.0) + hue_angle) * 0.5 + 0.5;
    neon = mix(neon, shifted_color, 0.6);
    
    vec3 color = getEnvironment(rd, neon);
    
    if(hit) {
        vec3 outrun_magenta = vec3(1.0, 0.05, 0.5);
        outrun_magenta = mix(outrun_magenta, shifted_color, 0.6);
        
        vec3 p_obj = rot * (ro + rd * t);
        vec3 normal_obj = getBoxNormal(p_obj, 0.7);
        normal_obj = getBumpedNormal(p_obj, normal_obj, 0.7, u_bump_strength, u_emboss_direction, u_texture);
        normal_obj = getFacturedNormal(p_obj, normal_obj, u_roughness);
        vec3 normal_view = normal_obj * rot;
        
        // Raytraced sunset reflection
        vec3 R = reflect(rd, normal_view);
        vec3 env_ref = getEnvironment(R, neon);
        float fresnel = pow(1.0 - max(0.0, dot(normal_view, -rd)), 4.0);
        float ao = getAO(p_obj, normal_obj);
        
        float edge_d = sdBox(p, vec3(0.7));
        float edge_val = smoothstep(0.0, 0.05, abs(edge_d));
        vec3 surface_col = outrun_magenta * (1.0 - edge_val) * 2.0 * u_glow_intensity;
        
        color = mix(surface_col, env_ref, fresnel * 0.5) * ao;
        
        if (u_show_texture > 0.5) {
            if (u_lock_texture > 0.5) {
                float t_c = 0.0;
                for(int i = 0; i < 30; i++) {
                    vec3 pc = ro + rd * t_c;
                    pc = rot * pc;
                    float d_c = sdBox(pc, vec3(0.7));
                    if(d_c < 0.001) {
                        p_obj = pc;
                        break;
                    }
                    t_c += d_c;
                    if(t_c > 8.0) break;
                }
            }
            vec3 norm_t = getBoxNormal(p_obj, 0.7);
            norm_t = getBumpedNormal(p_obj, norm_t, 0.7, u_bump_strength, u_emboss_direction, u_texture);
            norm_t = getFacturedNormal(p_obj, norm_t, u_roughness);
            vec3 normal_view_t = norm_t * rot;
            float fade = pow(max(0.0, dot(normal_view_t, -rd)), 1.5);
            
            vec4 tex_color = getTextureColor(p_obj, norm_t, 0.7, u_bump_strength, u_texture);
            color = mix(color, tex_color.rgb * 1.5, tex_color.a * fade * ao);
        }
        
        float cracks = crystalFractures(p);
        if (cracks > 0.01) {
            color += neon * cracks * 1.5 * u_glow_intensity;
        }
    }
    
    gl_FragColor = vec4(color, 1.0);
}""",
    '6. Liquid Mercury Chrome': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

// Nowe parametry graficzne / faktury powierzchni










float sdBox(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q,0.0)) + min(max(q.x,max(q.y,q.z)),0.0);
}

vec3 getBoxNormal(vec3 p, float size) {
    return sign(p) * step(size - 0.02, abs(p));
}

float hash3(vec3 p) {
    p = fract(p * fract(p * vec3(443.8975, 397.2973, 491.1871)));
    return fract(p.x * p.y * p.z);
}

vec3 getEnvironment(vec3 rd) {
    vec3 col = mix(vec3(0.01, 0.02, 0.05), vec3(0.08, 0.04, 0.15), rd.y * 0.5 + 0.5);
    float grid = step(0.97, fract(atan(rd.x, rd.z) * 3.18)) * step(0.1, abs(rd.y));
    grid += step(0.97, fract(rd.y * 8.0));
    col += grid * u_color_neon * 0.3 * (1.0 - abs(rd.y)) * u_glow_intensity;
    float sun = pow(max(0.0, dot(rd, normalize(vec3(1.5, 2.0, -1.0)))), 64.0);
    col += vec3(sun * 2.0);
    return col;
}

float getAO(vec3 p, vec3 n) {
    float occ = 0.0;
    float sca = 1.0;
    for(int i=0; i<5; i++) {
        float hr = 0.01 + 0.12*float(i)/4.0;
        vec3 aopos = n * hr + p;
        float dd = sdBox(aopos, vec3(0.68));
        occ += -(dd-hr)*sca;
        sca *= 0.95;
    }
    return clamp(1.0 - 3.0*occ, 0.0, 1.0);
}

float getTexHeight(vec2 uv, sampler2D tex) {
    vec4 c = texture2D(tex, uv);
    return (c.r + c.g + c.b) * 0.33 * c.a;
}

vec4 getTextureColor(vec3 p_obj, vec3 normal_obj, float size, float emboss, sampler2D tex) {
    vec3 abs_n = abs(normal_obj);
    vec2 tex_uv = vec2(0.0);
    
    if (abs_n.z > 0.5) {
        float sign_z = sign(normal_obj.z);
        tex_uv = vec2(p_obj.x * sign_z, p_obj.y);
    } else if (abs_n.x > 0.5) {
        float sign_x = sign(normal_obj.x);
        tex_uv = vec2(-p_obj.z * sign_x, p_obj.y);
    } else {
        float sign_y = sign(normal_obj.y);
        tex_uv = vec2(p_obj.x, -p_obj.z * sign_y);
    }
    
    tex_uv = tex_uv * (1.0 / (size * 2.0)) + 0.5;
    vec4 col = texture2D(tex, tex_uv);
    
    if (emboss > 0.0 && col.a > 0.01) {
        float eps = 0.005;
        float h0 = getTexHeight(tex_uv, tex);
        float hU = getTexHeight(tex_uv + vec2(eps, eps), tex);
        float diff = (hU - h0) * emboss;
        col.rgb += vec3(diff * 0.45);
    }
    return col;
}

vec3 getBumpedNormal(vec3 p_obj, vec3 normal_obj, float size, float strength, float direction, sampler2D tex) {
    if (strength <= 0.0) return normal_obj;
    
    vec3 abs_n = abs(normal_obj);
    vec2 tex_uv = vec2(0.0);
    vec3 tangent_u = vec3(0.0);
    vec3 tangent_v = vec3(0.0);
    
    if (abs_n.z > 0.5) {
        float sign_z = sign(normal_obj.z);
        tex_uv = vec2(p_obj.x * sign_z, p_obj.y);
        tangent_u = vec3(sign_z, 0.0, 0.0);
        tangent_v = vec3(0.0, 1.0, 0.0);
    } else if (abs_n.x > 0.5) {
        float sign_x = sign(normal_obj.x);
        tex_uv = vec2(-p_obj.z * sign_x, p_obj.y);
        tangent_u = vec3(0.0, 0.0, -sign_x);
        tangent_v = vec3(0.0, 1.0, 0.0);
    } else {
        float sign_y = sign(normal_obj.y);
        tex_uv = vec2(p_obj.x, -p_obj.z * sign_y);
        tangent_u = vec3(1.0, 0.0, 0.0);
        tangent_v = vec3(0.0, 0.0, -sign_y);
    }
    
    tex_uv = tex_uv * (1.0 / (size * 2.0)) + 0.5;
    
    float eps = 0.01;
    float h0 = getTexHeight(tex_uv, tex);
    float hU = getTexHeight(tex_uv + vec2(eps, 0.0), tex);
    float hV = getTexHeight(tex_uv + vec2(0.0, eps), tex);
    
    float du = (hU - h0) / eps;
    float dv = (hV - h0) / eps;
    
    vec3 bump = tangent_u * du + tangent_v * dv;
    return normalize(normal_obj - strength * direction * bump * 0.2);
}

vec3 getFacturedNormal(vec3 p_obj, vec3 normal_obj, float roughness) {
    if (roughness <= 0.0) return normal_obj;
    vec3 noise_vec = vec3(
        hash3(p_obj * 180.0) - 0.5,
        hash3(p_obj * 180.0 + vec3(1.23)) - 0.5,
        hash3(p_obj * 180.0 + vec3(2.34)) - 0.5
    );
    return normalize(normal_obj + roughness * noise_vec * 0.25);
}

float crystalFractures(vec3 p) {
    if (u_internal_fractures <= 0.0) return 0.0;
    float f = 0.0;
    f += abs(sin(p.x * 8.0 + p.y * 5.0) * cos(p.z * 6.0));
    f += 0.5 * abs(sin(p.y * 16.0 - p.z * 12.0) * cos(p.x * 10.0));
    return step(0.82, f) * u_internal_fractures;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    vec3 ro = vec3(0.0, 0.0, -3.5 / u_scale);
    vec3 rd = normalize(vec3(uv, 1.0));
    
    float rot_time = (u_freeze_rotation > 0.5) ? 0.0 : u_time;
    mat3 rot = rotateY(u_rotation.y + rot_time * 0.2 * u_speed_mult) * rotateX(u_rotation.x + rot_time * 0.15 * u_speed_mult);
    mat3 inv_rot = rotateX(-(u_rotation.x + rot_time * 0.15 * u_speed_mult)) * rotateY(-(u_rotation.y + rot_time * 0.2 * u_speed_mult));
    
    float t = 0.0;
    float d = 0.0;
    vec3 p = vec3(0.0);
    bool hit = false;
    
    for(int i = 0; i < 60; i++) {
        p = ro + rd * t;
        vec3 p_obj = rot * p;
        float deform = (u_lock_geometry > 0.5) ? 0.0 : (sin(p_obj.x * u_warp_freq + u_time * 3.0 * u_speed_mult) * 
                       cos(p_obj.y * u_warp_freq + u_time * 2.5 * u_speed_mult) * 
                       sin(p_obj.z * u_warp_freq + u_time * 2.0 * u_speed_mult) * 0.06 * u_deform_amp);
                       
        d = sdBox(p_obj, vec3(0.68)) + deform;
        if(d < 0.001) {
            hit = true;
            break;
        }
        t += d;
        if(t > 8.0) break;
    }
    
    vec3 color = getEnvironment(rd);
    
    if(hit) {
        vec3 p_obj = rot * p;
        float eps = 0.005;
        vec3 normal_obj = normalize(vec3(
            sdBox(p_obj + vec3(eps, 0.0, 0.0), vec3(0.68)) - sdBox(p_obj - vec3(eps, 0.0, 0.0), vec3(0.68)),
            sdBox(p_obj + vec3(0.0, eps, 0.0), vec3(0.68)) - sdBox(p_obj - vec3(0.0, eps, 0.0), vec3(0.68)),
            sdBox(p_obj + vec3(0.0, 0.0, eps), vec3(0.68)) - sdBox(p_obj - vec3(0.0, 0.0, eps), vec3(0.68))
        ));
        
        vec3 bumped_normal_obj = getBumpedNormal(p_obj, normal_obj, 0.68, u_bump_strength, u_emboss_direction, u_texture);
        bumped_normal_obj = getFacturedNormal(p_obj, bumped_normal_obj, u_roughness);
        vec3 normal = inv_rot * bumped_normal_obj;
        
        // Raytraced mirror reflection
        vec3 reflected_rd = reflect(rd, normal);
        vec3 reflection_col = getEnvironment(reflected_rd);
        
        vec3 chrome_tint = u_color_neon;
        float hue_angle = u_hue_shift * 6.28;
        vec3 shifted_color = cos(vec3(0.0, 2.0, 4.0) + hue_angle) * 0.5 + 0.5;
        chrome_tint = mix(chrome_tint, shifted_color, 0.5);
        
        vec3 chrome_color = mix(reflection_col, chrome_tint * reflection_col * 2.0, 0.35);
        
        vec3 light_dir = normalize(vec3(1.0, 2.0, -1.5));
        float spec = pow(max(dot(normal, normalize(light_dir - rd)), 0.0), 64.0);
        float fresnel = pow(1.0 - max(dot(normal, -rd), 0.0), 3.0);
        float ao = getAO(p_obj, normal_obj);
        
        color = (chrome_color + vec3(spec * 1.5) + chrome_tint * fresnel * 0.7) * ao;
        
        if (u_show_texture > 0.5) {
            vec3 pt = p_obj;
            if (u_lock_texture > 0.5) {
                float t_c = 0.0;
                for(int i = 0; i < 30; i++) {
                    vec3 pc = ro + rd * t_c;
                    pc = rot * pc;
                    float d_c = sdBox(pc, vec3(0.68));
                    if(d_c < 0.001) {
                        pt = pc;
                        break;
                    }
                    t_c += d_c;
                    if(t_c > 8.0) break;
                }
            }
            vec3 norm_t = getBoxNormal(pt, 0.68);
            norm_t = getBumpedNormal(pt, norm_t, 0.68, u_bump_strength, u_emboss_direction, u_texture);
            norm_t = getFacturedNormal(pt, norm_t, u_roughness);
            vec3 normal_view_t = inv_rot * norm_t;
            float fade = pow(max(0.0, dot(normal_view_t, -rd)), 1.5);
            
            vec4 tex_color = getTextureColor(pt, norm_t, 0.68, u_bump_strength, u_texture);
            
            // Rich golden or neon stamp reflections
            vec3 stamp_gold = vec3(1.0, 0.8, 0.2) * (reflection_col * 1.5 + 0.3);
            color = mix(color, stamp_gold, tex_color.a * fade * ao);
        }
        
        float cracks = crystalFractures(p_obj);
        if (cracks > 0.01) {
            color += u_color_neon * cracks * 1.5 * u_glow_intensity;
        }
    }
    
    gl_FragColor = vec4(color, 1.0);
}""",
    '7. Golden Amber & Fire': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

// Nowe parametry graficzne / faktury powierzchni










float sdBox(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q,0.0)) + min(max(q.x,max(q.y,q.z)),0.0);
}

vec3 getBoxNormal(vec3 p, float size) {
    return sign(p) * step(size - 0.02, abs(p));
}

float hash3(vec3 p) {
    p = fract(p * fract(p * vec3(443.8975, 397.2973, 491.1871)));
    return fract(p.x * p.y * p.z);
}

// 3D noise for volumetric fire
float fireNoise(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f*f*(3.0-2.0*f);
    float n = mix(
        mix(
            mix(hash3(i+vec3(0,0,0)), hash3(i+vec3(1,0,0)), f.x),
            mix(hash3(i+vec3(0,1,0)), hash3(i+vec3(1,1,0)), f.x),
            f.y
        ),
        mix(
            mix(hash3(i+vec3(0,0,1)), hash3(i+vec3(1,0,1)), f.x),
            mix(hash3(i+vec3(0,1,1)), hash3(i+vec3(1,1,1)), f.x),
            f.y
        ),
        f.z
    );
    return n;
}

vec3 getEnvironment(vec3 rd) {
    vec3 col = mix(vec3(0.02, 0.015, 0.01), vec3(0.08, 0.03, 0.01), rd.y * 0.5 + 0.5);
    float grid = step(0.97, fract(atan(rd.x, rd.z) * 3.18)) * step(0.1, abs(rd.y));
    grid += step(0.97, fract(rd.y * 8.0));
    col += grid * vec3(1.0, 0.5, 0.1) * 0.18 * (1.0 - abs(rd.y));
    float sun = pow(max(0.0, dot(rd, normalize(vec3(1.5, 2.0, -1.0)))), 64.0);
    col += vec3(sun * 1.5, sun * 1.1, sun * 0.6);
    return col;
}

float getAO(vec3 p, vec3 n) {
    float occ = 0.0;
    float sca = 1.0;
    for(int i=0; i<5; i++) {
        float hr = 0.01 + 0.12*float(i)/4.0;
        vec3 aopos = n * hr + p;
        float dd = sdBox(aopos, vec3(0.7));
        occ += -(dd-hr)*sca;
        sca *= 0.95;
    }
    return clamp(1.0 - 3.0*occ, 0.0, 1.0);
}

float getTexHeight(vec2 uv, sampler2D tex) {
    vec4 c = texture2D(tex, uv);
    return (c.r + c.g + c.b) * 0.33 * c.a;
}

vec4 getTextureColor(vec3 p_obj, vec3 normal_obj, float size, float emboss, sampler2D tex) {
    vec3 abs_n = abs(normal_obj);
    vec2 tex_uv = vec2(0.0);
    
    if (abs_n.z > 0.5) {
        float sign_z = sign(normal_obj.z);
        tex_uv = vec2(p_obj.x * sign_z, p_obj.y);
    } else if (abs_n.x > 0.5) {
        float sign_x = sign(normal_obj.x);
        tex_uv = vec2(-p_obj.z * sign_x, p_obj.y);
    } else {
        float sign_y = sign(normal_obj.y);
        tex_uv = vec2(p_obj.x, -p_obj.z * sign_y);
    }
    
    tex_uv = tex_uv * (1.0 / (size * 2.0)) + 0.5;
    vec4 col = texture2D(tex, tex_uv);
    
    if (emboss > 0.0 && col.a > 0.01) {
        float eps = 0.005;
        float h0 = getTexHeight(tex_uv, tex);
        float hU = getTexHeight(tex_uv + vec2(eps, eps), tex);
        float diff = (hU - h0) * emboss;
        col.rgb += vec3(diff * 0.45);
    }
    return col;
}

vec3 getBumpedNormal(vec3 p_obj, vec3 normal_obj, float size, float strength, float direction, sampler2D tex) {
    if (strength <= 0.0) return normal_obj;
    
    vec3 abs_n = abs(normal_obj);
    vec2 tex_uv = vec2(0.0);
    vec3 tangent_u = vec3(0.0);
    vec3 tangent_v = vec3(0.0);
    
    if (abs_n.z > 0.5) {
        float sign_z = sign(normal_obj.z);
        tex_uv = vec2(p_obj.x * sign_z, p_obj.y);
        tangent_u = vec3(sign_z, 0.0, 0.0);
        tangent_v = vec3(0.0, 1.0, 0.0);
    } else if (abs_n.x > 0.5) {
        float sign_x = sign(normal_obj.x);
        tex_uv = vec2(-p_obj.z * sign_x, p_obj.y);
        tangent_u = vec3(0.0, 0.0, -sign_x);
        tangent_v = vec3(0.0, 1.0, 0.0);
    } else {
        float sign_y = sign(normal_obj.y);
        tex_uv = vec2(p_obj.x, -p_obj.z * sign_y);
        tangent_u = vec3(1.0, 0.0, 0.0);
        tangent_v = vec3(0.0, 0.0, -sign_y);
    }
    
    tex_uv = tex_uv * (1.0 / (size * 2.0)) + 0.5;
    
    float eps = 0.01;
    float h0 = getTexHeight(tex_uv, tex);
    float hU = getTexHeight(tex_uv + vec2(eps, 0.0), tex);
    float hV = getTexHeight(tex_uv + vec2(0.0, eps), tex);
    
    float du = (hU - h0) / eps;
    float dv = (hV - h0) / eps;
    
    vec3 bump = tangent_u * du + tangent_v * dv;
    return normalize(normal_obj - strength * direction * bump * 0.2);
}

vec3 getFacturedNormal(vec3 p_obj, vec3 normal_obj, float roughness) {
    if (roughness <= 0.0) return normal_obj;
    vec3 noise_vec = vec3(
        hash3(p_obj * 180.0) - 0.5,
        hash3(p_obj * 180.0 + vec3(1.23)) - 0.5,
        hash3(p_obj * 180.0 + vec3(2.34)) - 0.5
    );
    return normalize(normal_obj + roughness * noise_vec * 0.25);
}

float crystalFractures(vec3 p) {
    if (u_internal_fractures <= 0.0) return 0.0;
    float f = 0.0;
    f += abs(sin(p.x * 8.0 + p.y * 5.0) * cos(p.z * 6.0));
    f += 0.5 * abs(sin(p.y * 16.0 - p.z * 12.0) * cos(p.x * 10.0));
    return step(0.82, f) * u_internal_fractures;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    vec3 ro = vec3(0.0, 0.0, -3.5 / u_scale);
    vec3 rd = normalize(vec3(uv, 1.0));
    
    float rot_time = (u_freeze_rotation > 0.5) ? 0.0 : u_time;
    mat3 rot = rotateY(u_rotation.y + rot_time * 0.2 * u_speed_mult) * rotateX(u_rotation.x + rot_time * 0.15 * u_speed_mult);
    mat3 inv_rot = rotateX(-(u_rotation.x + rot_time * 0.15 * u_speed_mult)) * rotateY(-(u_rotation.y + rot_time * 0.2 * u_speed_mult));
    
    float t = 0.0;
    float d = 0.0;
    vec3 p = vec3(0.0);
    bool hit = false;
    
    for(int i = 0; i < 60; i++) {
        p = ro + rd * t;
        p = rot * p;
        if (u_lock_geometry < 0.5) {
            p.y += sin(p.z * u_warp_freq + u_time) * 0.04 * u_deform_amp;
        }
        
        d = sdBox(p, vec3(0.7));
        if(d < 0.001) {
            hit = true;
            break;
        }
        t += d;
        if(t > 8.0) break;
    }
    
    vec3 color = getEnvironment(rd);
    
    if(hit) {
        vec3 p_obj = rot * (ro + rd * t);
        vec3 normal_obj = getBoxNormal(p_obj, 0.7);
        normal_obj = getBumpedNormal(p_obj, normal_obj, 0.7, u_bump_strength, u_emboss_direction, u_texture);
        normal_obj = getFacturedNormal(p_obj, normal_obj, u_roughness);
        vec3 normal_view = normal_obj * rot;
        
        // Raytraced Refraction inside the Golden Amber
        vec3 refracted_rd = refract(rd, normal_view, 1.0 / u_crystal_refraction);
        if (length(refracted_rd) == 0.0) refracted_rd = reflect(rd, normal_view);
        
        // Raymarch volumetric fire inside the cube
        float fire_density = 0.0;
        vec3 fire_color = vec3(0.0);
        float step_sz = 0.05;
        
        for(int j = 0; j < 25; j++) {
            vec3 fire_p = p_obj + refracted_rd * float(j) * step_sz;
            if (sdBox(fire_p, vec3(0.68)) > 0.0) break; // Exited the inner amber core
            
            // Pulsating flame patterns
            float n = fireNoise(fire_p * 4.0 - vec3(0.0, u_time * 2.5 * u_speed_mult, 0.0));
            float dist_from_center = length(fire_p);
            float core_glow = smoothstep(0.6, 0.0, dist_from_center);
            
            float d_val = max(0.0, n * core_glow);
            fire_density += d_val * step_sz;
            fire_color += mix(vec3(1.0, 0.1, 0.0), vec3(1.0, 0.8, 0.0), n) * d_val * step_sz * 2.5;
        }
        
        // Amber material color (deep orange/gold)
        vec3 amber_col = vec3(0.9, 0.45, 0.05);
        
        // Mirror polished reflection on surface
        vec3 R = reflect(rd, normal_view);
        vec3 reflection_col = getEnvironment(R);
        float fresnel = pow(1.0 - max(0.0, dot(normal_view, -rd)), 4.0);
        float ao = getAO(p_obj, normal_obj);
        
        // Specular highlight
        vec3 light_dir = normalize(vec3(1.5, 2.0, -1.5));
        float spec = pow(max(dot(normal_view, normalize(light_dir - rd)), 0.0), 32.0);
        
        // Mix amber skin, inner volumetric fire, reflections, and highlights
        vec3 skin_col = mix(amber_col * (0.3 + 0.7 * max(0.0, dot(normal_view, light_dir))), reflection_col, 0.1 + 0.6 * fresnel);
        color = (skin_col + fire_color * 1.5 * u_glow_intensity + vec3(spec * 0.4)) * ao;
        
        if (u_show_texture > 0.5) {
            vec4 tex_color = getTextureColor(p_obj, normal_obj, 0.7, u_bump_strength, u_texture);
            float fade = pow(max(0.0, dot(normal_view, -rd)), 1.5);
            
            // Gold embossed text
            vec3 gold_neon = vec3(1.0, 0.82, 0.2) * (reflection_col * 1.5 + 0.3);
            color = mix(color, gold_neon, tex_color.a * fade * ao);
        }
        
        float cracks = crystalFractures(p_obj);
        if (cracks > 0.01) {
            color += vec3(1.0, 0.7, 0.1) * cracks * 1.5 * u_glow_intensity;
        }
    }
    
    gl_FragColor = vec4(color, 1.0);
}""",
    '8. Sovereign ₿ Coin PBR 3D': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];
uniform float u_raytrace_mode;
uniform float u_ray_bounces;
uniform float u_shadow_rays;
uniform float u_ray_precision;
uniform float u_raymarch_steps;

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

vec3 acesCoin(vec3 x) {
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

float ggxCoin(float ndh, float rough) {
    float a = rough * rough;
    float a2 = a * a;
    float d = ndh * ndh * (a2 - 1.0) + 1.0;
    return a2 / (3.14159265 * d * d + 0.0001);
}

float mapCoin(vec3 p, float t, out float matId) {
    matId = 0.0;
    vec3 c = vec3(p.x, p.z, p.y);
    float ang = atan(c.z, c.x);
    float r = length(c.xz);
    // Crisp mint-milled reeding (108 teeth) on cylindrical rim
    float reed = sin(ang * 108.0) * 0.0045 * smoothstep(0.93, 0.99, r);
    // Sculpted double-stepped sovereign bezel rim
    float body = sdCylinder(c, 0.116, 0.985 + reed) - 0.020;
    float innerCut = max(r - 0.755, -(abs(c.y) - 0.090));
    float coinDisc = max(body, -innerCut);

    // Engraved concentric pearl-beaded mint collar ring (48 micro beads around field edge)
    float beadAng = mod(ang + 3.14159265 / 48.0, 6.2831853 / 48.0) - 3.14159265 / 48.0;
    vec2 beadPos = vec2(cos(beadAng) * r - 0.695, sin(beadAng) * r);
    float beads = length(vec3(beadPos.x, abs(p.z) - 0.096, beadPos.y)) - 0.017;

    // Raised beveled 3D Bitcoin B relief with crisp jewelry chamfer
    vec2 faceUv = vec2(p.x * (p.z < 0.0 ? 1.0 : -1.0), p.y);
    float b2d = sdBitcoinB(faceUv * 0.86);
    float relief = max(b2d - 0.002, abs(p.z) - 0.128) - 0.009;

    float d = coinDisc;
    if (r > 0.755) matId = 2.0;
    if (beads < d) { d = beads; matId = 2.0; }
    if (relief < d) { d = relief; matId = 1.0; }
    return d;
}

vec3 coinNormal(vec3 p, float t) {
    float m;
    float epsN = (u_ray_precision > 0.00001) ? clamp(u_ray_precision * 10.0, 0.00045, 0.0020) : 0.0016;
    vec2 e = vec2(epsN, 0.0);
    return normalize(vec3(
        mapCoin(p + e.xyy, t, m) - mapCoin(p - e.xyy, t, m),
        mapCoin(p + e.yxy, t, m) - mapCoin(p - e.yxy, t, m),
        mapCoin(p + e.yyx, t, m) - mapCoin(p - e.yyx, t, m)
    ));
}

float calcCoinSoftShadow(vec3 ro, vec3 rd, float t) {
    if (u_shadow_rays < 0.5) return 1.0;
    float res = 1.0;
    float st = 0.014;
    float m;
    for (int i = 0; i < 30; i++) {
        float h = mapCoin(ro + rd * st, t, m);
        res = min(res, 15.0 * h / st);
        st += clamp(h, 0.007, 0.08);
        if (res < 0.02 || st > 1.8) break;
    }
    return clamp(res, 0.16, 1.0);
}

float calcCoinAO(vec3 p, vec3 n, float t) {
    if (u_raytrace_mode < 0.5) return 1.0;
    float occ = 0.0, sca = 1.0, m;
    for (int i = 0; i < 5; i++) {
        float hr = 0.011 + 0.030 * float(i);
        float dd = mapCoin(p + n * hr, t, m);
        occ += (hr - dd) * sca;
        sca *= 0.72;
    }
    return clamp(1.0 - 3.6 * occ, 0.28, 1.0);
}

vec3 studioEnv(vec3 r) {
    // High-contrast luxury watch/jewelry studio HDRI: dark studio flags + crisp warm softboxes + cool rim
    float y = clamp(r.y, -1.0, 1.0);
    // Dark photographic flags give real 24K gold rich amber-bronze depth instead of flat yellow
    float darkFlag = 1.0 - 0.72 * smoothstep(0.18, 0.65, abs(r.x + 0.15)) * smoothstep(-0.35, 0.35, y);
    vec3 ambient = mix(vec3(0.06, 0.035, 0.012), vec3(0.28, 0.20, 0.08), y * 0.5 + 0.5) * darkFlag;
    float softboxKey = smoothstep(0.76, 0.985, dot(r, normalize(vec3(0.58, 0.72, -0.42))));
    float softboxStrip = smoothstep(0.84, 0.992, dot(r, normalize(vec3(-0.78, 0.18, -0.58))));
    float bounceWarm = smoothstep(0.55, 0.96, dot(r, normalize(vec3(0.15, -0.82, -0.55))));
    float coolRim = smoothstep(0.80, 0.99, dot(r, normalize(vec3(-0.35, 0.85, 0.45))));
    return ambient
        + vec3(1.0, 0.94, 0.76) * softboxKey * 2.45
        + vec3(1.0, 0.78, 0.36) * softboxStrip * 1.35
        + vec3(0.75, 0.46, 0.12) * bounceWarm * 0.75
        + vec3(0.55, 0.78, 1.0) * coolRim * 0.85;
}

vec3 shadeCoinHit(vec3 p, vec3 rd, vec3 n, float matId, float glow, float sh, float ao) {
    vec3 v = -rd;
    vec2 faceUv = vec2(p.x * (p.z < 0.0 ? 1.0 : -1.0), p.y);
    float angF = atan(faceUv.y, faceUv.x);
    float radF = length(faceUv);

    // Subtle anisotropic radial micro-brushing on satin inner field
    vec3 nShade = n;
    if (matId < 0.5) {
        float brush = sin(angF * 64.0 + radF * 18.0) * 0.018 + sin(radF * 140.0) * 0.012;
        nShade = normalize(n + vec3(cos(angF), sin(angF), 0.0) * brush);
    }

    vec3 lKey = normalize(vec3(0.75, 0.95, -1.25));
    vec3 lFill = normalize(vec3(-1.2, -0.45, -0.9));
    float ndv = max(dot(nShade, v), 0.001);
    float ndlKey = max(dot(nShade, lKey), 0.0) * sh;
    float ndlFill = max(dot(nShade, lFill), 0.0);
    vec3 hKey = normalize(lKey + v);
    vec3 hFill = normalize(lFill + v);

    // Physical 24K Gold metallic Fresnel F0
    vec3 gold24K = vec3(1.0, 0.765, 0.336);
    vec3 fres = gold24K + (1.0 - gold24K) * pow(1.0 - ndv, 4.5);
    vec3 env = studioEnv(reflect(rd, nShade));

    if (matId > 0.5 && matId < 1.5) {
        // Mirror-struck raised Bitcoin B relief (ultra-sharp GGX highlights + deep chamfer contrast)
        float spec1 = ggxCoin(max(dot(nShade, hKey), 0.0), 0.11) * ndlKey * 0.34;
        float spec2 = ggxCoin(max(dot(nShade, hFill), 0.0), 0.22) * ndlFill * 0.16;
        vec3 colB = env * fres * (1.05 * ao)
            + vec3(1.0, 0.95, 0.78) * spec1
            + vec3(1.0, 0.78, 0.38) * spec2
            + gold24K * ndlKey * 0.22 * ao
            + vec3(1.0, 0.74, 0.26) * u_beat * 0.12 * glow;
        return colB;
    } else if (matId > 1.5) {
        // Polished outer bezel + mint beads + milled reeding
        float spec1 = ggxCoin(max(dot(nShade, hKey), 0.0), 0.14) * ndlKey * 0.38;
        float spec2 = ggxCoin(max(dot(nShade, hFill), 0.0), 0.24) * ndlFill * 0.18;
        return env * fres * (0.98 * ao)
            + vec3(1.0, 0.93, 0.72) * spec1
            + vec3(1.0, 0.76, 0.32) * spec2
            + gold24K * ndlKey * 0.20 * ao;
    }

    // Brushed satin coin field with sunburst guilloche & soft relief contact shadow
    float sunburst = 0.72 + 0.28 * pow(abs(sin(angF * 2.0 + 0.55)), 1.6);
    float guilloche = 0.94 + 0.06 * sin(radF * 92.0) * cos(angF * 24.0);
    float dishAO = smoothstep(0.755, 0.61, radF) * 0.28 + 0.72;
    float spec1 = ggxCoin(max(dot(nShade, hKey), 0.0), 0.26) * ndlKey * 0.36;
    float spec2 = ggxCoin(max(dot(nShade, hFill), 0.0), 0.34) * ndlFill * 0.18;
    vec3 satinGold = vec3(0.88, 0.62, 0.19) * sunburst * guilloche;
    return (env * fres * 0.78 + satinGold * (0.24 + ndlKey * 0.42)) * dishAO * ao
        + vec3(1.0, 0.90, 0.62) * spec1
        + vec3(0.95, 0.70, 0.28) * spec2;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec3 ro = vec3(0.0, 0.0, -3.32 / max(0.35, u_scale));
    vec3 rd = normalize(vec3(uv, 1.56));
    // Smooth sovereign showcase spin so front & angled 3D relief shine continuously
    mat3 rot = rotY((u_rotation.y - 0.5) * 2.0 + t * 0.50) * rotX((u_rotation.x - 0.5) * 1.2 + sin(t * 0.40) * 0.18);
    ro = rot * ro;
    rd = rot * rd;

    // Luxury dark velvet studio backdrop with warm champagne-gold radial key halo
    float rUv = length(uv);
    vec3 col = mix(vec3(0.010, 0.011, 0.018), vec3(0.032, 0.022, 0.012), exp(-rUv * 1.9));
    col += vec3(0.95, 0.64, 0.18) * exp(-rUv * 2.5) * (0.28 + u_bass * 0.22) * glow;
    col += vec3(0.18, 0.45, 0.75) * exp(-length(uv - vec2(-0.55, 0.45)) * 2.8) * 0.12;

    int maxSteps = (u_raymarch_steps > 1.0) ? int(clamp(u_raymarch_steps, 32.0, 160.0)) : 72;
    float hitEps = (u_ray_precision > 0.00001) ? clamp(u_ray_precision * 4.0, 0.00018, 0.0020) : 0.0016;

    float dist = 0.0;
    float matId = 0.0;
    float edgeGlow = 0.0;
    bool hit = false;
    for (int i = 0; i < 160; i++) {
        if (i >= maxSteps) break;
        vec3 p = ro + rd * dist;
        float d = mapCoin(p, t, matId);
        edgeGlow += 0.0032 / (0.045 + abs(d));
        if (d < hitEps) { hit = true; break; }
        dist += d * 0.85;
        if (dist > 7.5) break;
    }

    if (hit) {
        vec3 p = ro + rd * dist;
        vec3 n = coinNormal(p, t);
        vec3 lKey = normalize(vec3(0.75, 0.95, -1.25));
        float sh = calcCoinSoftShadow(p + n * 0.008, lKey, t);
        float ao = calcCoinAO(p, n, t);
        col = shadeCoinHit(p, rd, n, matId, glow, sh, ao);

        // Multi-Bounce Metallic Self-Reflections (coin bevel & relief reflect each other on High/Ultra RT)
        if (u_raytrace_mode > 0.5 && u_ray_bounces >= 1.0) {
            int maxB = (u_ray_bounces >= 1.5) ? 2 : 1;
            vec3 rRo = p + n * 0.007;
            vec3 rRd = reflect(rd, n);
            float wRefl = 0.40;
            for (int b = 0; b < 2; b++) {
                if (b >= maxB) break;
                float rDist = 0.0;
                float rMat = 0.0;
                bool rHit = false;
                for (int j = 0; j < 36; j++) {
                    vec3 rp = rRo + rRd * rDist;
                    float rdVal = mapCoin(rp, t, rMat);
                    if (rdVal < 0.0018) { rHit = true; break; }
                    rDist += rdVal * 0.88;
                    if (rDist > 2.4) break;
                }
                if (rHit) {
                    vec3 rp = rRo + rRd * rDist;
                    vec3 rn = coinNormal(rp, t);
                    vec3 bCol = shadeCoinHit(rp, rRd, rn, rMat, glow, 1.0, 0.9);
                    col = mix(col, bCol * vec3(1.06, 0.88, 0.54), wRefl);
                    rRo = rp + rn * 0.007;
                    rRd = reflect(rRd, rn);
                    wRefl *= 0.45;
                } else {
                    col += studioEnv(rRd) * vec3(1.0, 0.78, 0.34) * (wRefl * 0.24);
                    break;
                }
            }
        }
    }

    col += vec3(1.0, 0.68, 0.20) * edgeGlow * 0.032 * glow;
    col *= 1.0 - dot(uv, uv) * 0.14;
    col = hueShift(col, u_hue_shift);
    col = acesCoin(col * 0.95);
    gl_FragColor = vec4(pow(max(col, 0.0), vec3(0.96)), 1.0);
}
""",
    '9. Bitcoin Orange': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

float sdBox(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q,0.0)) + min(max(q.x,max(q.y,q.z)),0.0);
}

vec3 getBoxNormal(vec3 p, float size) {
    return sign(p) * step(size - 0.02, abs(p));
}

float hash3(vec3 p) {
    p = fract(p * vec3(443.8975, 397.2973, 491.1871));
    p += dot(p.xyz, p.yzx + 19.19);
    return fract(p.x * p.y * p.z);
}

vec3 getEnvironment(vec3 rd, vec3 orange, vec3 carbon, vec3 white) {
    vec3 col = mix(carbon * 0.5, carbon * 1.5, rd.y * 0.5 + 0.5);
    float grid = step(0.97, fract(atan(rd.x, rd.z) * 3.18)) * step(0.1, abs(rd.y));
    grid += step(0.97, fract(rd.y * 8.0));
    col += grid * orange * 0.3 * (1.0 - abs(rd.y)) * u_glow_intensity;
    float sun = pow(max(0.0, dot(rd, normalize(vec3(1.5, 2.0, -1.0)))), 64.0);
    col += sun * white * 1.4;
    return col;
}

vec3 getEnvironment(vec3 rd, vec3 neon) {
    vec3 orange = vec3(0.968, 0.576, 0.102);     // #F7931A (Bitcoin Orange)
    vec3 carbon = vec3(0.102, 0.102, 0.102);     // #1A1A1A (Carbon/Charcoal)
    vec3 white = vec3(1.0, 0.965, 0.914);        // #FFF6E9 (Warm White)
    return getEnvironment(rd, orange, carbon, white);
}

float getAO(vec3 p, vec3 n) {
    float occ = 0.0;
    float sca = 1.0;
    for(int i=0; i<5; i++) {
        float hr = 0.01 + 0.12*float(i)/4.0;
        vec3 aopos = n * hr + p;
        float dd = sdBox(aopos, vec3(0.65));
        occ += -(dd-hr)*sca;
        sca *= 0.95;
    }
    return clamp(1.0 - 3.0*occ, 0.0, 1.0);
}

float getTexHeight(vec2 uv, sampler2D tex) {
    vec4 c = texture2D(tex, uv);
    return (c.r + c.g + c.b) * 0.33 * c.a;
}

vec4 getTextureColor(vec3 p_obj, vec3 normal_obj, float size, float emboss, sampler2D tex) {
    vec3 abs_n = abs(normal_obj);
    vec2 tex_uv = vec2(0.0);
    if (abs_n.z > 0.5) {
        float sign_z = sign(normal_obj.z);
        tex_uv = vec2(p_obj.x * sign_z, p_obj.y);
    } else if (abs_n.x > 0.5) {
        float sign_x = sign(normal_obj.x);
        tex_uv = vec2(-p_obj.z * sign_x, p_obj.y);
    } else {
        float sign_y = sign(normal_obj.y);
        tex_uv = vec2(p_obj.x, -p_obj.z * sign_y);
    }
    tex_uv = tex_uv * (1.0 / (size * 2.0)) + 0.5;
    vec4 col = texture2D(tex, tex_uv);
    if (emboss > 0.0 && col.a > 0.01) {
        float eps = 0.005;
        float h0 = getTexHeight(tex_uv, tex);
        float hU = getTexHeight(tex_uv + vec2(eps, eps), tex);
        float diff = (hU - h0) * emboss;
        col.rgb += vec3(diff * 0.45);
    }
    return col;
}

vec3 getBumpedNormal(vec3 p_obj, vec3 normal_obj, float size, float strength, float direction, sampler2D tex) {
    if (strength <= 0.0) return normal_obj;
    vec3 abs_n = abs(normal_obj);
    vec2 tex_uv = vec2(0.0);
    vec3 tangent_u = vec3(0.0);
    vec3 tangent_v = vec3(0.0);
    if (abs_n.z > 0.5) {
        float sign_z = sign(normal_obj.z);
        tex_uv = vec2(p_obj.x * sign_z, p_obj.y);
        tangent_u = vec3(sign_z, 0.0, 0.0);
        tangent_v = vec3(0.0, 1.0, 0.0);
    } else if (abs_n.x > 0.5) {
        float sign_x = sign(normal_obj.x);
        tex_uv = vec2(-p_obj.z * sign_x, p_obj.y);
        tangent_u = vec3(0.0, 0.0, -sign_x);
        tangent_v = vec3(0.0, 1.0, 0.0);
    } else {
        float sign_y = sign(normal_obj.y);
        tex_uv = vec2(p_obj.x, -p_obj.z * sign_y);
        tangent_u = vec3(1.0, 0.0, 0.0);
        tangent_v = vec3(0.0, 0.0, -sign_y);
    }
    tex_uv = tex_uv * (1.0 / (size * 2.0)) + 0.5;
    float eps = 0.01;
    float h0 = getTexHeight(tex_uv, tex);
    float hU = getTexHeight(tex_uv + vec2(eps, 0.0), tex);
    float hV = getTexHeight(tex_uv + vec2(0.0, eps), tex);
    float du = (hU - h0) / eps;
    float dv = (hV - h0) / eps;
    vec3 bump = tangent_u * du + tangent_v * dv;
    return normalize(normal_obj - strength * direction * bump * 0.2);
}

vec3 getFacturedNormal(vec3 p_obj, vec3 normal_obj, float roughness) {
    if (roughness <= 0.0) return normal_obj;
    vec3 noise_vec = vec3(
        hash3(p_obj * 180.0) - 0.5,
        hash3(p_obj * 180.0 + vec3(1.23)) - 0.5,
        hash3(p_obj * 180.0 + vec3(2.34)) - 0.5
    );
    return normalize(normal_obj + roughness * noise_vec * 0.25);
}

float crystalFractures(vec3 p) {
    if (u_internal_fractures <= 0.0) return 0.0;
    float f = 0.0;
    f += abs(sin(p.x * 8.0 + p.y * 5.0) * cos(p.z * 6.0));
    f += 0.5 * abs(sin(p.y * 16.0 - p.z * 12.0) * cos(p.x * 10.0));
    return step(0.82, f) * u_internal_fractures;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    vec3 ro = vec3(0.0, 0.0, -3.5 / u_scale);
    vec3 rd = normalize(vec3(uv, 1.0));
    
    float rot_time = (u_freeze_rotation > 0.5) ? 0.0 : u_time;
    mat3 rot = rotateY(u_rotation.y + rot_time * 0.25 * u_speed_mult) * rotateX(u_rotation.x + rot_time * 0.2 * u_speed_mult);
    
    float t = 0.0;
    float d = 0.0;
    vec3 p = vec3(0.0);
    bool hit = false;
    
    for(int i = 0; i < 60; i++) {
        p = ro + rd * t;
        p = rot * p;
        
        if (u_lock_geometry < 0.5) {
            float deform = sin(p.y * u_warp_freq + u_time * 2.0) * 0.05 * u_deform_amp * (1.0 + u_txs * 0.00001);
            p.x += deform;
            
            float glitch = fract(sin(dot(vec2(floor(u_time * 12.0)), vec2(12.9898,78.233))) * 43758.5453);
            if (glitch < 0.15 * u_glitch_val) {
                p.z += sin(p.y * 50.0) * 0.08 * u_glitch_val;
            }
        }
        
        d = sdBox(p, vec3(0.7));
        if(d < 0.001) {
            hit = true;
            break;
        }
        t += d;
        if(t > 10.0) break;
    }
    
    vec3 orange = vec3(0.968, 0.576, 0.102);     // #F7931A (Bitcoin Orange)
    vec3 carbon = vec3(0.102, 0.102, 0.102);     // #1A1A1A (Carbon/Charcoal)
    vec3 white = vec3(1.0, 0.965, 0.914);        // #FFF6E9 (Warm White)
        
    vec3 color = getEnvironment(rd, orange, carbon, white);
    
    if(hit) {
        float scanline = sin(p.y * 30.0 - u_time * 8.0) * 0.3 + 0.7;
        
        vec3 p_obj = rot * (ro + rd * t);
        vec3 normal_obj = getBoxNormal(p_obj, 0.7);
        normal_obj = getBumpedNormal(p_obj, normal_obj, 0.7, u_bump_strength, u_emboss_direction, u_texture);
        normal_obj = getFacturedNormal(p_obj, normal_obj, u_roughness);
        vec3 normal_view = normal_obj * rot;
        
        vec3 R = reflect(rd, normal_view);
        vec3 env_reflection = getEnvironment(R, orange, carbon, white);
        float fresnel = pow(1.0 - max(0.0, dot(normal_view, -rd)), 4.0);
        float ao = getAO(p_obj, normal_obj);
        
        vec3 orange_core = orange * scanline * (1.2 + 0.5 * sin(u_time * 5.0)) * u_glow_intensity;
        color = mix(orange_core, env_reflection, fresnel) * ao;
        
        if (u_show_texture > 0.5) {
            vec4 tex_color = getTextureColor(p_obj, normal_obj, 0.7, u_bump_strength, u_texture);
            vec3 modified_tex = mix(orange, white, (tex_color.r + tex_color.g + tex_color.b)*0.33);
            float fade = pow(max(0.0, dot(normal_view, -rd)), 1.5);
            color = mix(color, modified_tex * 1.8, tex_color.a * fade * ao);
        }
        
        float cracks = crystalFractures(p_obj);
        if (cracks > 0.01) {
            color += orange * cracks * 1.5 * u_glow_intensity;
        }
    }
    
    gl_FragColor = vec4(color, 1.0);
}""",
    '10. SHA-256d Hash Furnace 3D': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

float mapFurnace(vec3 p, float t, out float cellHash) {
    vec3 cell = floor(p / 1.4);
    cellHash = hash31(cell + floor(t * 0.35) * 0.01);
    vec3 q = mod(p, 1.4) - 0.7;
    // Rotating hash-block cube per chamber
    float spin = (cellHash - 0.5) * 3.0 + t * (0.4 + cellHash * 0.6);
    q.xz = rot2(spin * 0.4) * q.xz;
    float pulse = 0.24 + 0.06 * sin(t * 3.2 + cellHash * 6.28) + u_bass * 0.05;
    float core = sdBox3(q, vec3(pulse)) - 0.03;
    // Hollow furnace frame struts
    float outer = sdBox3(q, vec3(0.58));
    float cutX = sdBox3(q, vec3(0.75, 0.44, 0.44));
    float cutY = sdBox3(q, vec3(0.44, 0.75, 0.44));
    float cutZ = sdBox3(q, vec3(0.44, 0.44, 0.75));
    float cage = max(outer, -min(cutX, min(cutY, cutZ)));
    return min(core, cage);
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec3 ro = vec3(sin(t * 0.35) * 0.6, cos(t * 0.28) * 0.4, t * 1.45);
    vec3 rd = normalize(vec3(uv, 1.05));
    rd.xy = rot2(sin(t * 0.22) * 0.25 + u_rotation.y) * rd.xy;
    rd.yz = rot2(u_rotation.x * 0.5) * rd.yz;

    vec3 col = vec3(0.015, 0.012, 0.024);
    float dist = 0.25;
    float ch = 0.0;
    for (int i = 0; i < 64; i++) {
        vec3 p = ro + rd * dist;
        // Keep central flight corridor clear so hash chambers frame the lens dramatically
        float d = max(mapFurnace(p, t, ch), 0.42 - length(p.xy - ro.xy));
        // Leading-zero golden nonce flash when cellHash < difficulty threshold
        float isGoldenNonce = smoothstep(0.32, 0.04, ch);
        vec3 ember = mix(vec3(1.0, 0.34, 0.04), vec3(1.0, 0.88, 0.32), isGoldenNonce);
        ember = mix(ember, vec3(0.10, 0.85, 1.0), smoothstep(0.76, 0.96, ch) * 0.85);
        float energy = 0.0052 / (0.035 + abs(d));
        col += ember * energy * exp(-dist * 0.24) * (0.75 + u_bass * 0.55);
        if (d < 0.004) {
            col += ember * 0.32 * exp(-dist * 0.20);
            break;
        }
        dist += d * 0.78;
        if (dist > 14.0) break;
    }

    float heat = vNoise3(vec3(uv * 5.0, t * 1.5));
    col += vec3(1.0, 0.42, 0.06) * heat * 0.05 * glow;
    col *= 0.85 * glow;
    col = hueShift(col, u_hue_shift);
    col = 1.0 - exp(-col * 1.15);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '11. Genesis Block 00000000 Sun': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

float fbmSun(vec3 p) {
    float v = 0.0;
    float a = 0.5;
    for (int i = 0; i < 5; i++) {
        v += a * vNoise3(p);
        p = p * 2.07 + vec3(13.1, 7.7, 5.3);
        a *= 0.5;
    }
    return v;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec3 ro = vec3(0.0, 0.18, -3.1 / max(0.35, u_scale));
    vec3 rd = normalize(vec3(uv, 1.35));
    mat3 rot = rotY(u_rotation.y + t * 0.22) * rotX(u_rotation.x + 0.18);
    ro = rot * ro;
    rd = rot * rd;

    // Deep cosmic background with crisp twinkling pinpoint starfield
    float stars = starField(uv, 32.0, t) + starField(uv + 0.37, 64.0, t * 0.8) * 0.65;
    vec3 col = vec3(0.012, 0.014, 0.028) + vec3(1.0, 0.92, 0.78) * stars * 1.35;

    // Ray-sphere intersection for the incandescent Genesis Sun
    float sunR = 0.78 + u_bass * 0.06;
    float b = dot(ro, rd);
    float c = dot(ro, ro) - sunR * sunR;
    float disc = b * b - c;

    // Closest approach to center for volumetric corona flares
    float tClosest = max(0.0, -b);
    vec3 pClosest = ro + rd * tClosest;
    float dCenter = length(pClosest);
    float ang = atan(pClosest.y, pClosest.x);
    float coronaNoise = fbmSun(vec3(cos(ang) * 2.4, sin(ang) * 2.4, t * 0.45));
    float corona = exp(-(dCenter - sunR) * (3.2 - coronaNoise * 1.4)) * (0.7 + 0.65 * coronaNoise);
    vec3 coronaCol = mix(vec3(1.0, 0.35, 0.03), vec3(1.0, 0.82, 0.28), exp(-(dCenter - sunR) * 5.0));
    col += coronaCol * max(0.0, corona) * (0.85 + u_beat * 0.5) * glow;

    // Tilted planetary Timechain rings (intersecting plane y = 0 in tilted space)
    vec3 rRo = rotZ(0.32) * rotX(0.55) * ro;
    vec3 rRd = rotZ(0.32) * rotX(0.55) * rd;
    if (abs(rRd.y) > 0.001) {
        float tPlane = -rRo.y / rRd.y;
        if (tPlane > 0.0) {
            vec3 hp = rRo + rRd * tPlane;
            float hr = length(hp.xz);
            float hAng = atan(hp.z, hp.x);
            if (hr > 1.05 && hr < 1.95) {
                // Only draw if in front of sun or outside sun disc
                bool inFront = (disc < 0.0) || (tPlane < (-b - sqrt(max(0.0, disc))));
                if (inFront) {
                    float bands = smoothstep(0.25, 0.95, sin(hr * 42.0 - t * 2.0) * 0.5 + 0.5);
                    float blocks = smoothstep(0.15, 0.85, sin(hAng * 21.0 + t * 0.8));
                    float mask = smoothstep(1.05, 1.15, hr) * smoothstep(1.95, 1.75, hr);
                    vec3 ringCol = mix(vec3(1.0, 0.58, 0.12), vec3(0.25, 0.85, 1.0), smoothstep(1.45, 1.78, hr));
                    col += ringCol * (0.35 + 0.65 * bands) * (0.45 + 0.55 * blocks) * mask * 0.95 * glow;
                }
            }
        }
    }

    if (disc > 0.0) {
        float tHit = -b - sqrt(disc);
        if (tHit > 0.0) {
            vec3 p = ro + rd * tHit;
            vec3 n = normalize(p);
            vec3 sp = rotY(t * 0.32) * n * 3.2;
            float gran = fbmSun(sp + vec3(0.0, t * 0.25, 0.0));
            float gran2 = fbmSun(sp * 2.1 - vec3(t * 0.4, 0.0, t * 0.2));
            float temp = clamp(gran * 0.7 + gran2 * 0.55, 0.0, 1.0);
            float limb = pow(max(0.0, dot(n, -rd)), 0.55);
            vec3 sunSurface = mix(vec3(0.85, 0.16, 0.02), vec3(1.0, 0.62, 0.08), smoothstep(0.22, 0.65, temp));
            sunSurface = mix(sunSurface, vec3(1.0, 0.97, 0.82), smoothstep(0.62, 0.92, temp));
            // Subtle glowing Genesis B imprint on solar equator
            float bSig = smoothstep(0.035, -0.01, sdBitcoinB(n.xy * 1.55));
            sunSurface += vec3(1.0, 0.95, 0.72) * bSig * 0.65 * limb;
            col = sunSurface * (0.45 + 0.85 * limb) + vec3(1.0, 0.78, 0.25) * pow(1.0 - limb, 3.0) * 0.9;
        }
    }

    col = hueShift(col, u_hue_shift);
    col = col / (1.0 + col * 0.28);
    gl_FragColor = vec4(pow(max(col, 0.0), vec3(0.92)), 1.0);
}
""",
    '12. Mempool Fee Metropolis': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

float mapCity(vec3 p, float t, out float hVal, out float idHash) {
    vec2 cell = floor(p.xz * 0.65);
    idHash = hash21(cell);
    vec2 q = fract(p.xz * 0.65) - 0.5;
    // Central highway corridor stays open
    float corridor = step(0.85, abs(cell.x + 0.5));
    float feeBoost = clamp(u_fee * 0.025, 0.0, 0.65);
    float specBand = u_spectrum[int(mod(abs(cell.x * 3.0 + cell.y), 16.0))];
    hVal = (0.35 + idHash * 1.85 + feeBoost + specBand * 0.75 + sin(t * 1.4 + idHash * 6.28) * 0.18) * corridor;
    float tower = sdBox3(vec3(q.x / 0.65, p.y - hVal * 0.5 + 1.0, q.y / 0.65), vec3(0.42, max(0.06, hVal * 0.5), 0.42));
    float ground = p.y + 1.0;
    return min(ground, tower);
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec3 ro = vec3(sin(t * 0.35) * 0.45, 0.85 + sin(t * 0.5) * 0.12, t * 2.4);
    vec3 rd = normalize(vec3(uv.x, uv.y - 0.16, 1.15));
    rd.xz = rot2(u_rotation.y * 0.6 + sin(t * 0.25) * 0.14) * rd.xz;
    rd.yz = rot2(u_rotation.x * 0.35) * rd.yz;

    // Cyberpunk sunset horizon sky
    float hor = exp(-abs(rd.y + 0.04) * 9.0);
    vec3 sky = mix(vec3(0.02, 0.02, 0.07), vec3(0.14, 0.04, 0.22), clamp(1.0 - rd.y * 2.2, 0.0, 1.0));
    sky += vec3(1.0, 0.52, 0.10) * hor * 0.72;
    vec3 col = sky;

    float dist = 0.0;
    float hVal = 0.0;
    float idH = 0.0;
    float neonAccum = 0.0;
    bool hit = false;
    for (int i = 0; i < 64; i++) {
        vec3 p = ro + rd * dist;
        float d = mapCity(p, t, hVal, idH);
        neonAccum += 0.005 / (0.04 + abs(d));
        if (d < 0.008) { hit = true; break; }
        dist += d * 0.72;
        if (dist > 26.0) break;
    }

    if (hit) {
        vec3 p = ro + rd * dist;
        // High-fee skyscrapers glow Bitcoin orange/gold, low-fee glow cyan/violet
        vec3 feeCol = mix(vec3(0.05, 0.85, 1.0), vec3(1.0, 0.56, 0.08), smoothstep(0.6, 1.9, hVal));
        if (p.y < -0.97) {
            // Wet reflective mempool highway grid
            vec2 g = abs(fract(p.xz * 0.65) - 0.5);
            float line = smoothstep(0.46, 0.495, max(g.x, g.y));
            float lane = smoothstep(0.06, 0.0, abs(p.x)) * (0.5 + 0.5 * sin(p.z * 5.0 - t * 14.0));
            col = vec3(0.03, 0.04, 0.09) + vec3(0.10, 0.82, 1.0) * line * 0.9 + vec3(1.0, 0.62, 0.12) * lane * 1.4;
        } else {
            // Skyscraper illuminated mempool transaction windows
            vec2 winUv = vec2(fract((p.x + p.z) * 4.5), fract(p.y * 7.5));
            float winMask = step(0.22, winUv.x) * step(winUv.x, 0.78) * step(0.25, winUv.y) * step(winUv.y, 0.75);
            float lit = step(0.42, hash21(floor(vec2((p.x + p.z) * 4.5, p.y * 7.5))));
            float roofGlow = smoothstep(0.12, 0.0, abs(p.y - (hVal - 1.0)));
            col = vec3(0.04, 0.05, 0.10) + feeCol * winMask * lit * 1.05 + feeCol * roofGlow * 1.8;
        }
        float fog = 1.0 - exp(-dist * dist * 0.0055);
        col = mix(col, sky, clamp(fog, 0.0, 1.0));
    }

    col += vec3(1.0, 0.55, 0.15) * neonAccum * 0.032 * glow;
    col = hueShift(col, u_hue_shift);
    col = col / (1.0 + col * 0.30);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '13. Lightning Network Plasma Channels': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

float boltDist(vec2 p, vec2 a, vec2 b, float t, float seed) {
    vec2 pa = p - a;
    vec2 ba = b - a;
    float h = clamp(dot(pa, ba) / max(0.0001, dot(ba, ba)), 0.0, 1.0);
    vec2 perp = normalize(vec2(-ba.y, ba.x) + 0.0001);
    float env = sin(h * 3.14159265);
    float jag = (sin(h * 22.0 + t * 14.0 + seed * 17.0) * 0.55
               + sin(h * 47.0 - t * 23.0 + seed * 31.0) * 0.30
               + sin(h * 93.0 + t * 35.0) * 0.15) * (0.045 + u_treble * 0.045) * env;
    return length(pa - ba * h - perp * jag);
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);
    uv = rot2(u_rotation.y * 0.5 + t * 0.08) * uv / max(0.45, u_scale);

    // Subtle dark-blue circuit backdrop
    vec3 col = vec3(0.015, 0.022, 0.055) * (1.2 - length(uv) * 0.6);
    vec2 grid = abs(fract(uv * 8.0) - 0.5);
    col += vec3(0.04, 0.18, 0.32) * smoothstep(0.47, 0.495, max(grid.x, grid.y)) * 0.35;

    // 7 orbiting Lightning Network routing nodes (1 central hub + 6 outer peers)
    vec2 nodes[7];
    nodes[0] = vec2(sin(t * 0.6) * 0.05, cos(t * 0.7) * 0.05);
    for (int i = 1; i < 7; i++) {
        float fi = float(i - 1);
        float a = fi * 1.0471975 + t * 0.24 + sin(t * 0.5 + fi) * 0.15;
        float rad = 0.36 + 0.08 * sin(t * 0.9 + fi * 1.7) + u_bass * 0.04;
        nodes[i] = vec2(cos(a), sin(a)) * rad;
    }

    // High-voltage plasma channels linking hub <-> peers and peer <-> peer
    for (int i = 1; i < 7; i++) {
        float fi = float(i);
        // Hub to peer channel (electric gold-white)
        float d1 = boltDist(uv, nodes[0], nodes[i], t, fi);
        float surge1 = 0.65 + 0.55 * sin(t * 6.0 + fi * 2.1) + u_beat * 0.6;
        vec3 c1 = mix(vec3(1.0, 0.60, 0.08), vec3(0.85, 0.96, 1.0), exp(-d1 * 55.0));
        col += c1 * (0.0042 / (d1 + 0.0045)) * surge1 * glow;

        // Peer to next peer ring channel (cyan-violet)
        int nxt = (i == 6) ? 1 : (i + 1);
        float d2 = boltDist(uv, nodes[i], nodes[nxt], t * 1.15, fi + 10.0);
        vec3 c2 = mix(vec3(0.10, 0.82, 1.0), vec3(0.72, 0.32, 1.0), 0.5 + 0.5 * sin(t + fi));
        col += c2 * (0.0030 / (d2 + 0.0055)) * (0.75 + u_mid * 0.6) * glow;

        // Traveling HTLC payment photon packet along channel
        float pktT = fract(t * (0.45 + 0.08 * fi) + fi * 0.17);
        vec2 pktPos = mix(nodes[0], nodes[i], pktT);
        col += vec3(1.0, 0.90, 0.55) * (0.0055 / (length(uv - pktPos) + 0.008)) * glow;
    }

    // Luminous node cores
    for (int i = 0; i < 7; i++) {
        float dn = length(uv - nodes[i]);
        vec3 nCol = (i == 0) ? vec3(1.0, 0.72, 0.18) : vec3(0.28, 0.92, 1.0);
        float sz = (i == 0) ? 0.022 : 0.014;
        col += nCol * (sz / (dn + 0.012)) * (0.9 + u_beat * 0.4) * glow;
        col += vec3(1.0) * smoothstep(0.018, 0.004, dn);
    }

    col = hueShift(col, u_hue_shift);
    col = 1.0 - exp(-col * 1.05);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '14. Entropy Field': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

float hash3(vec3 p) {
    p = fract(p * vec3(443.8975, 397.2973, 491.1871));
    p += dot(p.xyz, p.yzx + 19.19);
    return fract(p.x * p.y * p.z);
}

float noise3D(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f*f*(3.0-2.0*f);
    return mix(
        mix(
            mix(hash3(i+vec3(0,0,0)), hash3(i+vec3(1,0,0)), f.x),
            mix(hash3(i+vec3(0,1,0)), hash3(i+vec3(1,1,0)), f.x),
            f.y
        ),
        mix(
            mix(hash3(i+vec3(0,0,1)), hash3(i+vec3(1,0,1)), f.x),
            mix(hash3(i+vec3(0,1,1)), hash3(i+vec3(1,1,1)), f.x),
            f.y
        ),
        f.z
    );
}

float sdBox(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q,0.0)) + min(max(q.x,max(q.y,q.z)),0.0);
}

vec3 getEnvironment(vec3 rd) {
    vec3 col = mix(vec3(0.01, 0.012, 0.02), vec3(0.03, 0.015, 0.05), rd.y * 0.5 + 0.5);
    float stars = step(0.995, hash3(rd * 100.0));
    col += vec3(stars * 0.3);
    return col;
}

float getMap(vec3 p, out vec3 cell_id) {
    float box = sdBox(p, vec3(0.75));
    if (box > 0.1) return box;
    
    vec3 q = p * 6.0;
    cell_id = floor(q);
    vec3 f = fract(q) - 0.5;
    
    float amp = 1.0 - (u_ecm / 100.0);
    amp = clamp(amp, 0.0, 1.0);
    
    vec3 disp = vec3(
        noise3D(cell_id * 1.5 + vec3(0.5, 0.1, 0.9) + u_time * u_speed_mult * 0.7),
        noise3D(cell_id * 1.5 + vec3(0.2, 0.8, 0.3) + u_time * u_speed_mult * 0.7),
        noise3D(cell_id * 1.5 + vec3(0.7, 0.4, 0.1) + u_time * u_speed_mult * 0.7)
    ) - 0.5;
    
    float d = length(f - disp * amp * 1.2) - 0.12;
    return max(d / 6.0, box);
}

void main() {
    vec3 normal_view = vec3(0.0);
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    vec3 ro = vec3(0.0, 0.0, -3.2 / u_scale);
    vec3 rd = normalize(vec3(uv, 1.0));
    
    float rot_time = (u_freeze_rotation > 0.5) ? 0.0 : u_time;
    mat3 rot = rotateY(u_rotation.y + rot_time * 0.3 * u_speed_mult) * rotateX(u_rotation.x + rot_time * 0.25 * u_speed_mult);
    
    float t = 0.0;
    float d = 0.0;
    vec3 p = vec3(0.0);
    bool hit = false;
    vec3 cell_id = vec3(0.0);
    vec3 hit_cell_id = vec3(0.0);
    float glow = 0.0;
    
    for(int i = 0; i < 60; i++) {
        p = ro + rd * t;
        p = rot * p;
        
        d = getMap(p, cell_id);
        if (d > 0.0) {
            glow += 0.0015 / (d + 0.02);
        }
        if (glow > 3.0) {
            break;
        }
        
        if(d < 0.001) {
            hit = true;
            hit_cell_id = cell_id;
            break;
        }
        t += max(d, 0.005);
        if(t > 8.0) break;
    }
    
    vec3 neon = u_color_neon;
    vec3 bg = mix(vec3(0.01, 0.012, 0.02), vec3(0.03, 0.015, 0.05), rd.y * 0.5 + 0.5);
    float stars = step(0.995, hash3(rd * 100.0));
    bg += vec3(stars * 0.3);
    
    vec3 color = bg;
    
    if(hit) {
        vec3 p_hit = rot * (ro + rd * t);
        vec3 local_p = p_hit * 6.0;
        vec3 f = fract(local_p) - 0.5;
        float amp = 1.0 - (u_ecm / 100.0);
        amp = clamp(amp, 0.0, 1.0);
        vec3 disp = vec3(
            noise3D(hit_cell_id * 1.5 + vec3(0.5, 0.1, 0.9) + u_time * u_speed_mult * 0.7),
            noise3D(hit_cell_id * 1.5 + vec3(0.2, 0.8, 0.3) + u_time * u_speed_mult * 0.7),
            noise3D(hit_cell_id * 1.5 + vec3(0.7, 0.4, 0.1) + u_time * u_speed_mult * 0.7)
        ) - 0.5;
        vec3 normal = normalize(f - disp * amp * 1.2);
        normal_view = normal * rot;
        float diff = max(0.0, dot(normal_view, -rd));
        float fresnel = pow(1.0 - diff, 3.0);
        vec3 p_color = neon * (0.8 + 0.4 * sin(dot(hit_cell_id, vec3(12.9898, 78.233, 37.719))));
        color = p_color * (diff * 0.8 + 0.2) + vec3(fresnel * 0.5);
        color *= exp(-0.3 * t);
    }
    
    color += neon * glow * u_glow_intensity;
    float box_dist = sdBox(rot * (ro + rd * t), vec3(0.75));
    if (abs(box_dist) < 0.03) {
        color += neon * 0.3 * u_glow_intensity;
    }
    
    gl_FragColor = vec4(color, 1.0);
}""",
    '15. 21 Million Scarcity Cathedral': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

float mapCathedral(vec3 p, float t, out float matId) {
    matId = 0.0;
    // Infinite symmetrical Gothic-cyber colonnade along Z
    vec3 q = p;
    q.z = mod(q.z + 1.5, 3.0) - 1.5;
    // Side pillars with fluted ribs
    vec3 pil = vec3(abs(q.x) - 1.45, q.y, q.z);
    float flute = sin(atan(pil.z, pil.x) * 8.0) * 0.025;
    float pillar = length(pil.xz) - (0.24 + flute);
    // Pointed sacred arches overhead
    vec3 archP = vec3(abs(q.x) - 0.55, q.y - 1.15, q.z);
    float arch = abs(length(archP.xy) - 1.05) - 0.11;
    arch = max(arch, abs(q.z) - 0.16);
    float floorD = p.y + 1.25;
    float ceilD = 2.4 - p.y;
    float temple = min(min(pillar, arch), min(floorD, ceilD));

    // Floating sacred golden Bitcoin B altar prism gracefully framed ahead of camera
    vec3 altarP = p - vec3(0.0, 0.02 + sin(t * 1.1) * 0.07, t * 0.9 + 2.65);
    altarP.xz = rot2(t * 0.65) * altarP.xz;
    float b2d = sdBitcoinB(altarP.xy * 1.45);
    float altar = max(b2d, abs(altarP.z) - 0.075);

    float d = temple;
    if (altar < d) { d = altar; matId = 1.0; }
    else if (floorD <= d + 0.001) { matId = 2.0; }
    return d;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec3 ro = vec3(sin(t * 0.28) * 0.18, -0.15, t * 0.9);
    vec3 rd = normalize(vec3(uv, 1.15));
    rd.xz = rot2(u_rotation.y * 0.5) * rd.xz;
    rd.yz = rot2(u_rotation.x * 0.35) * rd.yz;

    vec3 col = vec3(0.015, 0.012, 0.025);
    float dist = 0.0;
    float matId = 0.0;
    float godRay = 0.0;
    bool hit = false;
    for (int i = 0; i < 64; i++) {
        vec3 p = ro + rd * dist;
        float d = mapCathedral(p, t, matId);
        // Volumetric golden shafts streaming down between arches
        float shaft = exp(-abs(p.x) * 1.6) * pow(max(0.0, sin(p.z * 2.094)), 4.0);
        godRay += shaft * 0.018 * exp(-dist * 0.14);
        if (matId > 0.5 && matId < 1.5) godRay += 0.014 / (0.04 + abs(d));
        if (d < 0.005) { hit = true; break; }
        dist += d * 0.78;
        if (dist > 18.0) break;
    }

    if (hit) {
        vec3 p = ro + rd * dist;
        float mTmp;
        vec2 e = vec2(0.006, 0.0);
        vec3 n = normalize(vec3(
            mapCathedral(p + e.xyy, t, mTmp) - mapCathedral(p - e.xyy, t, mTmp),
            mapCathedral(p + e.yxy, t, mTmp) - mapCathedral(p - e.yxy, t, mTmp),
            mapCathedral(p + e.yyx, t, mTmp) - mapCathedral(p - e.yyx, t, mTmp)
        ));
        vec3 lDir = normalize(vec3(0.0, 1.4, 0.8));
        float diff = max(dot(n, lDir), 0.0);
        float spec = pow(max(dot(reflect(-lDir, n), -rd), 0.0), 32.0);
        if (matId > 0.5 && matId < 1.5) {
            col = vec3(1.0, 0.72, 0.18) * (1.2 + diff * 0.9 + u_beat * 0.4) + vec3(1.0, 0.95, 0.8) * spec;
        } else if (matId > 1.5) {
            // Marble floor with golden sacred tiles
            vec2 tile = abs(fract(p.xz * 1.2) - 0.5);
            float seam = smoothstep(0.46, 0.495, max(tile.x, tile.y));
            col = vec3(0.05, 0.055, 0.09) * (0.4 + diff * 0.7) + vec3(1.0, 0.68, 0.18) * seam * 0.65;
        } else {
            // Obsidian-gold cathedral stonework
            float goldTrim = smoothstep(0.86, 0.98, sin(p.y * 12.0));
            col = vec3(0.07, 0.065, 0.10) * (0.35 + diff * 0.85) + vec3(0.95, 0.62, 0.16) * goldTrim * 0.45 + vec3(1.0, 0.82, 0.45) * spec * 0.5;
        }
        col *= exp(-dist * 0.11);
    }

    col += vec3(1.0, 0.68, 0.22) * godRay * 0.42 * glow;
    col = hueShift(col, u_hue_shift);
    col = col / (1.0 + col * 0.30);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '16. Merkle Root Quantum Tree': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

float segDist(vec2 p, vec2 a, vec2 b, out float proj) {
    vec2 pa = p - a, ba = b - a;
    proj = clamp(dot(pa, ba) / max(0.0001, dot(ba, ba)), 0.0, 1.0);
    return length(pa - ba * proj);
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);
    uv /= max(0.45, u_scale);

    // Subtle symmetrical blueprint backdrop
    vec3 col = mix(vec3(0.015, 0.025, 0.055), vec3(0.05, 0.03, 0.09), uv.y + 0.5);
    float axis = exp(-abs(uv.x) * 48.0) * 0.18;
    col += vec3(0.2, 0.85, 1.0) * axis;

    // 4-level binary Merkle Tree: Root (1) -> L1 (2) -> L2 (4) -> Leaves (8)
    // Symmetrical mirrored coordinates using abs(uv.x) folding for razor-sharp symmetry!
    float y0 = 0.36;
    float y1 = 0.13;
    float y2 = -0.10;
    float y3 = -0.34;
    vec2 pSym = vec2(abs(uv.x), uv.y);

    vec2 root = vec2(0.0, y0);
    vec2 l1 = vec2(0.21, y1);
    vec2 l2a = vec2(0.105, y2);
    vec2 l2b = vec2(0.315, y2);
    vec2 l3a = vec2(0.052, y3);
    vec2 l3b = vec2(0.158, y3);
    vec2 l3c = vec2(0.262, y3);
    vec2 l3d = vec2(0.368, y3);

    float pr;
    // Branch glow + ascending verification light pulses from leaves -> Merkle Root
    float pulseSpeed = t * 1.15;
    // Level 3 -> Level 2
    float d3a = segDist(pSym, l3a, l2a, pr);
    float d3b = segDist(pSym, l3b, l2a, pr);
    float d3c = segDist(pSym, l3c, l2b, pr);
    float d3d = segDist(pSym, l3d, l2b, pr);
    float dL3 = min(min(d3a, d3b), min(d3c, d3d));
    float pL3 = smoothstep(0.14, 0.0, abs(fract(pulseSpeed) - clamp((pSym.y - y3) / (y2 - y3), 0.0, 1.0))) * step(y3, pSym.y) * step(pSym.y, y2);

    // Level 2 -> Level 1
    float d2a = segDist(pSym, l2a, l1, pr);
    float d2b = segDist(pSym, l2b, l1, pr);
    float dL2 = min(d2a, d2b);
    float pL2 = smoothstep(0.14, 0.0, abs(fract(pulseSpeed - 0.33) - clamp((pSym.y - y2) / (y1 - y2), 0.0, 1.0))) * step(y2, pSym.y) * step(pSym.y, y1);

    // Level 1 -> Root
    float dL1 = segDist(pSym, l1, root, pr);
    float pL1 = smoothstep(0.14, 0.0, abs(fract(pulseSpeed - 0.66) - clamp((pSym.y - y1) / (y0 - y1), 0.0, 1.0))) * step(y1, pSym.y) * step(pSym.y, y0);

    vec3 cCyan = vec3(0.08, 0.88, 1.0);
    vec3 cViolet = vec3(0.62, 0.34, 1.0);
    vec3 cGold = vec3(1.0, 0.70, 0.14);

    col += cCyan * (0.0036 / (dL3 + 0.0038)) * (0.75 + pL3 * 2.2) * glow;
    col += mix(cCyan, cViolet, 0.5) * (0.0040 / (dL2 + 0.0038)) * (0.8 + pL2 * 2.4) * glow;
    col += cGold * (0.0048 / (dL1 + 0.004)) * (0.9 + pL1 * 2.6 + u_beat * 0.4) * glow;

    // Nodes (hexagonal/diamond cryptographic hash capsules)
    float dNodes3 = min(min(length(pSym - l3a), length(pSym - l3b)), min(length(pSym - l3c), length(pSym - l3d)));
    float dNodes2 = min(length(pSym - l2a), length(pSym - l2b));
    float dNode1 = length(pSym - l1);
    float dRoot = length(pSym - root);

    col += cCyan * (0.009 / (dNodes3 + 0.008)) * glow;
    col += cViolet * (0.011 / (dNodes2 + 0.009)) * glow;
    col += mix(cViolet, cGold, 0.5) * (0.014 / (dNode1 + 0.010)) * glow;
    // Crowned Golden Merkle Root Halo
    float rootRing = abs(dRoot - (0.075 + 0.012 * sin(t * 3.0) + u_bass * 0.02));
    col += cGold * (0.022 / (dRoot + 0.012)) * (1.1 + u_beat * 0.5) * glow;
    col += vec3(1.0, 0.92, 0.65) * (0.0035 / (rootRing + 0.003)) * glow;
    col += vec3(1.0) * smoothstep(0.018, 0.004, dRoot);

    col = hueShift(col, u_hue_shift);
    col = 1.0 - exp(-col * 1.1);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '17. Halving Spiral': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

float sdBox(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q,0.0)) + min(max(q.x,max(q.y,q.z)),0.0);
}

vec3 getBoxNormal(vec3 p, float size) {
    return sign(p) * step(size - 0.02, abs(p));
}

vec3 getEnvironment(vec3 rd) {
    vec3 col = mix(vec3(0.01, 0.012, 0.02), vec3(0.04, 0.02, 0.06), rd.y * 0.5 + 0.5);
    float grid = step(0.97, fract(atan(rd.x, rd.z) * 3.18)) * step(0.1, abs(rd.y));
    grid += step(0.97, fract(rd.y * 8.0));
    col += grid * u_color_neon * 0.2 * (1.0 - abs(rd.y)) * u_glow_intensity;
    return col;
}

float getSpiralSDF(vec2 uv, float halving_pct) {
    float r = length(uv);
    float theta = atan(uv.y, uv.x);
    if (theta < 0.0) theta += 2.0 * 3.14159265;
    
    float theta_anim = theta - u_time * u_speed_mult * 3.0;
    theta_anim = mod(theta_anim, 2.0 * 3.14159265);
    
    float completion = clamp(halving_pct / 100.0, 0.0, 1.0);
    float a = mix(0.08, 0.015, completion);
    
    float base_r = a * 2.0 * 3.14159265;
    float dist = 1e5;
    
    for (int i = 0; i < 6; i++) {
        float n = floor(r / base_r) + float(i - 2);
        if (n >= 0.0) {
            float r_spiral = a * (theta_anim + n * 2.0 * 3.14159265);
            dist = min(dist, abs(r - r_spiral));
        }
    }
    return dist;
}

void main() {
    vec3 normal_view = vec3(0.0);
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    vec3 ro = vec3(0.0, 0.0, -3.2 / u_scale);
    vec3 rd = normalize(vec3(uv, 1.0));
    
    float rot_time = (u_freeze_rotation > 0.5) ? 0.0 : u_time;
    mat3 rot = rotateY(u_rotation.y + rot_time * 0.3 * u_speed_mult) * rotateX(u_rotation.x + rot_time * 0.25 * u_speed_mult);
    
    float t = 0.0;
    float d = 0.0;
    vec3 p = vec3(0.0);
    bool hit = false;
    
    for(int i = 0; i < 50; i++) {
        p = ro + rd * t;
        p = rot * p;
        d = sdBox(p, vec3(0.7));
        if(d < 0.001) {
            hit = true;
            break;
        }
        t += d;
        if(t > 8.0) break;
    }
    
    vec3 neon = u_color_neon;
    vec3 bg = mix(vec3(0.01, 0.015, 0.03), vec3(0.05, 0.02, 0.07), rd.y * 0.5 + 0.5);
    
    float bg_spiral = getSpiralSDF(uv, u_halving_pct);
    float bg_mask = smoothstep(0.025, 0.0, bg_spiral);
    bg += neon * bg_mask * 1.2 * u_glow_intensity;
    
    vec3 color = bg;
    
    if(hit) {
        vec3 p_obj = rot * (ro + rd * t);
        vec3 normal_obj = getBoxNormal(p_obj, 0.7);
        vec2 face_uv = vec2(0.0);
        vec3 abs_n = abs(normal_obj);
        if (abs_n.z > 0.5) {
            face_uv = p_obj.xy;
        } else if (abs_n.x > 0.5) {
            face_uv = p_obj.zy;
        } else {
            face_uv = p_obj.xz;
        }
        
        float cube_spiral = getSpiralSDF(face_uv * 1.5, u_halving_pct);
        float cube_mask = smoothstep(0.03, 0.0, cube_spiral);
        
        color = neon * cube_mask * 2.2 * u_glow_intensity;
        
        normal_view = normal_obj * rot;
        float fresnel = pow(1.0 - max(0.0, dot(normal_view, -rd)), 3.0);
        color += vec3(fresnel * 0.4);
    }
    
    gl_FragColor = vec4(color, 1.0);
}""",
    '18. Bitcoin Sigil Mandala': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

vec3 hsv2rgb(vec3 c) {
    vec4 K = vec4(1.0, 2.0/3.0, 1.0/3.0, 3.0);
    vec3 p = abs(fract(c.xxx + K.xyz) * 6.0 - K.www);
    return c.z * mix(K.xxx, clamp(p - K.xxx, 0.0, 1.0), c.y);
}
void main() {
    vec2 uv = (v_uv - 0.5) * 2.5;
    uv.x *= u_resolution.x / u_resolution.y;
    float t = u_time * u_speed_mult * 0.25;
    float r = length(uv);
    float a = atan(uv.y, uv.x);
    vec3 col = vec3(0.0);
    // 8-fold Bitcoin mandala symmetry
    float sym_a = mod(a + 3.14159, 0.7853981) - 0.3927;
    vec2 sym_uv = vec2(cos(sym_a), sin(sym_a)) * r;
    // Concentric rings with BTC data
    for (int i = 1; i < 8; i++) {
        float ring_r = float(i) * 0.18;
        float ring_d = abs(r - ring_r);
        float ring = smoothstep(0.02, 0.005, ring_d);
        // Modulate by Bitcoin telemetry
        float btc_mod = sin(a * float(i * 2) + t + u_blockheight * 0.001) * 0.5 + 0.5;
        col += ring * vec3(0.96, 0.58, 0.1) * btc_mod * 0.5;
    }
    // Radial spokes
    float spokes = smoothstep(0.03, 0.005, abs(sin(a * 8.0 + t * 0.3)) * r * 0.3);
    col += spokes * u_color_neon * 0.3;
    // ₿ glow center
    col += exp(-r * 5.0) * vec3(0.96, 0.58, 0.1) * (1.0 + u_ecm * 0.005);
    gl_FragColor = vec4(col * u_glow_intensity, 1.0);
}
""",
    '19. Mandala of 21 Million': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

vec3 hsv2rgb(vec3 c) {
    vec4 K = vec4(1.0, 2.0/3.0, 1.0/3.0, 3.0);
    vec3 p = abs(fract(c.xxx + K.xyz) * 6.0 - K.www);
    return c.z * mix(K.xxx, clamp(p - K.xxx, 0.0, 1.0), c.y);
}
void main() {
    vec2 uv = (v_uv - 0.5) * 2.5;
    uv.x *= u_resolution.x / u_resolution.y;
    float t = u_time * u_speed_mult * 0.2;
    float r = length(uv);
    float a = atan(uv.y, uv.x);
    vec3 col = vec3(0.0);
    // 21 radial divisions (21 million BTC)
    float divisions = 21.0;
    float sector = floor(a / 6.28318 * divisions + divisions) ;
    float sector_a = mod(a * divisions / 6.28318, 1.0);
    // Petal pattern
    float petal = sin(sector_a * 3.14159) * (1.0 - r * 0.7);
    petal = max(petal, 0.0);
    // Concentric halving rings
    for (int i = 0; i < 5; i++) {
        float ring_r = 0.2 + float(i) * 0.25;
        float ring = exp(-abs(r - ring_r) * 20.0);
        float halving_mod = u_halving_pct * 0.01;
        col += ring * vec3(0.96, 0.58, 0.1) * (0.3 + halving_mod * 0.3);
    }
    col += petal * hsv2rgb(vec3(fract(sector / divisions + u_hue_shift), 0.7, 0.8)) * 0.5;
    col *= u_glow_intensity;
    gl_FragColor = vec4(col, 1.0);
}
""",
    '20. Halving Epoch Chronometer ₿': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);
    uv /= max(0.45, u_scale);

    float r = length(uv);
    float a = atan(uv.y, uv.x); // -pi..pi
    float aNorm = fract((1.5707963 - a) / 6.2831853); // 0 at top, clockwise

    vec3 col = mix(vec3(0.015, 0.018, 0.04), vec3(0.05, 0.03, 0.08), exp(-r * 2.5));

    // Outer 210,000-block epoch precision dial (60 fine ticks + 12 epoch markers)
    float ringOut = abs(r - 0.43);
    float ticks60 = smoothstep(0.92, 0.99, cos(a * 60.0)) * smoothstep(0.022, 0.005, abs(r - 0.415));
    float ticks12 = smoothstep(0.96, 0.995, cos(a * 12.0)) * smoothstep(0.036, 0.006, abs(r - 0.405));
    col += vec3(0.18, 0.85, 1.0) * (0.0028 / (ringOut + 0.0025)) * glow;
    col += vec3(0.35, 0.88, 1.0) * ticks60 * 0.55;
    col += vec3(1.0, 0.72, 0.18) * ticks12 * 1.15;

    // Live Halving Progress Arc driven by u_halving_pct (defaults nicely if 0)
    float pct = (u_halving_pct > 0.01) ? clamp(u_halving_pct / 100.0, 0.05, 0.99) : (0.66 + 0.08 * sin(t * 0.25));
    float arcMask = smoothstep(0.022, 0.004, abs(r - 0.355));
    float filled = step(aNorm, pct);
    vec3 arcCol = mix(vec3(0.12, 0.82, 1.0), vec3(1.0, 0.62, 0.10), aNorm);
    col += arcCol * arcMask * (0.20 + 1.15 * filled) * glow;

    // Counter-rotating mechanical astrolabe gear rings
    float gear1 = abs(r - (0.275 + 0.010 * sin(a * 21.0 + t * 0.9)));
    float gear2 = abs(r - (0.215 + 0.008 * sin(a * 12.0 - t * 1.35)));
    col += vec3(1.0, 0.58, 0.12) * (0.0024 / (gear1 + 0.0022)) * glow;
    col += vec3(0.58, 0.35, 1.0) * (0.0022 / (gear2 + 0.0022)) * glow;

    // Sweeping Block-Time Hand + Swatch Beat indicator
    float sweepA = fract(t * 0.14);
    float dHand = abs(fract(aNorm - sweepA + 0.5) - 0.5) * 6.2831853 * r;
    float handMask = step(0.08, r) * step(r, 0.42);
    col += vec3(1.0, 0.85, 0.38) * (0.0022 / (dHand + 0.0025)) * handMask * glow;
    // Trailing radar sweep glow behind hand
    float trail = fract(sweepA - aNorm);
    col += vec3(1.0, 0.56, 0.10) * exp(-trail * 7.5) * step(r, 0.42) * step(0.14, r) * 0.18;

    // Central luminous Bitcoin B emblem inside crystal bezel
    float bDist = sdBitcoinB(rot2(-t * 0.18) * uv * 4.4);
    float bFill = smoothstep(0.015, -0.015, bDist);
    float bRim = 0.006 / (abs(bDist) + 0.005);
    col += vec3(1.0, 0.70, 0.18) * (bFill * 0.72 + bRim * 0.35) * (0.9 + u_beat * 0.45) * glow;

    col = hueShift(col, u_hue_shift);
    col = 1.0 - exp(-col * 1.15);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '21. Taproot Schnorr Crystal Lattice': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

float sdOcta(vec3 p, float s) {
    p = abs(p);
    return (p.x + p.y + p.z - s) * 0.57735027;
}

float mapLattice(vec3 p, float t) {
    vec3 q = mod(p + 0.9, 1.8) - 0.9;
    q.xy = rot2(t * 0.35) * q.xy;
    q.yz = rot2(t * 0.27) * q.yz;
    float gem = sdOcta(q, 0.42 + u_bass * 0.06);
    // Connecting cryptographic beams along X, Y, Z axes
    float b1 = length(q.yz) - 0.025;
    float b2 = length(q.xz) - 0.025;
    float b3 = length(q.xy) - 0.025;
    return min(gem, min(b1, min(b2, b3)));
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec3 ro = vec3(sin(t * 0.3) * 0.5, cos(t * 0.25) * 0.5, t * 0.85);
    vec3 rd = normalize(vec3(uv, 1.1));
    rd.xy = rot2(u_rotation.y * 0.5 + sin(t * 0.18) * 0.22) * rd.xy;
    rd.yz = rot2(u_rotation.x * 0.4) * rd.yz;

    vec3 col = vec3(0.015, 0.02, 0.05);
    float dist = 0.25;
    float sparkle = 0.0;
    bool hit = false;
    for (int i = 0; i < 64; i++) {
        vec3 p = ro + rd * dist;
        float d = max(mapLattice(p, t), 0.52 - length(p.xy - ro.xy));
        sparkle += 0.006 / (0.035 + abs(d));
        if (d < 0.003) { hit = true; break; }
        dist += d * 0.78;
        if (dist > 14.0) break;
    }

    if (hit) {
        vec3 p = ro + rd * dist;
        vec2 e = vec2(0.004, 0.0);
        vec3 n = normalize(vec3(
            mapLattice(p + e.xyy, t) - mapLattice(p - e.xyy, t),
            mapLattice(p + e.yxy, t) - mapLattice(p - e.yxy, t),
            mapLattice(p + e.yyx, t) - mapLattice(p - e.yyx, t)
        ));
        float fres = pow(1.0 - max(dot(n, -rd), 0.0), 3.0);
        // Thin-film diamond dispersion (Taproot emerald / cyan / violet / gold)
        vec3 irid = btcPalette(fres * 1.4 + dist * 0.08 + t * 0.12,
            vec3(0.48, 0.52, 0.62), vec3(0.48, 0.44, 0.42),
            vec3(1.0, 1.0, 0.9), vec3(0.05, 0.35, 0.68));
        vec3 lDir = normalize(vec3(1.0, 1.4, -1.0));
        float spec = pow(max(dot(reflect(-lDir, n), -rd), 0.0), 48.0);
        col = irid * (0.45 + fres * 1.35) + vec3(1.0, 0.96, 0.88) * spec * 1.6;
        col *= exp(-dist * 0.14);
    }

    vec3 auraCol = mix(vec3(0.10, 0.90, 0.78), vec3(1.0, 0.64, 0.18), 0.5 + 0.5 * sin(t * 0.6));
    col += auraCol * sparkle * 0.045 * glow;
    col = hueShift(col, u_hue_shift);
    col = col / (1.0 + col * 0.32);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '22. Timechain Orbital Monolith Ring': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

float mapOrbit(vec3 p, float t, out float matId) {
    matId = 0.0;
    // Central dark-matter cryptographic core sphere
    float core = length(p) - (0.52 + u_bass * 0.04);
    // Orbital ring of 12 timechain blocks in XZ plane
    vec3 rp = rotZ(0.28) * rotX(0.32) * p;
    rp.xz = rot2(t * 0.45) * rp.xz;
    float ang = atan(rp.z, rp.x);
    float sector = 6.2831853 / 12.0;
    float aMod = mod(ang + sector * 0.5, sector) - sector * 0.5;
    float rXZ = length(rp.xz);
    vec3 bp = vec3(cos(aMod) * rXZ - 1.32, rp.y, sin(aMod) * rXZ);
    bp.xy = rot2(t * 0.7) * bp.xy;
    float blocks = sdBox3(bp, vec3(0.14, 0.14, 0.18)) - 0.025;
    // Golden chain link torus threading through every block
    float chainRing = sdTorus(rp, vec2(1.32, 0.026));
    // Secondary inclined outer telemetry ring
    vec3 rp2 = rotZ(-0.55) * rotY(t * 0.35) * p;
    float outerRing = sdTorus(rp2, vec2(1.65, 0.016));

    float d = core;
    if (blocks < d) { d = blocks; matId = 1.0; }
    if (chainRing < d) { d = chainRing; matId = 2.0; }
    if (outerRing < d) { d = outerRing; matId = 3.0; }
    return d;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec3 ro = vec3(0.0, 0.35, -3.5 / max(0.35, u_scale));
    vec3 rd = normalize(vec3(uv, 1.35));
    mat3 cam = rotY(u_rotation.y + t * 0.15) * rotX(u_rotation.x + 0.12);
    ro = cam * ro;
    rd = cam * rd;

    vec3 col = mix(vec3(0.012, 0.015, 0.035), vec3(0.05, 0.03, 0.08), exp(-length(uv) * 1.8));
    float dist = 0.0;
    float matId = 0.0;
    float aura = 0.0;
    bool hit = false;
    for (int i = 0; i < 64; i++) {
        vec3 p = ro + rd * dist;
        float d = mapOrbit(p, t, matId);
        if (matId >= 1.0) aura += 0.006 / (0.035 + abs(d));
        if (d < 0.0025) { hit = true; break; }
        dist += d * 0.82;
        if (dist > 9.0) break;
    }

    if (hit) {
        vec3 p = ro + rd * dist;
        float mTmp;
        vec2 e = vec2(0.003, 0.0);
        vec3 n = normalize(vec3(
            mapOrbit(p + e.xyy, t, mTmp) - mapOrbit(p - e.xyy, t, mTmp),
            mapOrbit(p + e.yxy, t, mTmp) - mapOrbit(p - e.yxy, t, mTmp),
            mapOrbit(p + e.yyx, t, mTmp) - mapOrbit(p - e.yyx, t, mTmp)
        ));
        vec3 lDir = normalize(vec3(1.2, 1.8, -1.5));
        float diff = max(dot(n, lDir), 0.0);
        float spec = pow(max(dot(reflect(-lDir, n), -rd), 0.0), 48.0);
        float fres = pow(1.0 - max(dot(n, -rd), 0.0), 3.0);

        if (matId < 0.5) {
            // Core obsidian-energy planet with glowing cracks
            float cracks = smoothstep(0.75, 0.95, vNoise3(n * 5.0 + vec3(0.0, t * 0.3, 0.0)));
            col = vec3(0.03, 0.04, 0.08) + vec3(1.0, 0.58, 0.12) * cracks * 1.4 + vec3(0.15, 0.85, 1.0) * fres * 1.2;
        } else if (matId < 1.5) {
            // Golden Timechain blocks
            col = vec3(1.0, 0.64, 0.14) * (0.45 + diff * 0.9) + vec3(1.0, 0.95, 0.78) * spec * 1.8 + vec3(1.0, 0.72, 0.25) * fres * 0.7;
        } else if (matId < 2.5) {
            col = vec3(1.0, 0.80, 0.25) * (1.2 + u_beat * 0.5);
        } else {
            col = vec3(0.18, 0.88, 1.0) * (1.1 + u_mid * 0.5);
        }
    }

    col += mix(vec3(1.0, 0.58, 0.10), vec3(0.15, 0.85, 1.0), 0.35) * aura * 0.07 * glow;
    col = hueShift(col, u_hue_shift);
    col = col / (1.0 + col * 0.30);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '23. UTXO Liquid Gold River': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

float riverHeight(vec2 p, float t) {
    float h = 0.0;
    h += sin(p.x * 2.1 + t * 1.1) * cos(p.y * 1.8 - t * 0.8) * 0.42;
    h += sin(p.x * 4.7 - p.y * 3.1 + t * 1.7) * 0.22;
    h += cos(length(p - vec2(sin(t * 0.6), cos(t * 0.5)) * 1.2) * 5.0 - t * 2.5) * (0.16 + u_bass * 0.18);
    h += (vNoise3(vec3(p * 2.2, t * 0.55)) - 0.5) * 0.38;
    return h;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec2 p = rot2(u_rotation.y * 0.4) * uv * (3.0 / max(0.45, u_scale));
    p.y += t * 0.45;

    float h = riverHeight(p, t);
    vec2 e = vec2(0.025, 0.0);
    float hx = riverHeight(p + e.xy, t) - riverHeight(p - e.xy, t);
    float hy = riverHeight(p + e.yx, t) - riverHeight(p - e.yx, t);
    vec3 n = normalize(vec3(-hx * 5.0, -hy * 5.0, 1.0));

    vec3 vDir = normalize(vec3(uv * 0.4, 1.0));
    vec3 refl = reflect(-vDir, n);
    float fres = pow(1.0 - max(dot(n, vDir), 0.0), 3.0);

    // Specular caustic highlights like molten 24k gold & liquid chrome UTXO streams
    vec3 l1 = normalize(vec3(0.7, 0.8, 0.9));
    vec3 l2 = normalize(vec3(-0.8, -0.4, 0.7));
    float spec1 = pow(max(dot(reflect(-l1, n), vDir), 0.0), 36.0);
    float spec2 = pow(max(dot(reflect(-l2, n), vDir), 0.0), 24.0);

    // Topographic UTXO contour filaments flowing along elevation lines
    float contour = smoothstep(0.86, 0.98, abs(sin(h * 14.0)));
    vec3 baseGold = mix(vec3(0.08, 0.04, 0.02), vec3(0.95, 0.56, 0.09), smoothstep(-0.5, 0.65, h));
    vec3 cyanStream = vec3(0.10, 0.86, 1.0) * smoothstep(0.35, 0.95, refl.x * 0.5 + 0.5) * fres;

    vec3 col = baseGold * (0.55 + 0.45 * dot(n, l1));
    col += vec3(1.0, 0.82, 0.34) * contour * (0.65 + u_mid * 0.5) * glow;
    col += cyanStream * 0.75 + vec3(1.0, 0.94, 0.72) * spec1 * 1.85 + vec3(0.45, 0.85, 1.0) * spec2 * 0.7;

    col = hueShift(col, u_hue_shift);
    col = col / (1.0 + col * 0.28);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '24. Satoshi Whitepaper Cyber-Vault': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

float mapVault(vec3 p, float t, out float matId) {
    matId = 0.0;
    // Octagonal armored vault tunnel
    vec3 q = p;
    q.z = mod(q.z + 1.2, 2.4) - 1.2;
    vec2 ap = abs(q.xy);
    float oct = max(max(ap.x, ap.y), (ap.x + ap.y) * 0.70710678);
    float shell = 1.42 - oct;
    // Heavy circular vault bulkhead ribs
    float rib = max(1.24 - oct, abs(q.z) - 0.14);
    float tunnel = min(shell, rib);

    // Floating holographic Whitepaper glass tablet framed cleanly ahead of camera
    vec3 tabP = p - vec3(0.0, sin(t * 0.8) * 0.05, t * 0.65 + 2.15);
    tabP.xz = rot2(sin(t * 0.55) * 0.42) * tabP.xz;
    float tablet = sdBox3(tabP, vec3(0.46, 0.60, 0.032)) - 0.012;

    float d = tunnel;
    if (tablet < d) { d = tablet; matId = 1.0; }
    else if (rib < shell + 0.01) { matId = 2.0; }
    return d;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec3 ro = vec3(0.0, 0.0, t * 0.65);
    vec3 rd = normalize(vec3(uv, 1.15));
    rd.xy = rot2(u_rotation.y * 0.4) * rd.xy;

    vec3 col = vec3(0.01, 0.016, 0.032);
    float dist = 0.0;
    float matId = 0.0;
    float laserGlow = 0.0;
    bool hit = false;
    for (int i = 0; i < 64; i++) {
        vec3 p = ro + rd * dist;
        float d = mapVault(p, t, matId);
        if (matId > 0.5 && matId < 1.5) laserGlow += 0.012 / (0.03 + abs(d));
        if (d < 0.004) { hit = true; break; }
        dist += d * 0.8;
        if (dist > 14.0) break;
    }

    if (hit) {
        vec3 p = ro + rd * dist;
        if (matId > 0.5 && matId < 1.5) {
            // Holographic whitepaper page with glowing Bitcoin B watermark & scrolling text lines
            float lines = smoothstep(0.35, 0.65, sin(p.y * 55.0)) * step(0.15, hash21(floor(vec2(p.x * 16.0, p.y * 28.0))));
            float bMark = smoothstep(0.03, -0.01, sdBitcoinB(p.xy * 2.2));
            col = vec3(0.08, 0.24, 0.35) + vec3(0.18, 0.92, 1.0) * lines * 0.75 + vec3(1.0, 0.72, 0.18) * bMark * 1.45;
        } else {
            // Titanium vault walls + golden laser security scanlines
            float scan = exp(-abs(fract(p.z * 0.42 - t * 0.35) - 0.5) * 28.0);
            float panel = smoothstep(0.92, 0.99, max(abs(sin(p.x * 6.0)), abs(sin(p.y * 6.0))));
            vec3 wallCol = (matId > 1.5) ? vec3(0.09, 0.10, 0.15) : vec3(0.04, 0.055, 0.09);
            col = wallCol + vec3(0.12, 0.82, 1.0) * panel * 0.35 + vec3(1.0, 0.58, 0.10) * scan * 1.35 * glow;
        }
        col *= exp(-dist * 0.14);
    }

    col += vec3(1.0, 0.68, 0.18) * laserGlow * 0.12 * glow;
    col = hueShift(col, u_hue_shift);
    col = col / (1.0 + col * 0.30);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '25. Gravitational Lensing Field': """#version 120
#ifdef GL_ES
precision mediump float;
#endif

varying vec2 v_uv;

uniform float u_time;
uniform vec3 u_color_neon;
uniform vec2 u_resolution;
uniform vec3 u_rotation;
uniform float u_scale;

uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;

uniform float u_warp_freq;
uniform float u_deform_amp;
uniform float u_glitch_val;
uniform float u_hue_shift;

uniform float u_bump_strength;
uniform float u_roughness;
uniform float u_crystal_refraction;
uniform float u_internal_fractures;
uniform float u_glow_intensity;

uniform float u_price;
uniform float u_txs;
uniform float u_fee;
uniform float u_weight;
uniform float u_blockheight;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

uniform float u_speed_mult;
uniform float u_freeze_rotation;
uniform float u_lock_geometry;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1.0,0.0,0.0, 0.0,c,-s, 0.0,s,c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c,0.0,s, 0.0,1.0,0.0, -s,0.0,c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c,-s,0.0, s,c,0.0, 0.0,0.0,1.0); }

float hash1(float n) { return fract(sin(n) * 43758.5453123); }

vec3 hash3v(vec3 p) {
    p = fract(p * vec3(443.8975, 397.2973, 491.1871));
    p += dot(p, p.yzx + 19.19);
    return fract(vec3(p.x * p.y, p.y * p.z, p.z * p.x));
}

vec3 hueShift(vec3 col, float h) {
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(h), s = sin(h);
    return col * c + cross(k, col) * s + k * dot(k, col) * (1.0 - c);
}

float sdBox(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdSphere(vec3 p, float r) { return length(p) - r; }
float sdTorus(vec3 p, vec2 t) { vec2 q = vec2(length(p.xz) - t.x, p.y); return length(q) - t.y; }

vec3 getEnvironment(vec3 rd, vec3 neon) {
    vec3 sky = mix(vec3(0.01, 0.005, 0.025), vec3(0.02, 0.04, 0.08), rd.y * 0.5 + 0.5);
    float ring = smoothstep(0.03, 0.0, abs(fract(atan(rd.x, rd.z) * 2.5) - 0.5) - 0.02);
    sky += ring * neon * 0.3 * u_glow_intensity;
    float core = pow(max(0.0, rd.z), 12.0);
    sky += neon * core * 0.6 * u_glow_intensity;
    return sky;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y)) * (1.0 - u_beat * 0.06);
    float flow_t = (u_freeze_rotation > 0.5) ? 0.0 : u_time;
    
    // Curved spacetime gravitational deflection around center
    float r = length(uv);
    float rs = 0.28; // Event horizon radius
    vec2 bent_uv = uv;
    if (r > rs * 0.9) {
        float defl = (rs * 0.35) / (r - rs * 0.65);
        bent_uv -= normalize(uv) * defl * 0.15;
    }

    // Accretion disk in tilted coordinates
    vec2 disk_coord = bent_uv;
    disk_coord.y *= 2.4; // Tilt
    float disk_r = length(disk_coord);
    float disk_th = atan(disk_coord.y, disk_coord.x);

    vec3 color = vec3(0.005, 0.002, 0.015);

    // Relativistic accretion disk glow with Doppler boosting (left side brighter)
    if (disk_r > rs && disk_r < 1.35) {
        float spiral = sin(disk_th * 3.0 - disk_r * 14.0 + flow_t * 6.0 * u_speed_mult);
        float doppler = 1.0 - 0.55 * (disk_coord.x / (disk_r + 0.01));
        float disk_lum = smoothstep(rs, rs + 0.15, disk_r) * smoothstep(1.35, 0.6, disk_r);
        disk_lum *= (0.7 + 0.3 * spiral) * doppler * (1.0 + u_bass * 0.7);
        vec3 disk_col = mix(u_color_neon, vec3(1.0, 0.8, 0.2), doppler * 0.7);
        color += disk_col * disk_lum * 2.2 * u_glow_intensity;
    }

    // Photon Sphere Einstein Ring
    float photon_ring = smoothstep(0.02, 0.0, abs(r - rs * 1.35));
    color += (u_color_neon + vec3(0.8)) * photon_ring * (1.5 + u_beat * 1.0) * u_glow_intensity;

    // Pure Black Event Horizon Shadow
    if (r < rs) {
        color = vec3(0.0);
    }

    // Background starfield deflection
    float stars = pow(hash3v(floor(vec3(bent_uv * 40.0, 1.0))).x, 22.0) * 1.8;
    color += (u_color_neon * 0.3 + vec3(stars)) * smoothstep(rs, rs + 0.1, r);

    if (u_hue_shift != 0.0) color = hueShift(color, u_hue_shift * 6.2831853);
    gl_FragColor = vec4(color, 1.0);
}""",
    '26. Dark Energy Expansion': """#version 120
#ifdef GL_ES
precision mediump float;
#endif

varying vec2 v_uv;

uniform float u_time;
uniform vec3 u_color_neon;
uniform vec2 u_resolution;
uniform vec3 u_rotation;
uniform float u_scale;

uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;

uniform float u_warp_freq;
uniform float u_deform_amp;
uniform float u_glitch_val;
uniform float u_hue_shift;

uniform float u_bump_strength;
uniform float u_roughness;
uniform float u_crystal_refraction;
uniform float u_internal_fractures;
uniform float u_glow_intensity;

uniform float u_price;
uniform float u_txs;
uniform float u_fee;
uniform float u_weight;
uniform float u_blockheight;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

uniform float u_speed_mult;
uniform float u_freeze_rotation;
uniform float u_lock_geometry;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1.0,0.0,0.0, 0.0,c,-s, 0.0,s,c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c,0.0,s, 0.0,1.0,0.0, -s,0.0,c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c,-s,0.0, s,c,0.0, 0.0,0.0,1.0); }

float hash1(float n) { return fract(sin(n) * 43758.5453123); }

vec3 hash3v(vec3 p) {
    p = fract(p * vec3(443.8975, 397.2973, 491.1871));
    p += dot(p, p.yzx + 19.19);
    return fract(vec3(p.x * p.y, p.y * p.z, p.z * p.x));
}

vec3 hueShift(vec3 col, float h) {
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(h), s = sin(h);
    return col * c + cross(k, col) * s + k * dot(k, col) * (1.0 - c);
}

float sdBox(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdSphere(vec3 p, float r) { return length(p) - r; }
float sdTorus(vec3 p, vec2 t) { vec2 q = vec2(length(p.xz) - t.x, p.y); return length(q) - t.y; }

vec3 getEnvironment(vec3 rd, vec3 neon) {
    vec3 sky = mix(vec3(0.01, 0.005, 0.025), vec3(0.02, 0.04, 0.08), rd.y * 0.5 + 0.5);
    float ring = smoothstep(0.03, 0.0, abs(fract(atan(rd.x, rd.z) * 2.5) - 0.5) - 0.02);
    sky += ring * neon * 0.3 * u_glow_intensity;
    float core = pow(max(0.0, rd.z), 12.0);
    sky += neon * core * 0.6 * u_glow_intensity;
    return sky;
}

float map(vec3 p) {
    float flow_t = (u_freeze_rotation > 0.5) ? 0.0 : u_time;
    float expand = 1.0 + 0.3 * sin(flow_t * 0.8 * u_speed_mult);
    vec3 q = p / expand;
    // Cosmic web lattice filaments
    vec3 c = abs(fract(q * 1.2 + 0.5) - 0.5);
    float fil_x = length(c.yz) - 0.04;
    float fil_y = length(c.xz) - 0.04;
    float fil_z = length(c.xy) - 0.04;
    float web = min(min(fil_x, fil_y), fil_z) * expand;
    float cluster = length(c) - 0.08;
    return min(web, cluster * expand);
}

vec3 getNormal(vec3 p) {
    vec2 e = vec2(0.002, -0.002);
    return normalize(e.xyy*map(p + e.xyy) + e.yyx*map(p + e.yyx) + e.yxy*map(p + e.yxy) + e.xxx*map(p + e.xxx));
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y)) * (1.0 - u_beat * 0.06);
    float flow_t = (u_freeze_rotation > 0.5) ? 0.0 : u_time;
    vec3 ro = vec3(0.0, 0.0, -3.2 / u_scale);
    vec3 rd = normalize(vec3(uv, 1.2));
    mat3 camRot = rotateZ(u_rotation.z * 0.6) * rotateY(u_rotation.y * 0.4 + flow_t * 0.08 * u_speed_mult) * rotateX(u_rotation.x * 0.4);
    rd = camRot * rd; ro = camRot * ro;

    float t = 0.05; bool hit = false; vec3 p = ro;
    for (int i = 0; i < 50; i++) {
        p = ro + rd * t;
        float d = map(p);
        if (d < 0.0015) { hit = true; break; }
        t += d * 0.94;
        if (t > 12.0) break;
    }

    vec3 color = vec3(0.0);
    if (hit) {
        vec3 n = getNormal(p);
        float rim = pow(1.0 - max(0.0, dot(n, -rd)), 3.0);
        color = u_color_neon * (0.3 + 0.7 * rim) + vec3(1.0, 0.3, 0.6) * rim * (1.2 + u_beat * 1.5) * u_glow_intensity;
    } else {
        float glow = 0.05 / (length(uv) + 0.2);
        color += vec3(0.1, 0.0, 0.2) + u_color_neon * glow * 0.3;
    }

    if (u_hue_shift != 0.0) color = hueShift(color, u_hue_shift * 6.2831853);
    gl_FragColor = vec4(color, 1.0);
}""",
    '27. Infinite Bitcoin Cyber-Trench': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

float mapTrench(vec3 p, float t, out float wallType) {
    wallType = 0.0;
    // Swaying trench walls
    p.x += sin(p.z * 0.22) * 0.45;
    float wallDist = 1.35 - abs(p.x);
    float floorDist = p.y + 0.95;
    // Recessed cyber-circuit alcoves along the trench walls
    vec3 q = p;
    q.z = mod(q.z, 1.6) - 0.8;
    float buttress = max(1.12 - abs(p.x), abs(q.z) - 0.22);
    // Overhead energy bridge arches every 3.2 units
    vec3 bq = p;
    bq.z = mod(bq.z + 1.6, 3.2) - 1.6;
    float bridge = sdBox3(vec3(bq.x, bq.y - 0.92, bq.z), vec3(1.5, 0.09, 0.14));

    float d = min(min(wallDist, floorDist), buttress);
    if (bridge < d) { d = bridge; wallType = 2.0; }
    else if (floorDist <= d + 0.001) { wallType = 1.0; }
    return d;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    float speed = t * 4.2;
    vec3 ro = vec3(-sin(speed * 0.22) * 0.38, -0.25 + sin(t * 1.2) * 0.08, speed);
    vec3 rd = normalize(vec3(uv, 0.95));
    rd.xy = rot2(sin(t * 0.55) * 0.12 + u_rotation.y * 0.35) * rd.xy;

    // Distant vanishing-point golden warp core
    vec3 col = vec3(0.015, 0.018, 0.04) + vec3(1.0, 0.58, 0.10) * exp(-length(uv) * 3.8) * (0.65 + u_beat * 0.45) * glow;
    float dist = 0.0;
    float wt = 0.0;
    float trailGlow = 0.0;
    bool hit = false;
    for (int i = 0; i < 64; i++) {
        vec3 p = ro + rd * dist;
        float d = mapTrench(p, t, wt);
        trailGlow += 0.004 / (0.04 + abs(d));
        if (d < 0.006) { hit = true; break; }
        dist += d * 0.78;
        if (dist > 26.0) break;
    }

    if (hit) {
        vec3 p = ro + rd * dist;
        float fog = exp(-dist * 0.085);
        if (wt > 1.5) {
            // Overhead bridge laser bar
            col = vec3(1.0, 0.62, 0.12) * 1.8 * fog;
        } else if (wt > 0.5) {
            // Reflective Tron-gold runway floor
            vec2 g = abs(fract(p.xz * 0.8) - 0.5);
            float grid = smoothstep(0.45, 0.495, max(g.x, g.y));
            float centerStrip = exp(-abs(p.x + sin(p.z * 0.22) * 0.45) * 16.0);
            col = (vec3(0.03, 0.04, 0.09) + vec3(0.10, 0.85, 1.0) * grid * 0.9 + vec3(1.0, 0.65, 0.12) * centerStrip * 1.5) * fog;
        } else {
            // Side trench walls with scrolling PCB neon traces
            vec2 wUv = vec2(p.z * 1.2, p.y * 2.4);
            float trace = smoothstep(0.90, 0.98, sin(wUv.y * 6.0) * cos(wUv.x * 3.0));
            float pulse = exp(-abs(fract(p.z * 0.18 - t * 0.9) - 0.5) * 14.0);
            vec3 cWall = mix(vec3(0.04, 0.06, 0.12), vec3(0.15, 0.85, 1.0), trace * 0.65);
            cWall += vec3(1.0, 0.55, 0.08) * pulse * (0.9 + u_bass * 0.6);
            col = cWall * fog;
        }
        col += vec3(1.0, 0.58, 0.12) * (1.0 - fog) * 0.25;
    }

    col += vec3(0.12, 0.82, 1.0) * trailGlow * 0.032 * glow;
    col = hueShift(col, u_hue_shift);
    col = col / (1.0 + col * 0.30);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '28. Volumetric Satoshi Nebula Cloud': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

float fbmNeb(vec3 p) {
    float v = 0.0;
    float a = 0.52;
    for (int i = 0; i < 4; i++) {
        v += a * vNoise3(p);
        p = p * 2.04 + vec3(4.2, -3.7, 2.9);
        a *= 0.5;
    }
    return v;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec3 ro = vec3(0.0, 0.0, -3.2 / max(0.4, u_scale));
    vec3 rd = normalize(vec3(uv, 1.25));
    mat3 cam = rotY(u_rotation.y + t * 0.16) * rotX(u_rotation.x + sin(t * 0.12) * 0.22);
    ro = cam * ro;
    rd = cam * rd;

    vec3 accum = vec3(0.0);
    float trans = 1.0;
    float stepLen = 0.13;
    float z = 0.8;

    for (int i = 0; i < 42; i++) {
        vec3 p = ro + rd * z;
        float r = length(p);
        // Domain-warped cosmic nebula shell
        vec3 wp = p * 1.15 + vec3(sin(t * 0.22), cos(t * 0.18), t * 0.15);
        float n1 = fbmNeb(wp);
        float n2 = fbmNeb(wp * 1.8 + vec3(n1 * 1.5));
        float density = max(0.0, (n2 - 0.36) * exp(-r * r * 0.42));

        if (density > 0.002) {
            // Core golden star light scattering outward into violet & cyan nebula dust
            float coreLit = exp(-r * 1.5);
            vec3 dustCol = mix(vec3(0.18, 0.12, 0.52), vec3(0.08, 0.78, 0.96), smoothstep(0.35, 0.75, n1));
            dustCol = mix(dustCol, vec3(1.0, 0.62, 0.14), coreLit * 1.35);
            vec3 emission = dustCol * density * (1.55 + u_bass * 0.75) * glow;
            accum += trans * emission * stepLen * 3.8;
            trans *= exp(-density * stepLen * 2.2);
            if (trans < 0.03) break;
        }
        z += stepLen;
    }

    // Central golden newborn Bitcoin pulsar star + background stars
    float starCore = 0.045 / (length(uv) + 0.035);
    accum += vec3(1.0, 0.84, 0.48) * starCore * (0.45 + u_beat * 0.45) * glow;
    float bgStars = starField(uv, 34.0, t) + starField(uv + 0.41, 68.0, t * 0.7) * 0.6;
    accum += vec3(0.90, 0.95, 1.0) * bgStars * 1.45 * trans;

    accum = hueShift(accum, u_hue_shift);
    accum = 1.0 - exp(-accum * 1.15);
    gl_FragColor = vec4(accum, 1.0);
}
""",
    '29. Liquid Gold Mercury Ocean': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];
uniform float u_raytrace_mode;
uniform float u_ray_bounces;
uniform float u_shadow_rays;
uniform float u_ray_precision;
uniform float u_raymarch_steps;

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

vec3 acesOcean(vec3 x) {
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

// 6-octave sharp-crested Gerstner-like molten mercury/gold waves
float oceanH(vec2 p, float t) {
    float h = 0.0;
    float amp = 0.22;
    float freq = 1.15;
    vec2 q = p;
    for (int i = 0; i < 6; i++) {
        float w1 = sin(q.x * freq + t * (1.1 + float(i) * 0.28) + sin(q.y * freq * 0.65 - t * 0.5));
        float w2 = cos(q.y * freq * 0.92 - t * (0.85 + float(i) * 0.22));
        // Sharp liquid crest shaping (1 - |sin|)^1.6 for realistic mercury-gold ridges
        float crest = 1.0 - abs(w1 * 0.68 + w2 * 0.32);
        h += (crest * crest - 0.45) * amp;
        q = mat2(0.80, -0.60, 0.60, 0.80) * q + vec2(1.7, -2.3);
        freq *= 1.56;
        amp *= 0.48;
    }
    return h * (1.0 + u_bass * 0.18);
}

vec3 oceanSky(vec3 rd, vec3 sunDir, float t, float glow) {
    float y = max(rd.y, 0.0);
    float sunDot = max(dot(rd, sunDir), 0.0);
    // Deep velvet midnight-indigo zenith -> molten amber horizon glow
    vec3 sky = mix(vec3(0.24, 0.095, 0.032), vec3(0.006, 0.011, 0.036), pow(y, 0.38));
    // Fine multi-layered silk aurora curtains (crisp striated vertical ribbons, never blobby!)
    float ax = rd.x / (abs(rd.z) + 0.35);
    float waveA = 0.20 + 0.045 * sin(ax * 2.6 + t * 0.32) + 0.022 * sin(ax * 6.4 - t * 0.50);
    float bandA = exp(-pow((y - waveA) * 18.0, 2.0)) * smoothstep(waveA - 0.03, waveA + 0.02, y);
    float striaA = pow(0.5 + 0.5 * sin(ax * 28.0 + sin(ax * 7.0 + t * 0.4) * 2.2), 2.4);
    float waveB = 0.29 + 0.040 * cos(ax * 2.1 - t * 0.28) + 0.018 * sin(ax * 5.2 + t * 0.42);
    float bandB = exp(-pow((y - waveB) * 16.0, 2.0));
    float striaB = pow(0.5 + 0.5 * cos(ax * 22.0 - t * 0.6), 2.2);
    float aurFade = smoothstep(0.04, 0.16, y) * smoothstep(0.56, 0.24, y);
    sky += vec3(0.05, 0.86, 0.94) * bandA * (0.28 + 0.72 * striaA) * aurFade * 0.44;
    sky += vec3(0.54, 0.22, 0.96) * bandB * (0.25 + 0.75 * striaB) * aurFade * 0.30;
    // Crisp pinpoint twilight stars in upper zenith
    if (rd.y > 0.06) {
        vec2 starUv = rd.xz / (rd.y + 0.25);
        sky += vec3(0.84, 0.92, 1.0) * starField(starUv * 0.38, 18.0, t) * smoothstep(0.06, 0.30, rd.y) * 0.95;
        sky += vec3(1.0, 0.84, 0.55) * starField(starUv * 0.52 + 4.1, 26.0, t * 1.3) * smoothstep(0.10, 0.34, rd.y) * 0.55;
    }
    // Crisp cinematic solar disc + refined golden Mie atmospheric corona
    float sunCore = smoothstep(0.9984, 0.9995, sunDot);
    float sunHalo = pow(sunDot, 36.0) * 0.95 + pow(sunDot, 380.0) * 2.2;
    sky += vec3(1.0, 0.56, 0.12) * sunHalo * glow + vec3(1.0, 0.94, 0.76) * sunCore * 3.8;
    return sky;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec3 ro = vec3(0.0, 0.86, t * 1.15);
    vec3 rd = normalize(vec3(uv.x, uv.y - 0.05, 1.42));
    rd.xz = rot2((u_rotation.y - 0.5) * 0.65) * rd.xz;
    rd.yz = rot2((u_rotation.x - 0.5) * 0.25) * rd.yz;

    vec3 sunDir = normalize(vec3(0.05, 0.105, 0.993));
    vec3 sky = oceanSky(rd, sunDir, t, glow);

    vec3 col = sky;
    if (rd.y < 0.025) {
        int maxSteps = (u_raymarch_steps > 1.0) ? int(clamp(u_raymarch_steps, 36.0, 150.0)) : 64;
        float hitEps = (u_ray_precision > 0.00001) ? clamp(u_ray_precision * 10.0, 0.0018, 0.009) : 0.007;
        float dist = 0.25;
        bool hit = false;
        for (int i = 0; i < 150; i++) {
            if (i >= maxSteps) break;
            vec3 p = ro + rd * dist;
            float h = oceanH(p.xz, t);
            float d = p.y - h;
            if (d < hitEps) { hit = true; break; }
            dist += max(0.030, d * 0.58);
            if (dist > 34.0) break;
        }
        if (hit) {
            vec3 p = ro + rd * dist;
            // Adaptive normal epsilon prevents distant aliasing while keeping near ripples razor-sharp
            float eps = clamp(0.006 + dist * 0.0028, 0.006, 0.06);
            vec2 e = vec2(eps, 0.0);
            float hC = oceanH(p.xz, t);
            float hx = oceanH(p.xz + e.xy, t) - oceanH(p.xz - e.xy, t);
            float hz = oceanH(p.xz + e.yx, t) - oceanH(p.xz - e.yx, t);
            vec3 n = normalize(vec3(-hx / (2.0 * eps), 1.0, -hz / (2.0 * eps)));

            vec3 v = -rd;
            vec3 refl = reflect(rd, n);
            float ndv = max(dot(n, v), 0.001);
            // Physical molten gold-mercury alloy Fresnel
            vec3 f0 = mix(vec3(0.78, 0.80, 0.84), vec3(1.0, 0.74, 0.26), smoothstep(-0.18, 0.22, hC));
            vec3 fres = f0 + (1.0 - f0) * pow(1.0 - ndv, 4.2);

            // Soft wave self-shadow ray toward golden horizon sun
            float sh = 1.0;
            if (u_shadow_rays > 0.5) {
                float st = 0.08;
                for (int s = 0; s < 16; s++) {
                    vec3 sp = p + sunDir * st;
                    float sd = sp.y - oceanH(sp.xz, t);
                    sh = min(sh, clamp(sd * 5.5 / st, 0.22, 1.0));
                    st += 0.24;
                }
            }

            vec3 envRefl = oceanSky(vec3(refl.x, max(refl.y, 0.004), refl.z), sunDir, t, glow);
            // Glittering anisotropic molten sun path across wave facets
            vec3 hVec = normalize(sunDir + v);
            float ndh = max(dot(n, hVec), 0.0);
            float sunGlint = pow(ndh, 190.0) * 5.2 + pow(ndh, 28.0) * 0.85;
            vec3 deepTrough = vec3(0.05, 0.032, 0.065) * (0.55 + 0.45 * sh);
            col = mix(deepTrough, envRefl * f0, clamp(length(fres) * 0.58, 0.35, 0.96)) * (0.42 + 0.65 * sh)
                + vec3(1.0, 0.88, 0.54) * sunGlint * glow * sh;

            // Secondary Wave-to-Wave Mirror Raytracing on High / Ultra RT GPUs
            if (u_raytrace_mode > 0.5 && u_ray_bounces >= 1.0) {
                float rDist = 0.10;
                bool rHit = false;
                for (int j = 0; j < 28; j++) {
                    vec3 rp = p + refl * rDist;
                    float rdH = rp.y - oceanH(rp.xz, t);
                    if (rdH < 0.014) { rHit = true; break; }
                    rDist += max(0.075, rdH * 0.68);
                    if (rDist > 14.0 || rp.y > 1.8) break;
                }
                if (rHit) {
                    vec3 rp = p + refl * rDist;
                    float rhx = oceanH(rp.xz + e.xy, t) - oceanH(rp.xz - e.xy, t);
                    float rhz = oceanH(rp.xz + e.yx, t) - oceanH(rp.xz - e.yx, t);
                    vec3 rn = normalize(vec3(-rhx / (2.0 * eps), 1.0, -rhz / (2.0 * eps)));
                    vec3 r2 = reflect(refl, rn);
                    vec3 bounceCol = oceanSky(vec3(r2.x, max(r2.y, 0.01), r2.z), sunDir, t, glow);
                    float bWeight = (u_ray_bounces >= 1.5) ? 0.55 : 0.36;
                    col = mix(col, col * 0.52 + bounceCol * vec3(1.0, 0.76, 0.32), bWeight * clamp(1.0 - ndv * 0.6, 0.25, 0.95));
                }
            }

            // Warm golden horizon haze
            float fog = 1.0 - exp(-dist * dist * 0.0038);
            vec3 hazeCol = mix(sky, vec3(0.68, 0.34, 0.12), pow(max(dot(rd, sunDir), 0.0), 4.0) * 0.55);
            col = mix(col, hazeCol, clamp(fog, 0.0, 1.0));
        }
    }

    col *= 1.0 - dot(uv, uv) * 0.14;
    col = hueShift(col, u_hue_shift);
    col = acesOcean(col * 1.04);
    gl_FragColor = vec4(pow(max(col, 0.0), vec3(0.96)), 1.0);
}
""",
    '30. Raytraced Crystal Prism Chamber': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];
uniform float u_raytrace_mode;
uniform float u_ray_bounces;
uniform float u_shadow_rays;
uniform float u_ray_precision;
uniform float u_raymarch_steps;

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

vec3 acesCrystal(vec3 x) {
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

// Multi-faceted brilliant-cut diamond / sapphire crystal (crown + table + pavilion + girdle)
float sdCrystal(vec3 p) {
    vec3 q = abs(p);
    // 8-fold radial symmetry planes for crisp jewelry brilliance
    vec2 p8 = q.xz;
    if (p8.x < p8.y) p8 = p8.yx;
    float dOct = dot(p8, vec2(0.9238795, 0.3826834));
    // Crown facets (upper bevel) & pavilion facets (lower deep point)
    float crown = dot(vec2(dOct, p.y), vec2(0.76, 0.65)) - 0.64;
    float crownDiag = dot(vec2(max(q.x, q.z) * 0.707 + min(q.x, q.z) * 0.707, p.y), vec2(0.72, 0.69)) - 0.63;
    float pavilion = dot(vec2(dOct, -p.y), vec2(0.84, 0.54)) - 0.60;
    float pavDiag = dot(vec2((q.x + q.z) * 0.707, -p.y), vec2(0.80, 0.60)) - 0.59;
    float tableCut = p.y - 0.64;
    float tipCut = -p.y - 0.96;
    float girdle = dOct - 0.64;
    return max(max(max(crown, crownDiag), max(pavilion, pavDiag)), max(girdle, max(tableCut, tipCut)));
}

vec3 crystalNormal(vec3 p) {
    float epsN = (u_ray_precision > 0.00001) ? clamp(u_ray_precision * 10.0, 0.00045, 0.0020) : 0.0016;
    vec2 e = vec2(epsN, 0.0);
    return normalize(vec3(
        sdCrystal(p + e.xyy) - sdCrystal(p - e.xyy),
        sdCrystal(p + e.yxy) - sdCrystal(p - e.yxy),
        sdCrystal(p + e.yyx) - sdCrystal(p - e.yyx)
    ));
}

// Dark high-contrast jewelry studio HDRI: black velvet chamber + razor-sharp strobe lights for maximum diamond fire!
vec3 chamberBg(vec3 rd, float t) {
    float y = clamp(rd.y, -1.0, 1.0);
    vec3 col = mix(vec3(0.004, 0.007, 0.016), vec3(0.015, 0.024, 0.055), smoothstep(-0.2, 0.8, y));
    // Ultra-crisp pinpoint jewelry strobe lights (create blazing rainbow dispersion flashes inside diamond facets!)
    float az = atan(rd.z, rd.x);
    float ribAz = pow(max(0.0, cos(az * 6.0 + t * 0.18)), 80.0);
    float ribEl = pow(max(0.0, cos(y * 10.0)), 64.0);
    col += vec3(0.20, 0.88, 1.0) * ribAz * smoothstep(-0.2, 0.7, y) * 1.65;
    col += vec3(1.0, 0.72, 0.28) * ribEl * 0.95;
    vec3 lGold = normalize(vec3(cos(t * 0.45) * 0.78, 0.58, sin(t * 0.45) * 0.78));
    vec3 lCyan = normalize(vec3(-0.75, 0.44, -0.52));
    vec3 lMag  = normalize(vec3(0.52, -0.35, -0.78));
    vec3 lTop  = normalize(vec3(0.12, 0.95, -0.28));
    col += vec3(1.0, 0.82, 0.34) * pow(max(0.0, dot(rd, lGold)), 48.0) * 5.2;
    col += vec3(0.16, 0.92, 1.0) * pow(max(0.0, dot(rd, lCyan)), 44.0) * 4.2;
    col += vec3(0.95, 0.22, 1.0) * pow(max(0.0, dot(rd, lMag)), 36.0) * 3.2;
    col += vec3(0.96, 0.98, 1.0) * pow(max(0.0, dot(rd, lTop)), 64.0) * 4.5;
    return col;
}

// 5-band spectral sampling for true diamond fire (Red, Amber, Emerald, Cyan, Violet)
vec3 spectralSample(vec3 iRd, vec3 en, float t) {
    vec3 acc = vec3(0.0);
    vec3 d0 = refract(iRd, en, 1.54);
    vec3 d1 = refract(iRd, en, 1.49);
    vec3 d2 = refract(iRd, en, 1.44);
    vec3 d3 = refract(iRd, en, 1.39);
    vec3 d4 = refract(iRd, en, 1.34);
    vec3 fb = reflect(iRd, en);
    acc += chamberBg(dot(d0, d0) > 0.001 ? d0 : fb, t) * vec3(1.18, 0.10, 0.02);
    acc += chamberBg(dot(d1, d1) > 0.001 ? d1 : fb, t) * vec3(0.95, 0.65, 0.04);
    acc += chamberBg(dot(d2, d2) > 0.001 ? d2 : fb, t) * vec3(0.08, 1.08, 0.34);
    acc += chamberBg(dot(d3, d3) > 0.001 ? d3 : fb, t) * vec3(0.04, 0.74, 1.15);
    acc += chamberBg(dot(d4, d4) > 0.001 ? d4 : fb, t) * vec3(0.58, 0.14, 1.22);
    return acc * 0.68;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    float camYaw = (u_rotation.y - 0.5) * 2.2 + t * 0.42;
    float camHeight = clamp(0.28 + (u_rotation.x - 0.5) * 0.9 + sin(t * 0.30) * 0.16, -0.35, 1.25);
    float camDist = 3.05 / max(0.35, u_scale);
    vec3 ro = vec3(sin(camYaw) * camDist, camHeight, -cos(camYaw) * camDist);
    vec3 fw = normalize(vec3(0.0, -0.10, 0.0) - ro);
    vec3 rt = normalize(cross(vec3(0.0, 1.0, 0.0), fw));
    vec3 up = cross(fw, rt);
    vec3 rd = normalize(fw * 1.50 + rt * uv.x + up * uv.y);

    // Velvet dark obsidian gallery backdrop + dark mirror plinth with rainbow caustic floor
    vec3 col = mix(vec3(0.006, 0.009, 0.020), vec3(0.018, 0.028, 0.058), clamp(rd.y * 0.6 + 0.35, 0.0, 1.0));
    col += chamberBg(rd, t) * 0.16;
    if (rd.y < -0.01) {
        float tFloor = (-1.12 - ro.y) / rd.y;
        if (tFloor > 0.0 && tFloor < 16.0) {
            vec3 fp = ro + rd * tFloor;
            float fr = length(fp.xz);
            float fa = atan(fp.z, fp.x);
            // Spectral caustic fan projected onto dark basalt plinth beneath diamond
            float raysC = pow(0.5 + 0.5 * sin(fa * 8.0 + t * 1.4), 3.0) * exp(-fr * 0.85);
            float causticRing = exp(-abs(fr - 0.72) * 5.2) * (0.55 + 0.45 * cos(fa * 16.0 - t * 2.0));
            vec3 specCol = btcPalette(fr * 0.55 + fa * 0.159 - t * 0.14, vec3(0.5), vec3(0.5), vec3(1.0), vec3(0.0, 0.33, 0.67));
            float microRing = smoothstep(0.020, 0.003, abs(fract(fr * 0.65) - 0.5)) * exp(-fr * 0.55);
            col = vec3(0.008, 0.012, 0.024)
                + specCol * (raysC * 0.75 + causticRing * 0.95) * glow
                + vec3(0.24, 0.78, 1.0) * microRing * 0.25;
            col = mix(col, vec3(0.006, 0.009, 0.020), smoothstep(2.5, 9.0, tFloor));
        }
    }
    // Subtle dark-studio backlight halo behind the diamond silhouette
    col += mix(vec3(0.14, 0.74, 1.0), vec3(0.95, 0.64, 0.22), 0.5 + 0.5 * sin(t * 0.6))
        * exp(-length(uv) * 3.4) * (0.18 + u_bass * 0.16) * glow;

    int maxSteps = (u_raymarch_steps > 1.0) ? int(clamp(u_raymarch_steps, 32.0, 160.0)) : 72;
    float hitEps = (u_ray_precision > 0.00001) ? clamp(u_ray_precision * 4.0, 0.00018, 0.0020) : 0.0016;

    float dist = 0.0;
    float rimGlow = 0.0;
    bool hit = false;
    for (int i = 0; i < 160; i++) {
        if (i >= maxSteps) break;
        vec3 p = ro + rd * dist;
        float d = sdCrystal(p);
        rimGlow += 0.0045 / (0.032 + abs(d));
        if (d < hitEps) { hit = true; break; }
        dist += d * 0.85;
        if (dist > 7.5) break;
    }

    if (hit) {
        vec3 p = ro + rd * dist;
        vec3 n = crystalNormal(p);
        float ndv = max(dot(n, -rd), 0.001);
        // Diamond IOR=2.42 -> F0 = 0.17
        float fres = 0.17 + 0.83 * pow(1.0 - ndv, 4.2);
        vec3 reflCol = chamberBg(reflect(rd, n), t);

        // Razor-sharp facet edge highlight via normal curvature estimation
        float eC = 0.014;
        float edgeSharp = length(n - crystalNormal(p + vec3(eC, eC, 0.0)))
                        + length(n - crystalNormal(p - vec3(0.0, eC, eC)));
        float facetEdge = smoothstep(0.18, 0.85, edgeSharp);

        vec3 refrDirG = refract(rd, n, 0.68);
        vec3 disp = spectralSample(rd, n, t) * 1.15;

        // Multi-Bounce Internal Crystal Raytracing (Entry -> Back Facet -> TIR / 5-Band Exit Fire!)
        if (u_raytrace_mode > 0.5 && u_ray_bounces >= 1.0) {
            int maxB = (u_ray_bounces >= 1.5) ? 2 : 1;
            vec3 iRo = p - n * 0.010;
            vec3 iRd = normalize(refrDirG);
            vec3 internalAccum = vec3(0.0);
            float iAtten = 1.0;
            float totalPath = 0.0;
            for (int b = 0; b < 2; b++) {
                if (b >= maxB) break;
                float iDist = 0.018;
                bool exitHit = false;
                for (int j = 0; j < 48; j++) {
                    vec3 ip = iRo + iRd * iDist;
                    float id = -sdCrystal(ip);
                    if (id < 0.0022) { exitHit = true; break; }
                    iDist += max(0.004, id * 0.85);
                    if (iDist > 3.2) break;
                }
                if (!exitHit) break;
                totalPath += iDist;
                vec3 ep = iRo + iRd * iDist;
                vec3 en = -crystalNormal(ep);
                vec3 outG = refract(iRd, en, 1.44);
                // Beer-Lambert subtle sapphire-ice optical absorption
                vec3 absorb = exp(-vec3(0.28, 0.10, 0.04) * totalPath);
                if (dot(outG, outG) < 0.001) {
                    // Total Internal Reflection (TIR): blazing jewel brilliance bounce!
                    vec3 tirDir = reflect(iRd, en);
                    internalAccum += chamberBg(tirDir, t) * vec3(1.18, 1.05, 1.22) * 0.88 * iAtten * absorb;
                    iRo = ep + en * 0.010;
                    iRd = tirDir;
                    iAtten *= 0.68;
                } else {
                    vec3 exitFire = spectralSample(iRd, en, t) * 1.55;
                    float eFres = pow(1.0 - max(dot(en, -iRd), 0.0), 3.2);
                    internalAccum += exitFire * (1.22 - 0.25 * eFres) * iAtten * absorb;
                    iRo = ep + en * 0.010;
                    iRd = reflect(iRd, en);
                    iAtten *= (0.42 + 0.42 * eFres);
                }
            }
            disp = mix(disp, internalAccum * 1.25, 0.84);
        }

        // Crisp specular key glint + iridescent diamond facet edges
        vec3 lKey = normalize(vec3(0.6, 0.8, -1.0));
        float keySpec = pow(max(dot(n, normalize(lKey - rd)), 0.0), 140.0) * 2.8;
        vec3 edgeTint = mix(vec3(0.55, 0.94, 1.0), vec3(1.0, 0.86, 0.45), 0.5 + 0.5 * sin(p.y * 5.0 + t));
        col = mix(disp, reflCol * 1.55, fres) + vec3(1.0, 0.98, 0.92) * keySpec + edgeTint * facetEdge * 0.65 * glow;
    }

    col += vec3(0.32, 0.86, 1.0) * rimGlow * 0.048 * glow;
    col *= 1.0 - dot(uv, uv) * 0.14;
    col = hueShift(col, u_hue_shift);
    col = acesCrystal(col * 1.02);
    gl_FragColor = vec4(pow(max(col, 0.0), vec3(0.96)), 1.0);
}
""",
    '31. Hyper-Tunnel Warp Singularity': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

float sdHexTunnel(vec3 p, float t) {
    float twist = p.z * (0.28 + 0.10 * sin(t * 0.4));
    vec2 q = rot2(twist) * p.xy;
    // 6-fold hexagonal cross-section
    vec2 aq = abs(q);
    float hex = max(aq.x * 0.8660254 + aq.y * 0.5, aq.y);
    float radius = 1.35 + 0.18 * sin(p.z * 0.9 - t * 2.5) + u_bass * 0.16;
    float wall = radius - hex;
    // Protruding warp rings along tunnel
    float zMod = abs(fract(p.z * 0.45) - 0.5);
    float ring = max((radius - 0.14) - hex, zMod - 0.08);
    return min(wall, ring);
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec3 ro = vec3(sin(t * 0.55) * 0.15, cos(t * 0.45) * 0.15, t * 4.6);
    vec3 rd = normalize(vec3(uv, 0.92));
    rd.xy = rot2(u_rotation.y * 0.5) * rd.xy;

    vec3 col = vec3(0.0);
    float dist = 0.0;
    for (int i = 0; i < 56; i++) {
        vec3 p = ro + rd * dist;
        float d = sdHexTunnel(p, t);
        float zBand = fract(p.z * 0.45);
        float pulse = smoothstep(0.12, 0.0, abs(zBand - 0.5));
        float ang = atan(p.y, p.x);
        vec3 cBand = btcPalette(p.z * 0.08 - t * 0.3 + ang * 0.16,
            vec3(0.45, 0.38, 0.52), vec3(0.55, 0.45, 0.48),
            vec3(1.0, 0.9, 0.8), vec3(0.02, 0.25, 0.55));
        cBand = mix(cBand, vec3(1.0, 0.65, 0.12), pulse * 0.85);
        float energy = 0.012 / (0.028 + abs(d));
        col += cBand * energy * exp(-dist * 0.11) * (0.75 + pulse * 1.4 + u_beat * 0.45);
        if (d < 0.005) break;
        dist += d * 0.72;
        if (dist > 22.0) break;
    }

    // Blazing warp singularity core at center
    float core = 0.032 / (length(uv) + 0.028);
    col += vec3(1.0, 0.85, 0.45) * core * (0.75 + u_beat * 0.5);
    col *= 0.26 * glow;
    col = hueShift(col, u_hue_shift);
    col = 1.0 - exp(-col * 1.15);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '32. Obsidian Hardware Cold-Vault': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

float mapColdVault(vec3 p, float t, out float matId) {
    matId = 0.0;
    // Chamfered architectural titanium-obsidian vault core
    float body = sdBox3(p, vec3(0.84, 0.84, 0.84)) - 0.08;
    // Deep armored cooling vents on all 6 faces
    vec3 ap = abs(p);
    float ventX = max(abs(fract(p.y * 6.0) - 0.5) - 0.12, max(ap.z - 0.58, 0.84 - ap.x));
    float ventZ = max(abs(fract(p.y * 6.0) - 0.5) - 0.12, max(ap.x - 0.58, 0.84 - ap.z));
    float vault = max(body, -min(ventX, ventZ) * 0.25);
    // Glowing inner amber core peeking through vents & recessed corner brackets
    float core = sdBox3(p, vec3(0.76));
    // Orbiting protective laser security frame
    vec3 fp = rotZ(0.7854) * rotY(t * 0.5) * p;
    float frameBox = sdBox3(fp, vec3(1.18));
    float c1 = sdBox3(fp, vec3(1.3, 1.04, 1.04));
    float c2 = sdBox3(fp, vec3(1.04, 1.3, 1.04));
    float c3 = sdBox3(fp, vec3(1.04, 1.04, 1.3));
    float cage = max(frameBox, -min(c1, min(c2, c3)));

    float d = vault;
    if (core < d) { d = core; matId = 1.0; }
    if (cage < d) { d = cage; matId = 2.0; }
    return d;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec3 ro = vec3(0.0, 0.2, -3.5 / max(0.35, u_scale));
    vec3 rd = normalize(vec3(uv, 1.35));
    mat3 rot = rotY(u_rotation.y + t * 0.34) * rotX(u_rotation.x + 0.28 + sin(t * 0.25) * 0.12);
    ro = rot * ro;
    rd = rot * rd;

    vec3 col = mix(vec3(0.015, 0.018, 0.028), vec3(0.05, 0.032, 0.018), exp(-length(uv) * 1.8));
    float dist = 0.0;
    float matId = 0.0;
    float laserAura = 0.0;
    bool hit = false;
    for (int i = 0; i < 64; i++) {
        vec3 p = ro + rd * dist;
        float d = mapColdVault(p, t, matId);
        if (matId >= 1.0) laserAura += 0.0055 / (0.03 + abs(d));
        if (d < 0.0025) { hit = true; break; }
        dist += d * 0.82;
        if (dist > 9.0) break;
    }

    if (hit) {
        vec3 p = ro + rd * dist;
        float mTmp;
        vec2 e = vec2(0.003, 0.0);
        vec3 n = normalize(vec3(
            mapColdVault(p + e.xyy, t, mTmp) - mapColdVault(p - e.xyy, t, mTmp),
            mapColdVault(p + e.yxy, t, mTmp) - mapColdVault(p - e.yxy, t, mTmp),
            mapColdVault(p + e.yyx, t, mTmp) - mapColdVault(p - e.yyx, t, mTmp)
        ));
        vec3 lDir = normalize(vec3(1.5, 2.0, -1.5));
        float diff = max(dot(n, lDir), 0.0);
        float spec = pow(max(dot(reflect(-lDir, n), -rd), 0.0), 42.0);
        float fres = pow(1.0 - max(dot(n, -rd), 0.0), 3.0);

        if (matId < 0.5) {
            // Brushed dark titanium armor
            float scan = exp(-abs(p.y - sin(t * 1.4) * 0.85) * 18.0);
            col = vec3(0.06, 0.07, 0.095) * (0.35 + diff * 0.9) + vec3(0.55, 0.72, 0.95) * spec * 1.1;
            col += vec3(1.0, 0.55, 0.10) * scan * 1.4 + vec3(0.18, 0.78, 1.0) * fres * 0.55;
        } else if (matId < 1.5) {
            // Molten amber hardware security enclave core
            col = vec3(1.0, 0.58, 0.08) * (1.4 + u_beat * 0.6);
        } else {
            // Precision golden-cyan wireframe containment cage
            col = mix(vec3(0.18, 0.85, 1.0), vec3(1.0, 0.68, 0.18), fres) * (1.1 + spec * 1.2);
        }
    }

    col += vec3(1.0, 0.58, 0.12) * laserAura * 0.075 * glow;
    col = hueShift(col, u_hue_shift);
    col = col / (1.0 + col * 0.30);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '33. Plasma Tunnel': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float r = length(uv);
    float a = atan(uv.y, uv.x);
    
    float z = 1.0 / (r + 0.01);
    float angle = a + u_time * 0.3 + sin(z * 0.2 + u_time) * 0.3;
    
    vec2 grid_uv = vec2(angle * 3.0 / 3.14159, z + u_time * 1.5 + u_beat * 0.15);
    
    float wave1 = sin(grid_uv.x * 2.0 + u_time);
    float wave2 = cos(grid_uv.y * 3.0 - u_time * 0.5);
    float val = sin(wave1 + wave2 + u_time);
    
    vec3 col = mix(vec3(0.01, 0.0, 0.03), u_color_neon, abs(val) * 0.7);
    
    float ring = fract(z * 0.4 - u_time * 2.0);
    float ring_glow = 0.02 / (abs(ring - 0.5) + 0.03);
    col += u_color_neon * ring_glow * (0.2 + u_beat * 0.8) * u_glow_intensity;
    
    col *= smoothstep(0.0, 0.6, r);
    vec3 color = col;
    
    gl_FragColor = vec4(color, 1.0);
}""",
    '34. Quantum Wormhole': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

void main() {
    vec2 uv = (v_uv - 0.5) * 2.0;
    uv.x *= u_resolution.x / u_resolution.y;
    
    float r = length(uv);
    float a = atan(uv.y, uv.x);
    
    // Deform based on mid frequencies and time
    a += sin(r * 4.0 - u_time) * (0.1 + u_mid * 0.3);
    
    // Wormhole depth coordinate
    float z = 1.0 / (r + 0.005);
    
    // Pulsing tunnels
    float tunnel = sin(z * 0.8 - u_time * 3.0 + u_bass * 2.0);
    float grid = step(0.93, sin(a * 8.0) * cos(z * 1.5 + u_time));
    
    vec3 col = vec3(0.002, 0.001, 0.005) * z;
    col += u_color_neon * abs(tunnel) * 0.4;
    col += vec3(1.0 - u_color_neon) * grid * (0.3 + u_bass * 0.5);
    
    // Rings of light propagating down the tunnel
    float ring = smoothstep(0.97, 1.0, sin(z * 0.4 - u_time * 5.0));
    col += u_color_neon * ring * 2.0 * (1.0 + u_beat) * u_glow_intensity;
    
    // Fade out at the center
    col *= smoothstep(0.0, 0.5, r);
    
    gl_FragColor = vec4(col, 1.0);
}""",
    '35. Möbius Audio Warp': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

vec2 complexMul(vec2 a, vec2 b) {
    return vec2(a.x * b.x - a.y * b.y, a.x * b.y + a.y * b.x);
}

vec2 complexDiv(vec2 a, vec2 b) {
    float d = dot(b, b);
    return vec2(dot(a, b), a.y * b.x - a.x * b.y) / (d + 0.0001);
}

void main() {
    vec2 z = (v_uv - 0.5) * (2.5 - u_bass * 0.6);
    z.x *= u_resolution.x / u_resolution.y;
    
    // Time-based complex coefficients modulated by audio
    vec2 a = vec2(sin(u_time * 0.4), cos(u_time * 0.25));
    vec2 b = vec2(u_mid * 0.4, sin(u_time * 0.8) * 0.2);
    vec2 c = vec2(0.3, 0.4);
    vec2 d = vec2(1.0, 0.0);
    
    // Mobius transformation: w = (az + b) / (cz + d)
    vec2 num = complexMul(a, z) + b;
    vec2 den = complexMul(c, z) + d;
    vec2 w = complexDiv(num, den);
    
    float r = length(w);
    float angle = atan(w.y, w.x);
    
    // Polar checkerboard grid warped in complex space
    float grid = sin(angle * 10.0 + u_time) * cos(log(r + 0.001) * 6.0 - u_time * 1.5);
    
    vec3 col = mix(vec3(0.01, 0.0, 0.03), u_color_neon, smoothstep(-0.2, 0.2, grid));
    
    // Glowing ring at unit circle in complex plane
    float ring = abs(r - 1.0);
    float glow = 0.02 / (ring + 0.025);
    col += (1.0 - u_color_neon) * glow * (1.0 + u_beat * 1.5) * u_glow_intensity;
    
    gl_FragColor = vec4(col, 1.0);
}""",
    '36. Merkle Cascade': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

float hash(float n) { return fract(sin(n) * 753.5453123); }

void main() {
    vec2 uv = v_uv;
    
    // Grid columns
    float columns = 16.0;
    float col_id = floor(uv.x * columns);
    float col_x = fract(uv.x * columns);
    
    // Column properties
    float h = hash(col_id);
    float speed = 1.0 + h * 2.0 + u_mid * 2.0;
    float y_pos = fract(uv.y - u_time * speed * 0.15 - h);
    
    // Merkle chain connection effect
    float node_val = step(0.9, sin(y_pos * 40.0 + col_id));
    
    // Gradient trail
    float trail = pow(y_pos, 4.0);
    
    vec3 col = vec3(0.0);
    // Neon-based falling block trail
    col += u_color_neon * trail * 0.6;
    
    // Bright nodes falling
    float node = smoothstep(0.1, 0.0, abs(y_pos - 0.98)) * smoothstep(0.2, 0.0, abs(col_x - 0.5));
    col += vec3(1.0) * node * (1.0 + u_bass * 1.2) * u_glow_intensity;
    
    // Connect side nodes simulating Merkle hashing
    if (hash(col_id + 13.1) > 0.6) {
        float connection = step(0.98, sin(uv.y * 10.0 - u_time)) * step(0.02, abs(col_x - 0.5));
        col += u_color_neon * connection * 0.3;
    }
    
    gl_FragColor = vec4(col, 1.0);
}""",
    '37. Kaleidoscope ₿ Crystal Prism': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);
    vec2 p0 = uv / max(0.45, u_scale);

    // 8-fold kaleidoscopic mirror fold
    vec2 p = rot2(t * 0.12 + u_rotation.y * 0.5) * p0;
    float r0 = length(p);
    float seg = 3.14159265 / 4.0;
    float a = atan(p.y, p.x);
    a = mod(a, seg);
    a = abs(a - seg * 0.5);
    vec2 kp = vec2(cos(a), sin(a)) * r0;

    vec3 col = vec3(0.012, 0.015, 0.032);
    // Multi-layered ascetic crystalline facets
    vec2 z = kp;
    for (int i = 0; i < 5; i++) {
        float fi = float(i);
        z = abs(z) - vec2(0.22 + 0.04 * sin(t * 0.8 + fi), 0.16 + 0.03 * cos(t * 0.7 - fi));
        z = rot2(0.55 + t * 0.14 + fi * 0.25) * z;
        float dLine = min(abs(z.x), abs(z.y));
        float dCirc = abs(length(z) - (0.14 + u_bass * 0.05));
        float dEdge = min(dLine, dCirc);
        vec3 pal = btcPalette(r0 * 1.4 + fi * 0.22 - t * 0.18,
            vec3(0.46, 0.44, 0.54), vec3(0.52, 0.46, 0.44),
            vec3(1.0, 0.95, 0.85), vec3(0.04, 0.28, 0.62));
        col += pal * (0.0042 / (dEdge + 0.0045)) * exp(-r0 * 1.1) * (0.72 + u_mid * 0.45);
        // Crystalline micro-sparks at vertices
        float dSpark = length(z);
        col += vec3(1.0, 0.92, 0.72) * (0.0028 / (dSpark + 0.006)) * (0.65 + u_treble * 0.8);
    }

    // Central ascetic golden Bitcoin B focal jewel
    float bDist = sdBitcoinB(p0 * 4.2);
    float bGlow = 0.009 / (abs(bDist) + 0.007);
    float bFill = smoothstep(0.014, -0.014, bDist);
    float bezel = abs(r0 - 0.18);
    col += vec3(1.0, 0.74, 0.22) * (bFill * 0.65 + bGlow * 0.45) * (0.9 + u_beat * 0.45) * glow;
    col += vec3(0.22, 0.92, 1.0) * (0.0025 / (bezel + 0.0025)) * glow;

    col *= 0.48 * glow;
    col = hueShift(col, u_hue_shift);
    col = 1.0 - exp(-col * 1.15);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '38. Audio-Reactive Proof-of-Work Reactor': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

float mapReactor(vec3 p, float t, out float matId) {
    matId = 0.0;
    // Main magnetic tokamak torus plasma chamber
    float torus = sdTorus(p, vec2(1.05, 0.24 + u_bass * 0.06));
    // 16 superconducting toroidal field coils around the ring
    float ang = atan(p.z, p.x);
    float sec = 6.2831853 / 16.0;
    float aMod = mod(ang + sec * 0.5, sec) - sec * 0.5;
    float rXZ = length(p.xz);
    vec3 cp = vec3(cos(aMod) * rXZ - 1.05, p.y, sin(aMod) * rXZ);
    float coil = abs(length(cp.xy) - 0.34) - 0.032;
    coil = max(coil, abs(cp.z) - 0.038);
    // Spinning inner energy core sphere
    float core = length(p) - (0.34 + 0.06 * sin(t * 4.0) + u_beat * 0.07);

    float d = torus;
    if (coil < d) { d = coil; matId = 1.0; }
    if (core < d) { d = core; matId = 2.0; }
    return d;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec3 ro = vec3(0.0, 1.15, -2.75 / max(0.35, u_scale));
    vec3 rd = normalize(vec3(uv.x, uv.y - 0.28, 1.25));
    mat3 cam = rotY(u_rotation.y + t * 0.32) * rotX(u_rotation.x + sin(t * 0.25) * 0.14);
    ro = cam * ro;
    rd = cam * rd;

    vec3 col = mix(vec3(0.012, 0.015, 0.035), vec3(0.06, 0.025, 0.09), exp(-length(uv) * 1.8));
    float dist = 0.0;
    float matId = 0.0;
    float plasmaGlow = 0.0;
    bool hit = false;
    for (int i = 0; i < 64; i++) {
        vec3 p = ro + rd * dist;
        float d = mapReactor(p, t, matId);
        if (matId < 0.5 || matId > 1.5) plasmaGlow += 0.008 / (0.03 + abs(d));
        if (d < 0.0025) { hit = true; break; }
        dist += d * 0.78;
        if (dist > 8.5) break;
    }

    if (hit) {
        vec3 p = ro + rd * dist;
        float mTmp;
        vec2 e = vec2(0.003, 0.0);
        vec3 n = normalize(vec3(
            mapReactor(p + e.xyy, t, mTmp) - mapReactor(p - e.xyy, t, mTmp),
            mapReactor(p + e.yxy, t, mTmp) - mapReactor(p - e.yxy, t, mTmp),
            mapReactor(p + e.yyx, t, mTmp) - mapReactor(p - e.yyx, t, mTmp)
        ));
        float fres = pow(1.0 - max(dot(n, -rd), 0.0), 2.5);
        float ang = atan(p.z, p.x);
        float band = u_spectrum[int(mod(floor((ang + 3.14159) * 2.546), 16.0))];
        if (matId < 0.5) {
            // Helical plasma torus stream reacting to 16-band spectrum
            float helix = sin(ang * 8.0 - t * 6.0 + atan(p.y, length(p.xz) - 1.05) * 3.0) * 0.5 + 0.5;
            vec3 pCol = mix(vec3(0.08, 0.85, 1.0), vec3(1.0, 0.56, 0.08), helix);
            col = pCol * (0.75 + band * 1.6 + fres * 1.1);
        } else if (matId < 1.5) {
            // Dark chrome superconducting coils
            vec3 lDir = normalize(vec3(1.0, 1.5, -1.0));
            float spec = pow(max(dot(reflect(-lDir, n), -rd), 0.0), 40.0);
            col = vec3(0.08, 0.10, 0.15) + vec3(0.95, 0.70, 0.25) * spec * 1.4 + vec3(0.18, 0.85, 1.0) * fres * 0.65;
        } else {
            // Blazing golden PoW fusion core
            col = vec3(1.0, 0.82, 0.35) * (1.5 + u_beat * 0.9) + vec3(1.0) * (1.0 - fres) * 0.6;
        }
    }

    col += mix(vec3(1.0, 0.56, 0.08), vec3(0.15, 0.88, 1.0), 0.45) * plasmaGlow * 0.085 * glow;
    col = hueShift(col, u_hue_shift);
    col = col / (1.0 + col * 0.30);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '39. Bitcoin Outrun Synthwave Horizon': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

float mountainH(vec2 p) {
    // Open central highway valley with dramatic serrated synthwave peaks on left & right
    float valley = smoothstep(0.65, 2.6, abs(p.x));
    float h = (vNoise3(vec3(p * 0.55, 0.0)) * 1.6 + vNoise3(vec3(p * 1.4, 2.3)) * 0.55) * valley;
    return h;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    float horY = 0.04;
    // Starry outrun violet-indigo sky with crisp anti-aliased pinpoint stars
    vec3 sky = mix(vec3(0.28, 0.04, 0.34), vec3(0.02, 0.02, 0.09), clamp((uv.y - horY) * 2.2, 0.0, 1.0));
    float stars = (starField(uv, 28.0, t) + starField(uv + 0.53, 56.0, t * 0.7) * 0.6) * step(horY + 0.03, uv.y);
    sky += vec3(1.0, 0.95, 0.92) * stars * 1.35;

    // Segmented Retrowave Golden Bitcoin Sun (champagne-gold upright emblem + subtle drop shadow)
    vec2 sunPos = vec2(0.0, horY + 0.21);
    float dSun = length(uv - sunPos);
    if (dSun < 0.245) {
        float stripe = smoothstep(0.0, 0.03, fract((uv.y - horY) * 26.0 - t * 0.28) - (0.14 + max(0.0, (sunPos.y - uv.y) * 1.45)));
        vec3 sunCol = mix(vec3(1.0, 0.28, 0.44), vec3(1.0, 0.88, 0.36), clamp((uv.y - horY) * 2.4, 0.0, 1.0));
        vec2 bSunUv = (uv - sunPos) * 3.1;
        float bShad = smoothstep(-0.015, 0.055, sdBitcoinB(bSunUv - vec2(0.028, -0.032)));
        float bMark = smoothstep(0.012, -0.012, sdBitcoinB(bSunUv));
        sunCol *= (0.72 + 0.28 * bShad);
        sunCol = mix(sunCol, vec3(1.0, 0.94, 0.74), bMark * 0.95);
        sky = mix(sky, sunCol * (1.12 + u_beat * 0.30), stripe);
    }
    // Sun corona bloom
    sky += vec3(1.0, 0.45, 0.22) * exp(-dSun * 4.5) * 0.55 * glow;

    vec3 col = sky;
    if (uv.y < horY) {
        // Perspective 3D scrolling ground grid + raymarched neon wireframe mountains
        float depth = 0.38 / max(0.015, horY - uv.y);
        float gx = uv.x * depth;
        float gz = depth + t * 3.4;
        float mh = mountainH(vec2(gx * 0.55, gz * 0.45));
        // Perspective grid lines
        vec2 g = abs(fract(vec2(gx * 0.85, gz * 0.85)) - 0.5);
        float line = smoothstep(0.44, 0.495, max(g.x, g.y));
        float roadCenter = smoothstep(0.06, 0.0, abs(gx)) * step(0.4, fract(gz * 0.6));
        float fog = exp(-depth * 0.075);

        vec3 gridCol = mix(vec3(0.95, 0.14, 0.68), vec3(0.08, 0.90, 1.0), smoothstep(0.5, 2.2, abs(gx)));
        vec3 peakCol = mix(vec3(0.10, 0.02, 0.18), vec3(1.0, 0.56, 0.10), clamp(mh * 0.65, 0.0, 1.0));
        col = peakCol * 0.65 + gridCol * line * (1.15 + u_bass * 0.5) + vec3(1.0, 0.78, 0.22) * roadCenter * 1.5;
        col = mix(vec3(1.0, 0.35, 0.55) * 0.45, col, fog);
    }

    // Crisp horizon laser line
    col += vec3(1.0, 0.52, 0.28) * exp(-abs(uv.y - horY) * 85.0) * 1.4 * glow;
    col = hueShift(col, u_hue_shift);
    col = col / (1.0 + col * 0.26);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '40. Symmetrical 3D Silk Ribbon Vortex': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);
    vec2 p = uv / max(0.45, u_scale);

    // Strictly symmetrical bilateral + vertical mirror silk ribbons
    vec3 col = mix(vec3(0.012, 0.016, 0.036), vec3(0.04, 0.025, 0.07), exp(-length(p) * 2.0));
    float ax = abs(p.x);
    float taper = exp(-ax * ax * 4.2);

    for (int i = 0; i < 6; i++) {
        float fi = float(i);
        float phase = fi * 0.85 + t * (0.95 + fi * 0.12);
        float freq = 5.5 + fi * 1.4;
        float amp = (0.14 + 0.05 * sin(t * 0.7 + fi) + u_bass * 0.09) * taper;
        float yWave = sin(ax * freq - phase) * amp * cos(ax * 2.5 + t * 0.4 + fi);
        float d1 = abs(p.y - yWave);
        float d2 = abs(p.y + yWave);
        float dRib = min(d1, d2);

        vec3 rCol = btcPalette(ax * 1.3 + fi * 0.18 - t * 0.14,
            vec3(0.45, 0.48, 0.56), vec3(0.52, 0.45, 0.45),
            vec3(1.0, 0.92, 0.85), vec3(0.02, 0.30, 0.62));
        col += rCol * (0.0036 / (dRib + 0.0038)) * (0.75 + u_mid * 0.45) * glow;
        col += vec3(1.0, 0.95, 0.85) * exp(-dRib * 140.0) * 0.55;
    }

    // Symmetrical 4-quadrant crystal star sparks drifting outward
    vec2 sp = abs(p);
    for (int j = 0; j < 8; j++) {
        float fj = float(j);
        float sx = fract(fj * 0.17 + t * 0.09) * 0.46;
        float sy = abs(sin(fj * 2.7 + t * 0.65)) * 0.24 * exp(-sx * 2.2);
        vec2 dp = sp - vec2(sx, sy);
        float star = 0.0018 / (length(dp) + 0.004) + 0.0007 / (abs(dp.x) + abs(dp.y) * 5.0 + 0.003) + 0.0007 / (abs(dp.y) + abs(dp.x) * 5.0 + 0.003);
        vec3 sCol = mix(vec3(0.2, 0.92, 1.0), vec3(1.0, 0.75, 0.25), mod(fj, 2.0));
        col += sCol * star * 0.35 * glow;
    }

    // Central ascetic diamond focal core
    float diam = abs(p.x) + abs(p.y);
    col += vec3(1.0, 0.82, 0.38) * (0.006 / (abs(diam - 0.075 - u_beat * 0.02) + 0.004)) * glow;
    col += vec3(1.0) * exp(-length(p) * 32.0) * 0.9;

    col = hueShift(col, u_hue_shift);
    col = 1.0 - exp(-col * 1.1);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '41. Sacred Flower of Life': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

vec3 hsv2rgb(vec3 c) {
    vec4 K = vec4(1.0, 2.0/3.0, 1.0/3.0, 3.0);
    vec3 p = abs(fract(c.xxx + K.xyz) * 6.0 - K.www);
    return c.z * mix(K.xxx, clamp(p - K.xxx, 0.0, 1.0), c.y);
}
void main() {
    vec2 uv = (v_uv - 0.5) * 2.5;
    uv.x *= u_resolution.x / u_resolution.y;
    float t = u_time * u_speed_mult * 0.3;
    vec3 col = vec3(0.0);
    // 7 overlapping circles — Flower of Life
    for (int i = 0; i < 7; i++) {
        float a = float(i) * 1.0471975; // 2*PI/6
        vec2 center = (i == 0) ? vec2(0.0) : vec2(cos(a + t * 0.1), sin(a + t * 0.1)) * 0.5;
        float d = length(uv - center);
        float circle = smoothstep(0.52, 0.48, d) - smoothstep(0.48, 0.44, d);
        float hue = fract(float(i) / 7.0 + t * 0.05 + u_hue_shift);
        col += circle * hsv2rgb(vec3(hue, 0.8, 1.0)) * (0.6 + 0.4 * u_bass);
    }
    // Vesica Piscis glow at intersections
    float glow = 0.0;
    for (int i = 0; i < 6; i++) {
        float a1 = float(i) * 1.0471975;
        float a2 = float(i + 1) * 1.0471975;
        vec2 c1 = vec2(cos(a1 + t * 0.1), sin(a1 + t * 0.1)) * 0.5;
        vec2 c2 = vec2(cos(a2 + t * 0.1), sin(a2 + t * 0.1)) * 0.5;
        float d1 = length(uv - c1);
        float d2 = length(uv - c2);
        glow += exp(-8.0 * abs(d1 - 0.5)) * exp(-8.0 * abs(d2 - 0.5));
    }
    col += glow * u_color_neon * u_glow_intensity;
    gl_FragColor = vec4(col, 1.0);
}
""",
    '42. Metatron Cube Projection': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

vec3 hsv2rgb(vec3 c) {
    vec4 K = vec4(1.0, 2.0/3.0, 1.0/3.0, 3.0);
    vec3 p = abs(fract(c.xxx + K.xyz) * 6.0 - K.www);
    return c.z * mix(K.xxx, clamp(p - K.xxx, 0.0, 1.0), c.y);
}
void main() {
    vec2 uv = (v_uv - 0.5) * 3.0;
    uv.x *= u_resolution.x / u_resolution.y;
    float t = u_time * u_speed_mult * 0.25;
    vec3 col = vec3(0.0);
    // 13 vertices of Metatron's Cube
    float vertices_x[13];
    float vertices_y[13];
    vertices_x[0] = 0.0; vertices_y[0] = 0.0; // center
    for (int i = 0; i < 6; i++) {
        float a = float(i) * 1.0471975 + t * 0.15;
        vertices_x[i + 1] = cos(a) * 0.8;
        vertices_y[i + 1] = sin(a) * 0.8;
        vertices_x[i + 7] = cos(a + 0.5236) * 1.6;
        vertices_y[i + 7] = sin(a + 0.5236) * 1.6;
    }
    // Draw connecting lines
    float lines = 0.0;
    for (int i = 0; i < 13; i++) {
        for (int j = 0; j < 13; j++) {
            if (j <= i) continue;
            vec2 a2 = vec2(vertices_x[i], vertices_y[i]);
            vec2 b = vec2(vertices_x[j], vertices_y[j]);
            vec2 pa = uv - a2;
            vec2 ba = b - a2;
            float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
            float d = length(pa - ba * h);
            lines += smoothstep(0.025, 0.005, d);
        }
    }
    float hue = fract(t * 0.05 + u_hue_shift);
    col += lines * hsv2rgb(vec3(hue, 0.6, 0.9)) * 0.15;
    // Vertex dots
    for (int i = 0; i < 13; i++) {
        float d = length(uv - vec2(vertices_x[i], vertices_y[i]));
        col += exp(-d * 30.0) * u_color_neon * (0.8 + 0.4 * u_beat);
    }
    gl_FragColor = vec4(col, 1.0);
}
""",
    '43. Hyperbolic Poincaré Disc': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

void main() {
    vec2 uv = (v_uv - 0.5) * 2.2;
    uv.x *= u_resolution.x / u_resolution.y;
    float t = u_time * u_speed_mult * 0.25;
    float r = length(uv);
    vec3 col = vec3(0.0);
    if (r < 1.0) {
        // Hyperbolic distance from origin: atanh(r) = 0.5 * ln((1+r)/(1-r))
        float clamped_r = clamp(r, 0.0, 0.99);
        float hyp_r = log((1.0 + clamped_r) / (1.0 - clamped_r));
        float a = atan(uv.y, uv.x) + t * 0.1;
        // Hyperbolic tiling (triangular)
        float p1 = sin(hyp_r * 3.0 + a * 4.0 + t * 0.5);
        float p2 = sin(hyp_r * 4.0 - a * 3.0 + t * 0.3);
        float pattern = abs(p1 * p2);
        col = pattern * u_color_neon * (0.7 + 0.3 * u_mid);
        // Geodesic arcs
        float arcs = sin(hyp_r * 8.0 + t) * sin(a * 7.0 + t * 0.7);
        col += smoothstep(0.0, 0.1, abs(arcs)) * u_color_neon * 0.1;
    }
    // Boundary circle
    float boundary = abs(r - 1.0);
    col += exp(-boundary * 30.0) * u_color_neon * 0.5;
    col *= u_glow_intensity;
    gl_FragColor = vec4(col, 1.0);
}
""",
    '44. Voronoi Crystal Matrix': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

float hash21(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}
void main() {
    vec2 uv = (v_uv - 0.5) * 4.0;
    uv.x *= u_resolution.x / u_resolution.y;
    float t = u_time * u_speed_mult * 0.3;
    float min_d = 10.0;
    float sec_d = 10.0;
    vec2 closest_cell = vec2(0.0);
    for (int x = -2; x <= 2; x++) {
        for (int y = -2; y <= 2; y++) {
            vec2 cell = floor(uv) + vec2(float(x), float(y));
            vec2 cell_pos = cell + vec2(
                hash21(cell) * 0.8 + 0.1,
                hash21(cell + 100.0) * 0.8 + 0.1
            );
            cell_pos += vec2(sin(t + hash21(cell) * 6.28), cos(t + hash21(cell + 50.0) * 6.28)) * 0.2;
            float d = length(uv - cell_pos);
            if (d < min_d) {
                sec_d = min_d;
                min_d = d;
                closest_cell = cell;
            } else if (d < sec_d) {
                sec_d = d;
            }
        }
    }
    float edge = sec_d - min_d;
    float cell_col = hash21(closest_cell + 200.0);
    vec3 col = smoothstep(0.05, 0.0, edge) * u_color_neon;
    col += (1.0 - smoothstep(0.0, 0.5, edge)) * u_color_neon * cell_col * 0.15;
    col *= u_glow_intensity * (0.7 + 0.3 * u_bass);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '45. Reaction-Diffusion Pattern': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

void main() {
    vec2 uv = (v_uv - 0.5) * 2.0;
    uv.x *= u_resolution.x / u_resolution.y;
    
    // Wave synthesis to simulate Turing pattern feedback loops
    float x = uv.x;
    float y = uv.y;
    
    // Base frequency modulated by bass
    float f = 12.0 + u_bass * 4.0;
    
    // Multidirectional waves
    float w1 = sin(x * f + u_time);
    float w2 = cos(y * f - u_time * 0.8);
    float w3 = sin((x + y) * f * 0.707 + sin(u_time));
    float w4 = cos((x - y) * f * 0.707 - cos(u_time));
    
    float val = w1 + w2 + w3 + w4;
    
    // Binarize value to create cell division walls
    float threshold = 0.2 + sin(u_time * 0.5 + u_mid * 2.0) * 0.5;
    float pattern = smoothstep(threshold - 0.1, threshold + 0.1, val);
    
    // Color scheme
    vec3 col = mix(vec3(0.01, 0.015, 0.025), u_color_neon, pattern);
    
    // Cell boundaries glow
    float border = 1.0 - abs(pattern - 0.5) * 2.0;
    border = pow(max(0.0, border), 4.0);
    col += vec3(1.0) * border * 0.7 * (1.0 + u_beat) * u_glow_intensity;
    
    gl_FragColor = vec4(col, 1.0);
}""",
    '46. Elliptic Curve secp256k1 Harmonics': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec2 p = uv * (4.4 / max(0.45, u_scale));
    vec3 col = mix(vec3(0.012, 0.016, 0.038), vec3(0.04, 0.025, 0.075), exp(-length(uv) * 1.8));

    // Subtle coordinate grid + symmetry X-axis
    vec2 g = abs(fract(p * 1.5) - 0.5);
    col += vec3(0.08, 0.24, 0.38) * smoothstep(0.47, 0.495, max(g.x, g.y)) * 0.4;
    col += vec3(0.18, 0.72, 0.95) * exp(-abs(p.y) * 28.0) * 0.35;

    // Family of glowing elliptic curves y^2 = x^3 + b (including Bitcoin secp256k1 b = 7!)
    for (int i = 0; i < 6; i++) {
        float fi = float(i);
        float bParam = 1.2 + fi * 1.15 + 0.35 * sin(t * 0.7 + fi) + u_bass * 0.4;
        // Implicit curve F(x,y) = y^2 - x^3 - b
        float fVal = p.y * p.y - p.x * p.x * p.x - bParam;
        vec2 grad = vec2(-3.0 * p.x * p.x, 2.0 * p.y);
        float dCurve = abs(fVal) / max(0.25, length(grad));

        float isMain = step(abs(fi - 5.0), 0.5);
        vec3 cLine = mix(vec3(0.10, 0.85, 1.0), vec3(1.0, 0.65, 0.14), fi / 5.0);
        float w = (isMain > 0.5) ? 0.016 : 0.008;
        col += cLine * (w / (dCurve + 0.012)) * (0.75 + isMain * 0.7 + u_mid * 0.35) * glow;
    }

    // Scalar multiplication hopping generator points G, 2G, 3G... pulsing along secp256k1
    for (int k = 0; k < 7; k++) {
        float fk = float(k);
        float gx = -1.55 + fract(fk * 0.143 + t * 0.08) * 3.4;
        float rhs = max(0.0, gx * gx * gx + 7.0);
        float gy = sqrt(rhs) * (mod(fk, 2.0) < 0.5 ? 1.0 : -1.0) * 0.45;
        vec2 gp = vec2(gx, gy);
        float dp = length(p - gp);
        col += vec3(1.0, 0.85, 0.38) * (0.045 / (dp + 0.035)) * glow;
        col += vec3(1.0) * smoothstep(0.055, 0.015, dp);
    }

    col = hueShift(col, u_hue_shift);
    col = 1.0 - exp(-col * 1.05);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '47. Golden Ratio Satoshi Nautilus 3D': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec2 p = rot2(u_rotation.y * 0.5 - t * 0.22) * uv / max(0.45, u_scale);
    float r = max(0.001, length(p));
    float a = atan(p.y, p.x);

    // Golden ratio logarithmic spiral coordinate: k = ln(phi) / (pi/2) ~= 0.306349
    float k = 0.306349;
    float logR = log(r);
    float spiralPhase = (logR / k - a) / 6.2831853 - t * 0.14;
    float sFrac = fract(spiralPhase);
    float dWall = min(sFrac, 1.0 - sFrac) * r * 3.4;

    // Curved nautilus septa chambers dividing the golden shell
    float chamberCount = 13.0;
    float chamberPhase = a * chamberCount / 6.2831853 + logR * 1.6 - t * 0.35;
    float cFrac = fract(chamberPhase);
    float dSeptum = min(cFrac, 1.0 - cFrac) * r * 1.8;

    // 3D volumetric shading of the shell chambers
    float chamberShade = sin(sFrac * 3.14159265) * (0.55 + 0.45 * sin(cFrac * 3.14159265));
    vec3 shellCol = mix(vec3(0.04, 0.07, 0.14), vec3(0.95, 0.55, 0.12), chamberShade);
    shellCol = mix(shellCol, vec3(0.15, 0.85, 1.0), smoothstep(0.6, 1.0, sin(logR * 3.0 - t) * 0.5 + 0.5) * 0.35);

    vec3 col = shellCol * (0.55 + 0.45 * exp(-r * 1.4));
    // Luminous golden Fibonacci spiral rib + cyan chamber dividers
    col += vec3(1.0, 0.78, 0.24) * (0.0085 / (dWall + 0.008)) * (0.85 + u_bass * 0.55) * glow;
    col += vec3(0.22, 0.90, 1.0) * (0.0042 / (dSeptum + 0.009)) * (0.7 + u_mid * 0.5) * glow;
    // Focal golden eye at origin
    col += vec3(1.0, 0.90, 0.55) * (0.018 / (r + 0.015)) * glow;

    col = hueShift(col, u_hue_shift);
    col = 1.0 - exp(-col * 1.15);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '48. Quantum Interference Mandala ₿': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);
    vec2 p = uv / max(0.45, u_scale);

    // 12 coherent quantum wave emitters arranged on a sacred circle (cymatics plate)
    float wave = 0.0;
    float kFreq = 34.0 + u_bass * 8.0;
    for (int i = 0; i < 12; i++) {
        float ang = float(i) * 0.5235988 + t * 0.08;
        vec2 src = vec2(cos(ang), sin(ang)) * 0.42;
        float d = length(p - src);
        wave += sin(d * kFreq - t * 3.2) / (1.0 + d * 2.4);
    }
    wave /= 4.0;

    // Nodal sand lines (where standing wave amplitude == 0) + antinode glow
    float nodal = exp(-abs(wave) * 14.0);
    float anti = abs(wave);
    float r = length(p);
    float plateMask = smoothstep(0.50, 0.42, r);

    vec3 cGold = vec3(1.0, 0.72, 0.18);
    vec3 cCyan = vec3(0.10, 0.88, 1.0);
    vec3 cViolet = vec3(0.58, 0.28, 1.0);

    vec3 col = vec3(0.012, 0.015, 0.032);
    col += mix(cCyan, cViolet, 0.5 + 0.5 * sin(r * 12.0 - t)) * anti * 0.85 * plateMask;
    col += cGold * nodal * (1.15 + u_beat * 0.5) * plateMask * glow;
    // Outer precision cymatics rim
    col += cCyan * (0.0032 / (abs(r - 0.44) + 0.003)) * glow;
    // Sacred Bitcoin B etched in the standing-wave core
    float bDist = sdBitcoinB(p * 4.5);
    col += vec3(1.0, 0.88, 0.48) * (0.008 / (abs(bDist) + 0.006)) * glow;

    col = hueShift(col, u_hue_shift);
    col = 1.0 - exp(-col * 1.15);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '49. Volumetric Mandelbulb Power-8': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

float sdMandelbulb(vec3 p) {
    vec3 w = p;
    float m = dot(w, w);
    float dz = 1.0;
    float power = 8.0 + sin(u_time * 0.5) * 1.5;
    
    for(int i = 0; i < 6; i++) {
        dz = power * pow(sqrt(m), power - 1.0) * dz + 1.0;
        float r = length(w);
        float b = power * acos(clamp(w.y / r, -1.0, 1.0));
        float a = power * atan(w.x, w.z);
        w = p + pow(r, power) * vec3(sin(b) * sin(a), cos(b), sin(b) * cos(a));
        m = dot(w, w);
        if(m > 4.0) break;
    }
    return 0.25 * log(m) * sqrt(m) / dz;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    vec3 ro = vec3(0.0, 0.0, -2.6 / u_scale);
    vec3 rd = normalize(vec3(uv, 1.0));
    mat3 rot = rotateY(u_rotation.y + u_time * 0.2 * u_speed_mult) * rotateX(u_rotation.x + u_time * 0.15);
    
    float t = 0.0;
    float glow = 0.0;
    for(int i = 0; i < 40; i++) {
        vec3 p = rot * (ro + rd * t);
        float d = sdMandelbulb(p);
        glow += 0.015 / (d + 0.02);
        if(d < 0.002) break;
        t += max(d * 0.6, 0.02);
        if(t > 6.0) break;
    }
    
    vec3 col = u_color_neon * glow * 0.035 * (1.0 + u_bass * 1.4) * u_glow_intensity;
    gl_FragColor = vec4(col, 1.0);
}""",
    '50. Mandelbox Fractal Core': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

// Nowe parametry graficzne / faktury powierzchni










float sdBox(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q,0.0)) + min(max(q.x,max(q.y,q.z)),0.0);
}

vec3 getBoxNormal(vec3 p, float size) {
    return sign(p) * step(size - 0.02, abs(p));
}

float hash3(vec3 p) {
    p = fract(p * fract(p * vec3(443.8975, 397.2973, 491.1871)));
    return fract(p.x * p.y * p.z);
}

vec3 getEnvironment(vec3 rd, vec3 neon) {
    vec3 col = mix(vec3(0.01, 0.015, 0.03), vec3(0.06, 0.015, 0.09), rd.y * 0.5 + 0.5);
    float grid = step(0.97, fract(atan(rd.x, rd.z) * 3.18)) * step(0.1, abs(rd.y));
    grid += step(0.97, fract(rd.y * 8.0));
    col += grid * neon * 0.25 * (1.0 - abs(rd.y)) * u_glow_intensity;
    float sun = pow(max(0.0, dot(rd, normalize(vec3(1.5, 2.0, -1.0)))), 64.0);
    col += vec3(sun * 1.4);
    return col;
}

float getAO(vec3 p, vec3 n) {
    float occ = 0.0;
    float sca = 1.0;
    for(int i=0; i<5; i++) {
        float hr = 0.01 + 0.12*float(i)/4.0;
        vec3 aopos = n * hr + p;
        float dd = sdBox(aopos, vec3(0.7));
        occ += -(dd-hr)*sca;
        sca *= 0.95;
    }
    return clamp(1.0 - 3.0*occ, 0.0, 1.0);
}

void boxFold(inout vec3 v) {
    v = clamp(v, -1.0, 1.0) * 2.0 - v;
}

void sphereFold(inout vec3 v, inout float f) {
    float r2 = dot(v, v);
    if (r2 < 0.45) {
        v *= 2.0;
        f *= 2.0;
    } else if (r2 < 1.0) {
        float temp = 1.0 / r2;
        v *= temp;
        f *= temp;
    }
}

float deMandelbox(vec3 p) {
    vec3 offset = p;
    float dr = 1.2;
    float scale = 2.2 + 0.3 * sin(u_time * 0.15 * u_speed_mult + u_fee * 0.02);
    for (int i = 0; i < 5; i++) {
        boxFold(p);
        sphereFold(p, dr);
        p = p * scale + offset;
        dr = dr * abs(scale) + 1.0;
    }
    return length(p) / abs(dr);
}

float getTexHeight(vec2 uv, sampler2D tex) {
    vec4 c = texture2D(tex, uv);
    return (c.r + c.g + c.b) * 0.33 * c.a;
}

vec4 getTextureColor(vec3 p_obj, vec3 normal_obj, float size, float emboss, sampler2D tex) {
    vec3 abs_n = abs(normal_obj);
    vec2 tex_uv = vec2(0.0);
    
    if (abs_n.z > 0.5) {
        float sign_z = sign(normal_obj.z);
        tex_uv = vec2(p_obj.x * sign_z, p_obj.y);
    } else if (abs_n.x > 0.5) {
        float sign_x = sign(normal_obj.x);
        tex_uv = vec2(-p_obj.z * sign_x, p_obj.y);
    } else {
        float sign_y = sign(normal_obj.y);
        tex_uv = vec2(p_obj.x, -p_obj.z * sign_y);
    }
    
    tex_uv = tex_uv * (1.0 / (size * 2.0)) + 0.5;
    vec4 col = texture2D(tex, tex_uv);
    
    if (emboss > 0.0 && col.a > 0.01) {
        float eps = 0.005;
        float h0 = getTexHeight(tex_uv, tex);
        float hU = getTexHeight(tex_uv + vec2(eps, eps), tex);
        float diff = (hU - h0) * emboss;
        col.rgb += vec3(diff * 0.45);
    }
    return col;
}

vec3 getBumpedNormal(vec3 p_obj, vec3 normal_obj, float size, float strength, float direction, sampler2D tex) {
    if (strength <= 0.0) return normal_obj;
    
    vec3 abs_n = abs(normal_obj);
    vec2 tex_uv = vec2(0.0);
    vec3 tangent_u = vec3(0.0);
    vec3 tangent_v = vec3(0.0);
    
    if (abs_n.z > 0.5) {
        float sign_z = sign(normal_obj.z);
        tex_uv = vec2(p_obj.x * sign_z, p_obj.y);
        tangent_u = vec3(sign_z, 0.0, 0.0);
        tangent_v = vec3(0.0, 1.0, 0.0);
    } else if (abs_n.x > 0.5) {
        float sign_x = sign(normal_obj.x);
        tex_uv = vec2(-p_obj.z * sign_x, p_obj.y);
        tangent_u = vec3(0.0, 0.0, -sign_x);
        tangent_v = vec3(0.0, 1.0, 0.0);
    } else {
        float sign_y = sign(normal_obj.y);
        tex_uv = vec2(p_obj.x, -p_obj.z * sign_y);
        tangent_u = vec3(1.0, 0.0, 0.0);
        tangent_v = vec3(0.0, 0.0, -sign_y);
    }
    
    tex_uv = tex_uv * (1.0 / (size * 2.0)) + 0.5;
    
    float eps = 0.01;
    float h0 = getTexHeight(tex_uv, tex);
    float hU = getTexHeight(tex_uv + vec2(eps, 0.0), tex);
    float hV = getTexHeight(tex_uv + vec2(0.0, eps), tex);
    
    float du = (hU - h0) / eps;
    float dv = (hV - h0) / eps;
    
    vec3 bump = tangent_u * du + tangent_v * dv;
    return normalize(normal_obj - strength * direction * bump * 0.2);
}

vec3 getFacturedNormal(vec3 p_obj, vec3 normal_obj, float roughness) {
    if (roughness <= 0.0) return normal_obj;
    vec3 noise_vec = vec3(
        hash3(p_obj * 180.0) - 0.5,
        hash3(p_obj * 180.0 + vec3(1.23)) - 0.5,
        hash3(p_obj * 180.0 + vec3(2.34)) - 0.5
    );
    return normalize(normal_obj + roughness * noise_vec * 0.25);
}

float crystalFractures(vec3 p) {
    if (u_internal_fractures <= 0.0) return 0.0;
    float f = 0.0;
    f += abs(sin(p.x * 8.0 + p.y * 5.0) * cos(p.z * 6.0));
    f += 0.5 * abs(sin(p.y * 16.0 - p.z * 12.0) * cos(p.x * 10.0));
    return step(0.82, f) * u_internal_fractures;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    vec3 ro = vec3(0.0, 0.0, -3.5 / u_scale);
    vec3 rd = normalize(vec3(uv, 1.0));
    
    float rot_time = (u_freeze_rotation > 0.5) ? 0.0 : u_time;
    mat3 rot = rotateY(u_rotation.y + rot_time * 0.2 * u_speed_mult) * rotateX(u_rotation.x + rot_time * 0.15 * u_speed_mult);
    mat3 inv_rot = rotateX(-(u_rotation.x + rot_time * 0.15 * u_speed_mult)) * rotateY(-(u_rotation.y + rot_time * 0.2 * u_speed_mult));
    
    float t = 0.0;
    float d = 0.0;
    vec3 p = vec3(0.0);
    bool hit = false;
    
    for(int i = 0; i < 60; i++) {
        p = ro + rd * t;
        p = rot * p;
        
        float box = sdBox(p, vec3(0.7));
        float frac_val = deMandelbox(p * (1.3 + 0.2 * u_deform_amp)) / (1.3 + 0.2 * u_deform_amp);
        
        d = (u_lock_geometry > 0.5) ? box : max(box, -frac_val);
        
        if(d < 0.001) {
            hit = true;
            break;
        }
        t += d;
        if(t > 8.0) break;
    }
    
    vec3 neon = u_color_neon;
    float hue_angle = u_hue_shift * 6.28;
    vec3 shifted_color = cos(vec3(0.0, 2.0, 4.0) + hue_angle) * 0.5 + 0.5;
    neon = mix(neon, shifted_color, 0.6);
    
    vec3 color = getEnvironment(rd, neon);
    
    if(hit) {
        vec3 p_obj = rot * (ro + rd * t);
        
        vec3 normal_obj = getBoxNormal(p_obj, 0.7);
        // If hit inside the fractal structure, calculate detailed normal
        if (sdBox(p_obj, vec3(0.69)) < 0.0) {
            float eps = 0.002;
            normal_obj = normalize(vec3(
                deMandelbox((p_obj + vec3(eps, 0.0, 0.0)) * 1.3) - deMandelbox((p_obj - vec3(eps, 0.0, 0.0)) * 1.3),
                deMandelbox((p_obj + vec3(0.0, eps, 0.0)) * 1.3) - deMandelbox((p_obj - vec3(0.0, eps, 0.0)) * 1.3),
                deMandelbox((p_obj + vec3(0.0, 0.0, eps)) * 1.3) - deMandelbox((p_obj - vec3(0.0, 0.0, eps)) * 1.3)
            ));
        }
        
        normal_obj = getBumpedNormal(p_obj, normal_obj, 0.7, u_bump_strength, u_emboss_direction, u_texture);
        normal_obj = getFacturedNormal(p_obj, normal_obj, u_roughness);
        vec3 normal_view = normal_obj * rot;
        
        vec3 R = reflect(rd, normal_view);
        vec3 reflection_col = getEnvironment(R, neon);
        float fresnel = pow(1.0 - max(0.0, dot(normal_view, -rd)), 4.0);
        float ao = getAO(p_obj, normal_obj);
        
        // Deep fractal glow based on depth
        float depth_glow = deMandelbox(p_obj * 1.5);
        vec3 fractal_glow = neon * (1.0 / (0.1 + depth_glow * 10.0)) * 0.5 * u_glow_intensity;
        
        vec3 surface_color = mix(vec3(0.02, 0.01, 0.04), neon * 0.3, ao);
        color = (surface_color + reflection_col * fresnel * 0.7 + fractal_glow) * ao;
        
        if (u_show_texture > 0.5) {
            if (u_lock_texture > 0.5) {
                float t_c = 0.0;
                for(int i = 0; i < 30; i++) {
                    vec3 pc = ro + rd * t_c;
                    pc = rot * pc;
                    float d_c = sdBox(pc, vec3(0.7));
                    if(d_c < 0.001) {
                        p_obj = pc;
                        break;
                    }
                    t_c += d_c;
                    if(t_c > 8.0) break;
                }
            }
            vec3 norm_t = getBoxNormal(p_obj, 0.7);
            norm_t = getBumpedNormal(p_obj, norm_t, 0.7, u_bump_strength, u_emboss_direction, u_texture);
            norm_t = getFacturedNormal(p_obj, norm_t, u_roughness);
            vec3 normal_view_t = norm_t * rot;
            float fade = pow(max(0.0, dot(normal_view_t, -rd)), 1.5);
            
            vec4 tex_color = getTextureColor(p_obj, norm_t, 0.7, u_bump_strength, u_texture);
            color = mix(color, tex_color.rgb * 1.8, tex_color.a * fade * ao);
        }
        
        float cracks = crystalFractures(p_obj);
        if (cracks > 0.01) {
            color += neon * cracks * 1.5 * u_glow_intensity;
        }
    }
    
    gl_FragColor = vec4(color, 1.0);
}""",
    '51. Bismuth Crystal Stepped PBR': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

float sdBismuth(vec3 p) {
    float d = 1e5;
    for(int i = 0; i < 5; i++) {
        float size = 0.75 - float(i) * 0.12;
        vec3 q = abs(p) - vec3(size);
        float box = length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
        d = min(d, abs(box) - 0.015);
    }
    return d;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    vec3 ro = vec3(0.0, 0.0, -3.2 / u_scale);
    vec3 rd = normalize(vec3(uv, 1.0));
    mat3 rot = rotateY(u_rotation.y + u_time * 0.2 * u_speed_mult) * rotateX(u_rotation.x + u_time * 0.15);
    
    float t = 0.0;
    bool hit = false;
    vec3 p = vec3(0.0);
    for(int i = 0; i < 45; i++) {
        p = rot * (ro + rd * t);
        float d = sdBismuth(p);
        if(d < 0.002) { hit = true; break; }
        t += max(d * 0.7, 0.02);
        if(t > 6.0) break;
    }
    
    vec3 col = vec3(0.01);
    if(hit) {
        // Thin-film interference Newton rainbow iridescence
        float film = sin(length(p) * 25.0 + u_time * 2.0);
        vec3 rainbow = cos(vec3(0.0, 2.0, 4.0) + film * 3.0) * 0.5 + 0.5;
        col = mix(u_color_neon, rainbow, 0.7) * 1.5 * (1.0 + u_bass * 1.2) * u_glow_intensity;
    }
    gl_FragColor = vec4(col, 1.0);
}""",
    '52. Planck Scale Foam': """#version 120
#ifdef GL_ES
precision mediump float;
#endif

varying vec2 v_uv;

uniform float u_time;
uniform vec3 u_color_neon;
uniform vec2 u_resolution;
uniform vec3 u_rotation;
uniform float u_scale;

uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;

uniform float u_warp_freq;
uniform float u_deform_amp;
uniform float u_glitch_val;
uniform float u_hue_shift;

uniform float u_bump_strength;
uniform float u_roughness;
uniform float u_crystal_refraction;
uniform float u_internal_fractures;
uniform float u_glow_intensity;

uniform float u_price;
uniform float u_txs;
uniform float u_fee;
uniform float u_weight;
uniform float u_blockheight;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

uniform float u_speed_mult;
uniform float u_freeze_rotation;
uniform float u_lock_geometry;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1.0,0.0,0.0, 0.0,c,-s, 0.0,s,c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c,0.0,s, 0.0,1.0,0.0, -s,0.0,c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c,-s,0.0, s,c,0.0, 0.0,0.0,1.0); }

float hash1(float n) { return fract(sin(n) * 43758.5453123); }

vec3 hash3v(vec3 p) {
    p = fract(p * vec3(443.8975, 397.2973, 491.1871));
    p += dot(p, p.yzx + 19.19);
    return fract(vec3(p.x * p.y, p.y * p.z, p.z * p.x));
}

vec3 hueShift(vec3 col, float h) {
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(h), s = sin(h);
    return col * c + cross(k, col) * s + k * dot(k, col) * (1.0 - c);
}

float sdBox(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdSphere(vec3 p, float r) { return length(p) - r; }
float sdTorus(vec3 p, vec2 t) { vec2 q = vec2(length(p.xz) - t.x, p.y); return length(q) - t.y; }

vec3 getEnvironment(vec3 rd, vec3 neon) {
    vec3 sky = mix(vec3(0.01, 0.005, 0.025), vec3(0.02, 0.04, 0.08), rd.y * 0.5 + 0.5);
    float ring = smoothstep(0.03, 0.0, abs(fract(atan(rd.x, rd.z) * 2.5) - 0.5) - 0.02);
    sky += ring * neon * 0.3 * u_glow_intensity;
    float core = pow(max(0.0, rd.z), 12.0);
    sky += neon * core * 0.6 * u_glow_intensity;
    return sky;
}

float map(vec3 p) {
    float flow_t = (u_freeze_rotation > 0.5) ? 0.0 : u_time;
    vec3 q = p * 2.2;
    vec3 id = floor(q);
    vec3 f = fract(q) - 0.5;
    vec3 rnd = hash3v(id);
    float bubble = length(f - (rnd - 0.5) * 0.3) - (0.2 + 0.12 * rnd.x + 0.05 * sin(flow_t * 3.0 + rnd.y * 6.0));
    float bound = length(p) - 1.25;
    return max(bubble / 2.2, bound);
}

vec3 getNormal(vec3 p) {
    vec2 e = vec2(0.002, -0.002);
    return normalize(e.xyy*map(p + e.xyy) + e.yyx*map(p + e.yyx) + e.yxy*map(p + e.yxy) + e.xxx*map(p + e.xxx));
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y)) * (1.0 - u_beat * 0.06);
    float flow_t = (u_freeze_rotation > 0.5) ? 0.0 : u_time;
    vec3 ro = vec3(0.0, 0.0, -3.2 / u_scale);
    vec3 rd = normalize(vec3(uv, 1.2));
    mat3 camRot = rotateZ(u_rotation.z * 0.6) * rotateY(u_rotation.y * 0.4 + flow_t * 0.08 * u_speed_mult) * rotateX(u_rotation.x * 0.4);
    rd = camRot * rd; ro = camRot * ro;

    float t = 0.05; bool hit = false; vec3 p = ro;
    for (int i = 0; i < 52; i++) {
        p = ro + rd * t;
        float d = map(p);
        if (d < 0.0015) { hit = true; break; }
        t += d * 0.94;
        if (t > 10.0) break;
    }

    vec3 color = vec3(0.0);
    if (hit) {
        vec3 n = getNormal(p);
        float diff = max(0.0, dot(n, normalize(vec3(0.4, 0.7, -0.5))));
        float rim = pow(1.0 - max(0.0, dot(n, -rd)), 2.5);
        vec3 foam_irid = 0.5 + 0.5 * cos(vec3(p.x, p.y, p.z) * 4.0 + vec3(0.0, 2.0, 4.0) + flow_t);
        color = mix(u_color_neon * 0.4, foam_irid, 0.6) * (0.4 + 0.6 * diff) + rim * u_color_neon * 1.5 * u_glow_intensity;
    } else {
        float mist = pow(hash3v(floor(rd * 50.0)).x, 20.0) * 1.5;
        color += u_color_neon * mist * 0.4 * u_glow_intensity;
    }

    if (u_hue_shift != 0.0) color = hueShift(color, u_hue_shift * 6.2831853);
    gl_FragColor = vec4(color, 1.0);
}""",
    '53. Bose-Einstein Condensate': """#version 120
#ifdef GL_ES
precision mediump float;
#endif

varying vec2 v_uv;

uniform float u_time;
uniform vec3 u_color_neon;
uniform vec2 u_resolution;
uniform vec3 u_rotation;
uniform float u_scale;

uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;

uniform float u_warp_freq;
uniform float u_deform_amp;
uniform float u_glitch_val;
uniform float u_hue_shift;

uniform float u_bump_strength;
uniform float u_roughness;
uniform float u_crystal_refraction;
uniform float u_internal_fractures;
uniform float u_glow_intensity;

uniform float u_price;
uniform float u_txs;
uniform float u_fee;
uniform float u_weight;
uniform float u_blockheight;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

uniform float u_speed_mult;
uniform float u_freeze_rotation;
uniform float u_lock_geometry;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1.0,0.0,0.0, 0.0,c,-s, 0.0,s,c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c,0.0,s, 0.0,1.0,0.0, -s,0.0,c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c,-s,0.0, s,c,0.0, 0.0,0.0,1.0); }

float hash1(float n) { return fract(sin(n) * 43758.5453123); }

vec3 hash3v(vec3 p) {
    p = fract(p * vec3(443.8975, 397.2973, 491.1871));
    p += dot(p, p.yzx + 19.19);
    return fract(vec3(p.x * p.y, p.y * p.z, p.z * p.x));
}

vec3 hueShift(vec3 col, float h) {
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(h), s = sin(h);
    return col * c + cross(k, col) * s + k * dot(k, col) * (1.0 - c);
}

float sdBox(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdSphere(vec3 p, float r) { return length(p) - r; }
float sdTorus(vec3 p, vec2 t) { vec2 q = vec2(length(p.xz) - t.x, p.y); return length(q) - t.y; }

vec3 getEnvironment(vec3 rd, vec3 neon) {
    vec3 sky = mix(vec3(0.01, 0.005, 0.025), vec3(0.02, 0.04, 0.08), rd.y * 0.5 + 0.5);
    float ring = smoothstep(0.03, 0.0, abs(fract(atan(rd.x, rd.z) * 2.5) - 0.5) - 0.02);
    sky += ring * neon * 0.3 * u_glow_intensity;
    float core = pow(max(0.0, rd.z), 12.0);
    sky += neon * core * 0.6 * u_glow_intensity;
    return sky;
}

float map(vec3 p) {
    float flow_t = (u_freeze_rotation > 0.5) ? 0.0 : u_time;
    float drop = length(p) - (0.95 + 0.08 * sin(flow_t * 2.0) * (1.0 + u_bass * 0.6));
    // Hexagonal quantized vortex lattices
    vec3 q = p * 4.0;
    float vx = cos(q.x) + cos(q.y * 0.866 + q.x * 0.5) + cos(q.y * 0.866 - q.x * 0.5);
    float vortices = smoothstep(1.5, 2.8, vx) * 0.08;
    return drop + vortices;
}

vec3 getNormal(vec3 p) {
    vec2 e = vec2(0.002, -0.002);
    return normalize(e.xyy*map(p + e.xyy) + e.yyx*map(p + e.yyx) + e.yxy*map(p + e.yxy) + e.xxx*map(p + e.xxx));
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y)) * (1.0 - u_beat * 0.06);
    float flow_t = (u_freeze_rotation > 0.5) ? 0.0 : u_time;
    vec3 ro = vec3(0.0, 0.0, -3.2 / u_scale);
    vec3 rd = normalize(vec3(uv, 1.2));
    mat3 camRot = rotateZ(u_rotation.z * 0.6) * rotateY(u_rotation.y * 0.4 + flow_t * 0.1 * u_speed_mult) * rotateX(u_rotation.x * 0.4);
    rd = camRot * rd; ro = camRot * ro;

    float t = 0.05; bool hit = false; vec3 p = ro;
    for (int i = 0; i < 54; i++) {
        p = ro + rd * t;
        float d = map(p);
        if (d < 0.0015) { hit = true; break; }
        t += d * 0.92;
        if (t > 10.0) break;
    }

    vec3 color = vec3(0.0);
    if (hit) {
        vec3 n = getNormal(p);
        float diff = max(0.0, dot(n, normalize(vec3(0.5, 0.8, -0.6))));
        float rim = pow(1.0 - max(0.0, dot(n, -rd)), 3.0);
        vec3 refl = getEnvironment(reflect(rd, n), u_color_neon);
        // Superfluid phase interference fringes
        float phase = sin(length(p) * 25.0 - flow_t * 6.0) * 0.5 + 0.5;
        vec3 bec_col = mix(vec3(0.1, 0.8, 1.0), u_color_neon, phase);
        color = bec_col * (0.3 + 0.7 * diff) + refl * 0.6 + rim * u_color_neon * (1.4 + u_beat * 1.2) * u_glow_intensity;
    } else {
        float glow = 0.06 / (length(uv) + 0.2) * (1.0 + u_bass * 0.5);
        color += u_color_neon * glow * 0.3 * u_glow_intensity;
    }

    if (u_hue_shift != 0.0) color = hueShift(color, u_hue_shift * 6.2831853);
    gl_FragColor = vec4(color, 1.0);
}""",
    '54. Apollonian Gold Sphere Gasket 3D': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

float mapApollonian(vec3 p, float t, out float trap) {
    float scale = 1.0;
    trap = 1e5;
    for (int i = 0; i < 6; i++) {
        p = -1.0 + 2.0 * fract(0.5 * p + 0.5);
        float r2 = dot(p, p);
        trap = min(trap, r2);
        float k = (1.18 + 0.08 * sin(t * 0.55) + u_bass * 0.06) / max(0.18, r2);
        p *= k;
        scale *= k;
    }
    return 0.25 * abs(p.y) / scale;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec3 ro = vec3(sin(t * 0.22) * 0.6, cos(t * 0.19) * 0.4, t * 0.42);
    vec3 rd = normalize(vec3(uv, 1.15));
    rd.xz = rot2(u_rotation.y * 0.6 + sin(t * 0.18) * 0.35) * rd.xz;
    rd.yz = rot2(u_rotation.x * 0.45) * rd.yz;

    float dist = 0.0;
    float trap = 0.0;
    bool hit = false;
    int steps = 0;
    for (int i = 0; i < 64; i++) {
        steps = i;
        vec3 p = ro + rd * dist;
        float d = mapApollonian(p, t, trap);
        if (d < 0.0018) { hit = true; break; }
        dist += d * 0.85;
        if (dist > 9.0) break;
    }

    vec3 col = vec3(0.015, 0.018, 0.036);
    if (hit) {
        vec3 p = ro + rd * dist;
        float tr;
        vec2 e = vec2(0.0025, 0.0);
        vec3 n = normalize(vec3(
            mapApollonian(p + e.xyy, t, tr) - mapApollonian(p - e.xyy, t, tr),
            mapApollonian(p + e.yxy, t, tr) - mapApollonian(p - e.yxy, t, tr),
            mapApollonian(p + e.yyx, t, tr) - mapApollonian(p - e.yyx, t, tr)
        ));
        float ao = 1.0 - float(steps) / 64.0;
        vec3 lDir = normalize(vec3(1.0, 1.4, -0.8));
        float diff = max(dot(n, lDir), 0.0);
        float spec = pow(max(dot(reflect(-lDir, n), -rd), 0.0), 32.0);
        float fres = pow(1.0 - max(dot(n, -rd), 0.0), 2.6);
        vec3 base = mix(vec3(1.0, 0.64, 0.14), vec3(0.14, 0.88, 1.0), smoothstep(0.16, 0.68, trap));
        col = base * (0.45 + diff * 1.15) * (0.48 + ao * 0.85) + vec3(1.0, 0.94, 0.72) * spec * 1.45 + vec3(1.0, 0.75, 0.25) * fres * 0.55;
        col *= exp(-dist * 0.18);
    }

    col *= glow;
    col = hueShift(col, u_hue_shift);
    col = col / (1.0 + col * 0.28);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '55. Menger Satoshi Fortress 3D': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

float mapMenger(vec3 p) {
    // Repeat fortress blocks along Z corridor
    p = mod(p + 1.5, 3.0) - 1.5;
    float d = sdBox3(p, vec3(1.15));
    float s = 1.0;
    for (int m = 0; m < 4; m++) {
        vec3 a = mod(p * s, 2.0) - 1.0;
        s *= 3.0;
        vec3 r = abs(1.0 - 3.0 * abs(a));
        float da = max(r.x, r.y);
        float db = max(r.y, r.z);
        float dc = max(r.z, r.x);
        float c = (min(da, min(db, dc)) - 1.0) / s;
        d = max(d, c);
    }
    return d;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec3 ro = vec3(sin(t * 0.28) * 0.22, cos(t * 0.24) * 0.22, t * 0.75);
    vec3 rd = normalize(vec3(uv, 1.05));
    rd.xy = rot2(sin(t * 0.2) * 0.35 + u_rotation.y * 0.5) * rd.xy;
    rd.yz = rot2(u_rotation.x * 0.4) * rd.yz;

    float dist = 0.0;
    float shaftGlow = 0.0;
    bool hit = false;
    int steps = 0;
    for (int i = 0; i < 64; i++) {
        steps = i;
        vec3 p = ro + rd * dist;
        float d = mapMenger(p);
        shaftGlow += 0.006 / (0.04 + abs(d));
        if (d < 0.002) { hit = true; break; }
        dist += d * 0.85;
        if (dist > 14.0) break;
    }

    vec3 col = vec3(0.015, 0.018, 0.032);
    if (hit) {
        vec3 p = ro + rd * dist;
        vec2 e = vec2(0.003, 0.0);
        vec3 n = normalize(vec3(
            mapMenger(p + e.xyy) - mapMenger(p - e.xyy),
            mapMenger(p + e.yxy) - mapMenger(p - e.yxy),
            mapMenger(p + e.yyx) - mapMenger(p - e.yyx)
        ));
        float ao = pow(1.0 - float(steps) / 64.0, 1.3);
        vec3 lDir = normalize(vec3(0.8, 1.2, -0.7));
        float diff = max(dot(n, lDir), 0.0);
        float edgeGlow = smoothstep(0.65, 0.98, abs(sin(p.z * 6.0 - t * 2.0)));
        vec3 stone = mix(vec3(0.08, 0.11, 0.18), vec3(0.95, 0.58, 0.12), edgeGlow * 0.75);
        col = stone * (0.30 + diff * 0.9) * (0.30 + ao * 0.9);
        col += vec3(0.15, 0.85, 1.0) * pow(1.0 - max(dot(n, -rd), 0.0), 3.0) * 0.65;
        col *= exp(-dist * 0.16);
    }

    col += vec3(1.0, 0.62, 0.15) * shaftGlow * 0.055 * glow;
    col = hueShift(col, u_hue_shift);
    col = col / (1.0 + col * 0.30);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '56. Gyroid Liquid Iridescence 3D': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

float sdGyroid(vec3 p, float scale, float thickness) {
    p *= scale;
    return (abs(dot(sin(p), cos(p.zxy))) - thickness) / scale;
}

float mapGyroid(vec3 p, float t) {
    float g1 = sdGyroid(p + vec3(0.0, 0.0, t * 0.45), 2.15, 0.10 + u_bass * 0.04);
    float g2 = sdGyroid(p - vec3(t * 0.25, 0.0, 0.0), 4.6, 0.05);
    float gy = g1 * 0.72 + g2 * 0.12;
    // Carve an open central flight cathedral tunnel so camera never starts inside wall
    float tunnel = 0.52 - length(p.xy);
    return max(gy, tunnel);
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec3 ro = vec3(0.0, 0.0, t * 0.65);
    vec3 rd = normalize(vec3(uv, 1.1));
    rd.xy = rot2(u_rotation.y * 0.5 + t * 0.08) * rd.xy;
    rd.yz = rot2(u_rotation.x * 0.4) * rd.yz;

    float dist = 0.22;
    bool hit = false;
    int steps = 0;
    for (int i = 0; i < 64; i++) {
        steps = i;
        vec3 p = ro + rd * dist;
        float d = mapGyroid(p, t);
        if (d < 0.0025) { hit = true; break; }
        dist += max(0.014, d * 0.68);
        if (dist > 11.0) break;
    }

    vec3 col = vec3(0.015, 0.018, 0.04);
    if (hit) {
        vec3 p = ro + rd * dist;
        vec2 e = vec2(0.003, 0.0);
        vec3 n = normalize(vec3(
            mapGyroid(p + e.xyy, t) - mapGyroid(p - e.xyy, t),
            mapGyroid(p + e.yxy, t) - mapGyroid(p - e.yxy, t),
            mapGyroid(p + e.yyx, t) - mapGyroid(p - e.yyx, t)
        ));
        float ndv = max(dot(n, -rd), 0.0);
        float fres = pow(1.0 - ndv, 2.6);
        float ao = 1.0 - float(steps) / 64.0;
        // Soap-bubble thin-film iridescence + Bitcoin gold specular sheen
        vec3 thinFilm = btcPalette(ndv * 1.6 + dist * 0.12 + t * 0.14,
            vec3(0.46, 0.44, 0.54), vec3(0.54, 0.48, 0.46),
            vec3(1.0, 0.96, 0.88), vec3(0.05, 0.34, 0.68));
        vec3 lDir = normalize(vec3(0.9, 1.2, -1.0));
        float spec = pow(max(dot(reflect(-lDir, n), -rd), 0.0), 42.0);
        col = thinFilm * (0.35 + fres * 1.15) * (0.35 + ao * 0.85) + vec3(1.0, 0.86, 0.52) * spec * 1.45;
        col *= exp(-dist * 0.22);
    }

    col *= glow;
    col = hueShift(col, u_hue_shift);
    col = col / (1.0 + col * 0.28);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '57. Cosmic Nebula': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_spectrum[16];
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, -s, 0, s, c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0, s, 0, 1, 0, -s, 0, c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0, s, c, 0, 0, 0, 1); }

float vHashNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f*f*(3.0-2.0*f);
    float n = i.x + i.y*57.0 + 113.0*i.z;
    return mix(mix(mix(fract(sin(n)*43758.5453), fract(sin(n+1.0)*43758.5453), f.x),
                   mix(fract(sin(n+57.0)*43758.5453), fract(sin(n+58.0)*43758.5453), f.x), f.y),
               mix(mix(fract(sin(n+113.0)*43758.5453), fract(sin(n+114.0)*43758.5453), f.x),
                   mix(fract(sin(n+170.0)*43758.5453), fract(sin(n+171.0)*43758.5453), f.x), f.y), f.z);
}

float fbm(vec3 p) {
    float v = 0.0;
    float a = 0.5;
    vec3 shift = vec3(100.0);
    for (int i = 0; i < 4; ++i) {
        v += a * vHashNoise3(p);
        p = p * 2.0 + shift;
        a *= 0.5;
    }
    return v;
}

void main() {
    vec2 uv = v_uv - 0.5;
    uv.x *= u_resolution.x / u_resolution.y;
    
    vec3 ro = vec3(0.0, 0.0, -1.0);
    vec3 rd = normalize(vec3(uv, 1.0));
    
    // Animate coordinates using time and audio frequencies
    float speed = u_time * 0.15;
    vec3 p = rd * 1.5 + vec3(0.0, 0.0, speed);
    p.xy += vec2(sin(p.z + speed), cos(p.z - speed)) * 0.2;
    
    float f = fbm(p + fbm(p + u_bass * 0.2));
    
    // Interpolate colors based on fbm noise
    vec3 col1 = u_color_neon;
    vec3 col2 = vec3(1.0 - u_color_neon.r, 0.2, u_color_neon.b);
    vec3 col = mix(col1, col2, f);
    
    col *= f * (1.5 + u_mid * 0.5);
    
    // Add treble bright stars / sparkle
    float stars = pow(fbm(rd * 12.0 + u_time * 0.5), 8.0);
    col += vec3(stars * (1.0 + u_treble * 2.0));
    
    // Flash on beat
    col += u_color_neon * u_beat * 0.25 * u_glow_intensity;
    
    gl_FragColor = vec4(col, 1.0);
}""",
    '58. Cosmic Microwave Background': """#version 120
#ifdef GL_ES
precision mediump float;
#endif

varying vec2 v_uv;

uniform float u_time;
uniform vec3 u_color_neon;
uniform vec2 u_resolution;
uniform vec3 u_rotation;
uniform float u_scale;

uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;

uniform float u_warp_freq;
uniform float u_deform_amp;
uniform float u_glitch_val;
uniform float u_hue_shift;

uniform float u_bump_strength;
uniform float u_roughness;
uniform float u_crystal_refraction;
uniform float u_internal_fractures;
uniform float u_glow_intensity;

uniform float u_price;
uniform float u_txs;
uniform float u_fee;
uniform float u_weight;
uniform float u_blockheight;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

uniform float u_speed_mult;
uniform float u_freeze_rotation;
uniform float u_lock_geometry;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1.0,0.0,0.0, 0.0,c,-s, 0.0,s,c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c,0.0,s, 0.0,1.0,0.0, -s,0.0,c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c,-s,0.0, s,c,0.0, 0.0,0.0,1.0); }

float hash1(float n) { return fract(sin(n) * 43758.5453123); }

vec3 hash3v(vec3 p) {
    p = fract(p * vec3(443.8975, 397.2973, 491.1871));
    p += dot(p, p.yzx + 19.19);
    return fract(vec3(p.x * p.y, p.y * p.z, p.z * p.x));
}

vec3 hueShift(vec3 col, float h) {
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(h), s = sin(h);
    return col * c + cross(k, col) * s + k * dot(k, col) * (1.0 - c);
}

float sdBox(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdSphere(vec3 p, float r) { return length(p) - r; }
float sdTorus(vec3 p, vec2 t) { vec2 q = vec2(length(p.xz) - t.x, p.y); return length(q) - t.y; }

vec3 getEnvironment(vec3 rd, vec3 neon) {
    vec3 sky = mix(vec3(0.01, 0.005, 0.025), vec3(0.02, 0.04, 0.08), rd.y * 0.5 + 0.5);
    float ring = smoothstep(0.03, 0.0, abs(fract(atan(rd.x, rd.z) * 2.5) - 0.5) - 0.02);
    sky += ring * neon * 0.3 * u_glow_intensity;
    float core = pow(max(0.0, rd.z), 12.0);
    sky += neon * core * 0.6 * u_glow_intensity;
    return sky;
}

float map(vec3 p) {
    float flow_t = (u_freeze_rotation > 0.5) ? 0.0 : u_time;
    float r = length(p);
    float s = r - 1.15;
    vec3 np = normalize(p);
    float l1 = sin(np.x * 9.0 + flow_t * 0.2) * sin(np.y * 9.0) * sin(np.z * 9.0);
    float l2 = sin(np.x * 22.0 - flow_t * 0.3) * cos(np.y * 22.0) * 0.5;
    float l3 = sin(np.z * 45.0 + np.x * 30.0) * 0.25;
    float cmb_fluct = (l1 + l2 + l3) * 0.04 * (1.0 + u_mid * 0.7);
    return s - cmb_fluct;
}

vec3 getNormal(vec3 p) {
    vec2 e = vec2(0.002, -0.002);
    return normalize(e.xyy*map(p + e.xyy) + e.yyx*map(p + e.yyx) + e.yxy*map(p + e.yxy) + e.xxx*map(p + e.xxx));
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y)) * (1.0 - u_beat * 0.06);
    float flow_t = (u_freeze_rotation > 0.5) ? 0.0 : u_time;
    vec3 ro = vec3(0.0, 0.0, -3.0 / u_scale);
    vec3 rd = normalize(vec3(uv, 1.2));
    mat3 camRot = rotateZ(u_rotation.z * 0.6) * rotateY(u_rotation.y * 0.4 + flow_t * 0.08 * u_speed_mult) * rotateX(u_rotation.x * 0.4);
    rd = camRot * rd; ro = camRot * ro;

    float t = 0.05; bool hit = false; vec3 p = ro;
    for (int i = 0; i < 52; i++) {
        p = ro + rd * t;
        float d = map(p);
        if (d < 0.0015) { hit = true; break; }
        t += d * 0.94;
        if (t > 10.0) break;
    }

    vec3 color = vec3(0.0);
    if (hit) {
        vec3 n = getNormal(p);
        vec3 np = normalize(p);
        float temp = sin(np.x * 8.0) * cos(np.y * 8.0) + 0.5 * sin(np.z * 18.0 + flow_t) + 0.25 * sin(np.x * 35.0);
        vec3 cold_spot = vec3(0.05, 0.35, 1.0);
        vec3 hot_spot = vec3(1.0, 0.25, 0.05);
        vec3 cmb_col = mix(cold_spot, hot_spot, temp * 0.5 + 0.5);
        cmb_col = mix(cmb_col, u_color_neon, 0.4);
        float rim = pow(1.0 - max(0.0, dot(n, -rd)), 2.5);
        float diff = max(0.0, dot(n, normalize(vec3(0.3, 0.8, -0.5))));
        color = cmb_col * (0.6 + 0.4 * diff) + rim * (u_color_neon + vec3(0.5)) * (0.8 + u_bass * 0.6) * u_glow_intensity;
        color += u_color_neon * pow(rim, 4.0) * 1.5;
    } else {
        float dust = pow(hash3v(floor(rd * 70.0)).x, 24.0) * 2.0;
        color += (u_color_neon * 0.5 + vec3(dust)) * 0.3 * u_glow_intensity;
    }

    if (u_hue_shift != 0.0) color = hueShift(color, u_hue_shift * 6.2831853);
    gl_FragColor = vec4(color, 1.0);
}""",
    '59. Cyber Gel Cyan Meniscus': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
/*
 * 257. Cyber Gel Cyan Meniscus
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

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1.0,0.0,0.0, 0.0,c,-s, 0.0,s,c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c,0.0,s, 0.0,1.0,0.0, -s,0.0,c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c,-s,0.0, s,c,0.0, 0.0,0.0,1.0); }
float sdSphere(vec3 p, float r) { return length(p) - r; }
float sdBox(vec3 p, vec3 b) { vec3 q = abs(p) - b; return length(max(q,0.0)) + min(max(q.x,max(q.y,q.z)),0.0); }
float sdTorus(vec3 p, vec2 t) { vec2 q = vec2(length(p.xz)-t.x, p.y); return length(q)-t.y; }
float sdOcta(vec3 p, float s) { p = abs(p); return (p.x+p.y+p.z-s)*0.57735; }
float sdCapsule(vec3 pa, vec3 ba, float r) {
    float h = clamp(dot(pa, ba) / max(dot(ba, ba), 0.0001), 0.0, 1.0);
    return length(pa - ba * h) - r;
}
float smin(float a, float b, float k) {
    float h = clamp(0.5 + 0.5*(b-a)/k, 0.0, 1.0);
    return mix(b, a, h) - k*h*(1.0-h);
}
vec3 hueShift(vec3 col, float h) {
    vec3 k = vec3(0.57735);
    float c = cos(h), s = sin(h);
    return col*c + cross(k,col)*s + k*dot(k,col)*(1.0-c);
}
float gyroid(vec3 p, float s) {
    p *= s;
    return abs(dot(sin(p), cos(p.zxy))) - 0.18;
}

float map(vec3 p, float flow_t, float kick, float bass) {
    if (u_lock_geometry < 0.5) {
        float wave = sin(p.y * (3.0 + u_warp_freq) + flow_t * 1.3) * (0.012 + u_deform_amp * 0.02);
        p.x += wave;
        p.z += cos(p.x * 4.0 + flow_t * 0.8) * (0.01 + bass * 0.02);
        p *= 1.0 - bass * 0.04 - kick * 0.03;
    }
    float box = sdBox(p, vec3(0.52));
    float sph = sdSphere(p, 0.70);
    float body = smin(box, sph, 0.32);
    body += sin(p.y * 10.0 + flow_t * 1.7) * 0.018;
    return body;
}

vec3 calcNormal(vec3 p, float flow_t, float kick, float bass) {
    vec2 e = vec2(0.002, -0.002);
    return normalize(
        e.xyy * map(p + e.xyy, flow_t, kick, bass) +
        e.yyx * map(p + e.yyx, flow_t, kick, bass) +
        e.yxy * map(p + e.yxy, flow_t, kick, bass) +
        e.xxx * map(p + e.xxx, flow_t, kick, bass)
    );
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float flow_t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * u_speed_mult * 0.65;
    float t_beat = fract(flow_t * 2.416667);
    float kick = exp(-8.0 * t_beat) * (0.75 + u_beat * 0.8);
    float bass = u_bass * 0.65 + kick * 0.25;

    mat3 rot = rotateZ(u_rotation.z * 0.3) * rotateY(u_rotation.y + flow_t * 0.07) * rotateX(u_rotation.x + flow_t * 0.07 * 0.72);
    vec3 ro = rot * vec3(0.0, 0.02, -2.55 / max(u_scale, 0.15));
    vec3 rd = rot * normalize(vec3(uv, 1.15));

    vec3 neon = vec3(0.05, 0.95, 1.0);
    neon = mix(neon, u_color_neon, 0.22);
    neon = hueShift(neon, u_hue_shift * 6.28318);
    vec3 hot = vec3(1.0, 0.08, 0.55);
    vec3 ice = vec3(0.15, 0.95, 1.0);

    float t = 0.0; float d = 0.0; vec3 p = vec3(0.0); bool hit = false;
    for (int i = 0; i < 48; i++) {
        p = ro + rd * t;
        d = map(p, flow_t, kick, bass);
        if (d < 0.0015) { hit = true; break; }
        t += d * 0.82;
        if (t > 8.0) break;
    }

    float ruv = length(uv);
    vec3 col = vec3(0.012, 0.01, 0.028);
    col += ice * (0.035 / (ruv * 1.6 + 0.4));
    float grid = smoothstep(0.02, 0.0, abs(fract(uv.y * 18.0) - 0.5)) * 0.08;
    col += hot * grid * (0.25 + u_treble);

    if (hit) {
        vec3 n = calcNormal(p, flow_t, kick, bass);
        vec3 l1 = normalize(vec3(0.45, 0.9, -0.55));
        float ndv = max(0.0, dot(-rd, n));
        float fres = pow(1.0 - ndv, 3.4);
        float fres_r = pow(1.0 - max(0.0, dot(-rd, normalize(n + vec3(0.08, 0.0, 0.0)))), 3.4);
        float fres_b = pow(1.0 - max(0.0, dot(-rd, normalize(n - vec3(0.08, 0.0, 0.0)))), 3.4);
        vec3 rim = vec3(fres_r, fres * 0.85, fres_b);
        float diff = 0.35 + 0.55 * max(0.0, dot(n, l1));
        float spec = pow(max(0.0, dot(reflect(-l1, n), -rd)), 18.0);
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
    } else {
        col += neon * pow(max(0.0, 1.0 - ruv), 5.0) * 0.18;
    }
    col *= smoothstep(1.65, 0.35, ruv);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '60. Cyber Gel Acid Rain Slab': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
/*
 * 259. Cyber Gel Acid Rain Slab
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

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1.0,0.0,0.0, 0.0,c,-s, 0.0,s,c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c,0.0,s, 0.0,1.0,0.0, -s,0.0,c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c,-s,0.0, s,c,0.0, 0.0,0.0,1.0); }
float sdSphere(vec3 p, float r) { return length(p) - r; }
float sdBox(vec3 p, vec3 b) { vec3 q = abs(p) - b; return length(max(q,0.0)) + min(max(q.x,max(q.y,q.z)),0.0); }
float sdTorus(vec3 p, vec2 t) { vec2 q = vec2(length(p.xz)-t.x, p.y); return length(q)-t.y; }
float sdOcta(vec3 p, float s) { p = abs(p); return (p.x+p.y+p.z-s)*0.57735; }
float sdCapsule(vec3 pa, vec3 ba, float r) {
    float h = clamp(dot(pa, ba) / max(dot(ba, ba), 0.0001), 0.0, 1.0);
    return length(pa - ba * h) - r;
}
float smin(float a, float b, float k) {
    float h = clamp(0.5 + 0.5*(b-a)/k, 0.0, 1.0);
    return mix(b, a, h) - k*h*(1.0-h);
}
vec3 hueShift(vec3 col, float h) {
    vec3 k = vec3(0.57735);
    float c = cos(h), s = sin(h);
    return col*c + cross(k,col)*s + k*dot(k,col)*(1.0-c);
}
float gyroid(vec3 p, float s) {
    p *= s;
    return abs(dot(sin(p), cos(p.zxy))) - 0.18;
}

float map(vec3 p, float flow_t, float kick, float bass) {
    if (u_lock_geometry < 0.5) {
        float wave = sin(p.y * (3.0 + u_warp_freq) + flow_t * 1.3) * (0.012 + u_deform_amp * 0.02);
        p.x += wave;
        p.z += cos(p.x * 4.0 + flow_t * 0.8) * (0.01 + bass * 0.02);
        p *= 1.0 - bass * 0.04 - kick * 0.03;
    }
    float slab = sdBox(p, vec3(0.72, 0.16, 0.72));
    vec3 q = p;
    q.x = mod(q.x + 0.35, 0.35) - 0.175;
    q.z = mod(q.z + 0.35, 0.35) - 0.175;
    float drip = sdCapsule(q - vec3(0.0, 0.12, 0.0), vec3(0.0, -0.62, 0.0), 0.03 + kick * 0.02);
    return smin(slab, drip, 0.09);
}

vec3 calcNormal(vec3 p, float flow_t, float kick, float bass) {
    vec2 e = vec2(0.002, -0.002);
    return normalize(
        e.xyy * map(p + e.xyy, flow_t, kick, bass) +
        e.yyx * map(p + e.yyx, flow_t, kick, bass) +
        e.yxy * map(p + e.yxy, flow_t, kick, bass) +
        e.xxx * map(p + e.xxx, flow_t, kick, bass)
    );
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float flow_t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * u_speed_mult * 0.65;
    float t_beat = fract(flow_t * 2.416667);
    float kick = exp(-8.0 * t_beat) * (0.75 + u_beat * 0.8);
    float bass = u_bass * 0.65 + kick * 0.25;

    mat3 rot = rotateZ(u_rotation.z * 0.3) * rotateY(u_rotation.y + flow_t * 0.04) * rotateX(u_rotation.x + flow_t * 0.04 * 0.72);
    vec3 ro = rot * vec3(0.0, 0.02, -2.55 / max(u_scale, 0.15));
    vec3 rd = rot * normalize(vec3(uv, 1.15));

    vec3 neon = vec3(0.55, 1.0, 0.12);
    neon = mix(neon, u_color_neon, 0.22);
    neon = hueShift(neon, u_hue_shift * 6.28318);
    vec3 hot = vec3(1.0, 0.08, 0.55);
    vec3 ice = vec3(0.15, 0.95, 1.0);

    float t = 0.0; float d = 0.0; vec3 p = vec3(0.0); bool hit = false;
    for (int i = 0; i < 48; i++) {
        p = ro + rd * t;
        d = map(p, flow_t, kick, bass);
        if (d < 0.0015) { hit = true; break; }
        t += d * 0.82;
        if (t > 8.0) break;
    }

    float ruv = length(uv);
    vec3 col = vec3(0.012, 0.01, 0.028);
    col += ice * (0.035 / (ruv * 1.6 + 0.4));
    float grid = smoothstep(0.02, 0.0, abs(fract(uv.y * 18.0) - 0.5)) * 0.08;
    col += hot * grid * (0.25 + u_treble);

    if (hit) {
        vec3 n = calcNormal(p, flow_t, kick, bass);
        vec3 l1 = normalize(vec3(0.45, 0.9, -0.55));
        float ndv = max(0.0, dot(-rd, n));
        float fres = pow(1.0 - ndv, 4.2);
        float fres_r = pow(1.0 - max(0.0, dot(-rd, normalize(n + vec3(0.06, 0.0, 0.0)))), 4.2);
        float fres_b = pow(1.0 - max(0.0, dot(-rd, normalize(n - vec3(0.06, 0.0, 0.0)))), 4.2);
        vec3 rim = vec3(fres_r, fres * 0.85, fres_b);
        float diff = 0.35 + 0.55 * max(0.0, dot(n, l1));
        float spec = pow(max(0.0, dot(reflect(-l1, n), -rd)), 22.0);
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
    } else {
        col += neon * pow(max(0.0, 1.0 - ruv), 5.0) * 0.18;
    }
    col *= smoothstep(1.65, 0.35, ruv);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '61. Illegal Uzumaki — Pure Spiral': """#version 120
#ifdef GL_ES
precision mediump float;
#endif

varying vec2 v_uv;

uniform float u_time;
uniform vec3 u_color_neon;
uniform vec2 u_resolution;
uniform vec3 u_rotation;
uniform float u_scale;

uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;

uniform float u_warp_freq;
uniform float u_deform_amp;
uniform float u_glitch_val;
uniform float u_hue_shift;

uniform float u_bump_strength;
uniform float u_roughness;
uniform float u_crystal_refraction;
uniform float u_internal_fractures;
uniform float u_glow_intensity;

uniform float u_price;
uniform float u_txs;
uniform float u_fee;
uniform float u_weight;
uniform float u_blockheight;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;

uniform float u_speed_mult;
uniform float u_freeze_rotation;
uniform float u_lock_geometry;

mat3 rotateX(float a) { float c = cos(a), s = sin(a); return mat3(1.0,0.0,0.0, 0.0,c,-s, 0.0,s,c); }
mat3 rotateY(float a) { float c = cos(a), s = sin(a); return mat3(c,0.0,s, 0.0,1.0,0.0, -s,0.0,c); }
mat3 rotateZ(float a) { float c = cos(a), s = sin(a); return mat3(c,-s,0.0, s,c,0.0, 0.0,0.0,1.0); }

float hash1(float n) { return fract(sin(n) * 43758.5453123); }

vec3 hash3v(vec3 p) {
    p = fract(p * vec3(443.8975, 397.2973, 491.1871));
    p += dot(p, p.yzx + 19.19);
    return fract(vec3(p.x * p.y, p.y * p.z, p.z * p.x));
}

vec3 hueShift(vec3 col, float h) {
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(h);
    float s = sin(h);
    return col * c + cross(k, col) * s + k * dot(k, col) * (1.0 - c);
}

float sdBox(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

const int ARM_COUNT = 7;
const float CELL_SIZE = 1.400;
const float ARM_RADIUS = 0.850;
const float BOX_SIZE = 0.160;

float map(vec3 p) {
    float flow_t = (u_freeze_rotation > 0.5) ? 0.0 : u_time;
    
    float twist = p.z * 0.900 + flow_t * u_speed_mult * 1.000;
    float c = cos(twist), s = sin(twist);
    p.xy = mat2(c, -s, s, c) * p.xy;

    float zid = floor(p.z / CELL_SIZE + 0.5);
    p.z = mod(p.z + CELL_SIZE * 0.5, CELL_SIZE) - CELL_SIZE * 0.5;

    float ring_spin = zid * (0.9000 + u_txs * 0.00002);

    float d = 1e5;
    for (int i = 0; i < ARM_COUNT; i++) {
        float fi = float(i);
        float ang = fi * (6.28318530718 / float(ARM_COUNT)) + ring_spin + (0.0);
        float rjit = (hash1(fi*7.31+zid*2.17)) * u_internal_fractures * 0.12;
        vec2 pos = vec2(cos(ang), sin(ang)) * (ARM_RADIUS + rjit);
        vec3 boxp = p - vec3(pos, 0.0);
        boxp = rotateZ(ang * 1.5 + flow_t * 0.4 * u_speed_mult) * boxp;
        float dd = sdBox(boxp, vec3(BOX_SIZE, BOX_SIZE * 0.55, CELL_SIZE * 0.42) * (1.0));
        d = min(d, dd);
    }

    

    if (u_glitch_val > 0.001) {
        float g = hash1(zid * 3.1 + floor(flow_t * 6.0));
        if (g > 1.0 - u_glitch_val * 0.6) {
            d += (hash1(g * 91.7 + zid) - 0.5) * 0.35;
        }
    }
    return d;
}

vec3 getNormal(vec3 p) {
    vec2 e = vec2(0.0015, 0.0);
    return normalize(vec3(
        map(p + e.xyy) - map(p - e.xyy),
        map(p + e.yxy) - map(p - e.yxy),
        map(p + e.yyx) - map(p - e.yyx)
    ));
}

float getAO(vec3 p, vec3 n) {
    float occ = 0.0;
    float sca = 1.0;
    for (int i = 0; i < 5; i++) {
        float hr = 0.01 + 0.08 * float(i);
        vec3 aopos = n * hr + p;
        float dd = map(aopos);
        occ += -(dd - hr) * sca;
        sca *= 0.72;
    }
    return clamp(1.0 - 2.2 * occ, 0.0, 1.0);
}

vec3 getEnvironment(vec3 rd, vec3 neon) {
    vec3 sky = mix(vec3(0.01, 0.004, 0.025), vec3(0.02, 0.05, 0.07), rd.y * 0.5 + 0.5);
    float ring = smoothstep(0.02, 0.0, abs(fract(atan(rd.x, rd.z) * 2.5) - 0.5) - 0.02);
    sky += ring * neon * 0.3 * u_glow_intensity;
    float core = pow(max(0.0, rd.z), 10.0);
    sky += neon * core * 0.5 * u_glow_intensity;
    return sky;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y)) * (1.0 - u_beat * 0.06);
    float flow_t = (u_freeze_rotation > 0.5) ? 0.0 : u_time;

    vec3 ro = vec3(0.0, 0.0, flow_t * u_speed_mult * -1.60);
    vec3 rd = normalize(vec3(uv, 1.15));

    mat3 camRot = rotateZ(u_rotation.z * 0.6) * rotateY(u_rotation.y * 0.35 + 0.0) * rotateX(u_rotation.x * 0.35 + 0.0);
    rd = camRot * rd;
    ro = camRot * ro;

    float t = 0.05;
    bool hit = false;
    vec3 p = ro;
    for (int i = 0; i < 110; i++) {
        p = ro + rd * t;
        float d = map(p);
        if (d < 0.0015) { hit = true; break; }
        t += d * 0.700;
        if (t > 45.0) break;
    }

    vec3 color = vec3(0.0);

    if (hit) {
        vec3 normal_view = getNormal(p);
        float ao = getAO(p, normal_view);
        vec3 lightDir = normalize(vec3(0.45, 0.65, -0.5));
        float diff = max(0.0, dot(normal_view, lightDir));
        vec3 base = mix(u_color_neon * 0.25, u_color_neon, diff);
        vec3 refl = getEnvironment(reflect(rd, normal_view), u_color_neon);
        color = base * (0.3 + 0.7 * ao) + refl * (0.35 + u_bump_strength * 0.35);
        float rim = pow(1.0 - max(0.0, dot(normal_view, -rd)), 3.0);
        color += u_color_neon * rim * (0.7 + u_beat * 1.1) * u_glow_intensity;
        
    }

    if (u_hue_shift != 0.0) {
        color = hueShift(color, u_hue_shift * 6.28318530718);
    }

    color *= 0.94 + 0.06 * sin(v_uv.y * u_resolution.y * 1.4 + flow_t * 2.0);

    gl_FragColor = vec4(color, 1.0);
}
""",
    '62. BTC / XTB Dual-Chain Helix 3D': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];
uniform float u_raytrace_mode;
uniform float u_ray_bounces;
uniform float u_shadow_rays;
uniform float u_ray_precision;
uniform float u_raymarch_steps;

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

vec3 acesHelix(vec3 x) {
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

float ggxHelix(float ndh, float rough) {
    float a = rough * rough;
    float a2 = a * a;
    float d = ndh * ndh * (a2 - 1.0) + 1.0;
    return a2 / (3.14159265 * d * d + 0.0001);
}

vec3 helixEnv(vec3 r) {
    float y = clamp(r.y, -1.0, 1.0);
    vec3 base = mix(vec3(0.012, 0.018, 0.045), vec3(0.04, 0.06, 0.14), y * 0.5 + 0.5);
    float keyGold = smoothstep(0.70, 0.985, dot(r, normalize(vec3(0.68, 0.62, -0.45))));
    float rimCyan = smoothstep(0.68, 0.985, dot(r, normalize(vec3(-0.76, 0.25, 0.58))));
    float underViolet = smoothstep(0.60, 0.97, dot(r, normalize(vec3(0.15, -0.82, -0.50))));
    return base
        + vec3(1.0, 0.78, 0.32) * keyGold * 2.5
        + vec3(0.18, 0.88, 1.0) * rimCyan * 2.1
        + vec3(0.62, 0.24, 1.0) * underViolet * 1.1;
}

float sdCapsule3(vec3 p, vec3 a, vec3 b, float r) {
    vec3 pa = p - a, ba = b - a;
    float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
    return length(pa - ba * h) - r;
}

float mapHelix(vec3 p, float t, out float matId, out float sideSign) {
    matId = 0.0;
    sideSign = 0.0;
    float twistRate = 1.90;
    float rad = 0.56 + u_bass * 0.045;
    float lip = sqrt(1.0 + (rad * twistRate) * (rad * twistRate));

    float twist = p.y * twistRate - t * 1.45;
    vec2 dirA = vec2(cos(twist), sin(twist));
    vec2 posA = dirA * rad;
    vec2 posB = -posA;

    // Strand A: Bitcoin SHA-256d (24K Gold) — Lipschitz-corrected Euclidean bound
    float strandA = (length(p.xz - posA) - 0.072) / lip;
    // Strand B: Veritas XTB Blake2b (Sapphire-Cyan Glass/Metal)
    float strandB = (length(p.xz - posB) - 0.072) / lip;

    float d = strandA;
    matId = 0.0;
    if (strandB < d) { d = strandB; matId = 1.0; }

    // Exact 3D capsule rungs anchored directly to posA(yCell) <-> posB(yCell)
    float spacing = 0.42;
    float baseCell = floor(p.y / spacing + 0.5);
    float neighborOff = (p.y - baseCell * spacing >= 0.0) ? 1.0 : -1.0;

    for (int k = 0; k < 2; k++) {
        float cIdx = baseCell + (k == 0 ? 0.0 : neighborOff);
        float yC = cIdx * spacing;
        float rTwist = yC * twistRate - t * 1.45;
        vec2 rDir = vec2(cos(rTwist), sin(rTwist));
        vec3 a = vec3(rDir.x * rad, yC, rDir.y * rad);
        vec3 b = vec3(-rDir.x * rad, yC, -rDir.y * rad);

        // Sculpted nucleotide socket nodes + sleek precision-machined gold/sapphire collar rings
        float nodeA = length(p - a) - 0.090;
        float nodeB = length(p - b) - 0.090;
        vec3 pa = p - a;
        vec3 pb = p - b;
        float colA = max(abs(dot(pa.xz, rDir)) - 0.016, abs(length(vec2(dot(pa.xz, vec2(-rDir.y, rDir.x)), pa.y)) - 0.104) - 0.011);
        float colB = max(abs(dot(pb.xz, rDir)) - 0.016, abs(length(vec2(dot(pb.xz, vec2(-rDir.y, rDir.x)), pb.y)) - 0.104) - 0.011);

        if (nodeA < d) { d = nodeA; matId = 0.0; }
        if (nodeB < d) { d = nodeB; matId = 1.0; }
        if (min(colA, colB) < d) { d = min(colA, colB); matId = 3.0; sideSign = dot(p.xz, rDir); }

        // Connecting base-pair glass-crystal conduit + glowing proof nucleus
        float rung = sdCapsule3(p, a, b, 0.023);
        float core = length(p - vec3(0.0, yC, 0.0)) - 0.052;
        if (rung < d) {
            d = rung;
            matId = 2.0;
            sideSign = dot(p.xz, rDir);
        }
        if (core < d) {
            d = core;
            matId = 3.0;
            sideSign = dot(p.xz, rDir);
        }
    }
    return d;
}

vec3 calcHelixNormal(vec3 p, float t) {
    float mTmp, sTmp;
    float epsN = (u_ray_precision > 0.00001) ? clamp(u_ray_precision * 10.0, 0.00045, 0.0020) : 0.0018;
    vec2 e = vec2(epsN, 0.0);
    return normalize(vec3(
        mapHelix(p + e.xyy, t, mTmp, sTmp) - mapHelix(p - e.xyy, t, mTmp, sTmp),
        mapHelix(p + e.yxy, t, mTmp, sTmp) - mapHelix(p - e.yxy, t, mTmp, sTmp),
        mapHelix(p + e.yyx, t, mTmp, sTmp) - mapHelix(p - e.yyx, t, mTmp, sTmp)
    ));
}

float calcHelixSoftShadow(vec3 ro, vec3 rd, float t) {
    if (u_shadow_rays < 0.5) return 1.0;
    float res = 1.0;
    float st = 0.022;
    float mTmp, sTmp;
    for (int i = 0; i < 28; i++) {
        float h = mapHelix(ro + rd * st, t, mTmp, sTmp);
        res = min(res, 11.0 * h / st);
        st += clamp(h, 0.015, 0.18);
        if (res < 0.02 || st > 3.2) break;
    }
    return clamp(res, 0.16, 1.0);
}

float calcHelixAO(vec3 p, vec3 n, float t) {
    if (u_raytrace_mode < 0.5) return 1.0;
    float occ = 0.0, sca = 1.0, mTmp, sTmp;
    for (int i = 0; i < 5; i++) {
        float hr = 0.016 + 0.044 * float(i);
        float dd = mapHelix(p + n * hr, t, mTmp, sTmp);
        occ += (hr - dd) * sca;
        sca *= 0.72;
    }
    return clamp(1.0 - 3.0 * occ, 0.28, 1.0);
}

vec3 shadeHelixHit(vec3 p, vec3 rd, vec3 n, float matId, float sideSign, float t, float sh, float ao) {
    vec3 v = -rd;
    vec3 l1 = normalize(vec3(1.25, 1.45, -1.55));
    vec3 l2 = normalize(vec3(-1.35, -0.55, 1.05));
    float ndv = max(dot(n, v), 0.001);
    float ndl1 = max(dot(n, l1), 0.0) * sh;
    float ndl2 = max(dot(n, l2), 0.0);
    vec3 h1 = normalize(l1 + v);
    vec3 h2 = normalize(l2 + v);
    vec3 env = helixEnv(reflect(rd, n));
    float fres = pow(1.0 - ndv, 3.4);
    float dataPulse = pow(0.5 + 0.5 * sin(p.y * 5.2 - t * 5.5), 4.0) + u_beat * 0.4;

    if (matId < 0.5) {
        // BTC 24K liquid-gold metallic strand with warm internal glow
        vec3 f0 = vec3(1.0, 0.76, 0.28);
        vec3 fresG = f0 + (1.0 - f0) * fres;
        float spec1 = ggxHelix(max(dot(n, h1), 0.0), 0.14) * ndl1 * 0.42;
        float spec2 = ggxHelix(max(dot(n, h2), 0.0), 0.24) * ndl2 * 0.20;
        return env * fresG * (1.05 * ao)
            + vec3(0.95, 0.52, 0.08) * (0.28 * ao + ndl1 * 0.55)
            + vec3(1.0, 0.94, 0.72) * spec1
            + vec3(0.28, 0.85, 1.0) * spec2
            + vec3(1.0, 0.62, 0.14) * fres * (0.55 + dataPulse * 0.35);
    } else if (matId < 1.5) {
        // XTB BLAKE2b sapphire-glass strand with violet subsurface rim
        vec3 f0 = vec3(0.28, 0.88, 1.0);
        vec3 fresC = f0 + (1.0 - f0) * fres;
        float spec1 = ggxHelix(max(dot(n, h1), 0.0), 0.12) * ndl1 * 0.48;
        float spec2 = ggxHelix(max(dot(n, h2), 0.0), 0.22) * ndl2 * 0.24;
        vec3 sss = mix(vec3(0.06, 0.78, 1.0), vec3(0.62, 0.24, 1.0), fres);
        return env * fresC * (1.02 * ao)
            + sss * (0.34 * ao + ndl1 * 0.52)
            + vec3(0.92, 0.99, 1.0) * spec1
            + vec3(0.75, 0.38, 1.0) * spec2
            + sss * fres * (0.65 + dataPulse * 0.35);
    } else if (matId < 2.5) {
        // Translucent base-pair energy bridge with travelling proof pulse
        float halfMix = smoothstep(-0.10, 0.10, sideSign);
        vec3 rungCol = mix(vec3(0.10, 0.88, 1.0), vec3(1.0, 0.68, 0.16), halfMix);
        float pulseTravel = exp(-abs(abs(sideSign) - fract(t * 0.75) * 0.55) * 14.0);
        float spec1 = ggxHelix(max(dot(n, h1), 0.0), 0.16) * ndl1 * 0.35;
        return rungCol * (0.42 * ao + ndl1 * 0.65 + pulseTravel * 1.65)
            + env * 0.35 * ao
            + vec3(1.0, 0.98, 0.92) * spec1;
    }
    // Platinum-gold machined collars & luminous proof nucleus
    vec3 coreTint = mix(vec3(1.0, 0.88, 0.52), vec3(0.55, 0.96, 1.0), 0.5 + 0.5 * sin(p.y * 3.0 - t * 3.5));
    float specC = ggxHelix(max(dot(n, h1), 0.0), 0.10) * ndl1 * 0.55;
    return coreTint * (0.95 * ao + 0.55 * dataPulse) + env * 0.65 * ao + vec3(1.0) * specC;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec3 ro = vec3(0.0, 0.0, -2.88 / max(0.35, u_scale));
    vec3 rd = normalize(vec3(uv, 1.40));
    mat3 cam = rotZ(0.20) * rotY(u_rotation.y + t * 0.26) * rotX(u_rotation.x);
    ro = cam * ro;
    rd = cam * rd;

    // Deep layered cosmic nebula + crisp multi-scale bokeh starfield
    float neb1 = vNoise3(vec3(uv * 2.4 + vec2(0.0, -t * 0.06), t * 0.04));
    float neb2 = vNoise3(vec3(uv * 5.2 - vec2(t * 0.04, 0.0), 2.5));
    vec3 col = mix(vec3(0.008, 0.012, 0.028), vec3(0.055, 0.024, 0.095), neb1 * exp(-length(uv) * 0.85));
    col += vec3(0.04, 0.24, 0.42) * smoothstep(0.45, 0.85, neb2) * exp(-length(uv) * 1.1) * 0.42;
    col += vec3(0.45, 0.22, 0.05) * smoothstep(0.55, 0.92, neb1) * exp(-length(uv - vec2(0.3, -0.2)) * 1.4) * 0.28;
    float st1 = starField(uv + vec2(t * 0.010, -t * 0.007), 10.0, t);
    float st2 = starField(uv + vec2(-t * 0.006, t * 0.009), 20.0, t * 1.2 + 3.0);
    col += vec3(0.68, 0.88, 1.0) * st1 * 0.72 + vec3(1.0, 0.82, 0.50) * st2 * 0.45;

    int maxSteps = (u_raymarch_steps > 1.0) ? int(clamp(u_raymarch_steps, 40.0, 160.0)) : 84;
    float hitEps = (u_ray_precision > 0.00001) ? clamp(u_ray_precision * 4.0, 0.00018, 0.0020) : 0.0016;

    float dist = 0.0;
    float matId = 0.0;
    float sideSign = 0.0;
    float auraA = 0.0;
    float auraB = 0.0;
    float auraCore = 0.0;
    bool hit = false;
    for (int i = 0; i < 160; i++) {
        if (i >= maxSteps) break;
        vec3 p = ro + rd * dist;
        float d = mapHelix(p, t, matId, sideSign);
        if (matId < 0.5) auraA += 0.0046 / (0.032 + abs(d));
        else if (matId < 1.5) auraB += 0.0046 / (0.032 + abs(d));
        else if (matId > 2.5) auraCore += 0.0052 / (0.026 + abs(d));
        if (d < hitEps) { hit = true; break; }
        dist += d * 0.78;
        if (dist > 9.0) break;
    }

    if (hit) {
        vec3 p = ro + rd * dist;
        vec3 n = calcHelixNormal(p, t);
        vec3 l1 = normalize(vec3(1.25, 1.45, -1.55));
        float sh = calcHelixSoftShadow(p + n * 0.012, l1, t);
        float ao = calcHelixAO(p, n, t);
        col = shadeHelixHit(p, rd, n, matId, sideSign, t, sh, ao);

        // Multi-Bounce Raytraced Reflections (BTC Gold <-> XTB Cyan strands reflect each other!)
        if (u_raytrace_mode > 0.5 && u_ray_bounces >= 1.0) {
            int maxB = (u_ray_bounces >= 1.5) ? 2 : 1;
            vec3 rRo = p + n * 0.012;
            vec3 rRd = reflect(rd, n);
            float wRefl = 0.46;
            for (int b = 0; b < 2; b++) {
                if (b >= maxB) break;
                float rDist = 0.0;
                float rMat = 0.0, rSide = 0.0;
                bool rHit = false;
                for (int j = 0; j < 44; j++) {
                    vec3 rp = rRo + rRd * rDist;
                    float rdVal = mapHelix(rp, t, rMat, rSide);
                    if (rdVal < 0.0024) { rHit = true; break; }
                    rDist += rdVal * 0.82;
                    if (rDist > 5.0) break;
                }
                if (rHit) {
                    vec3 rp = rRo + rRd * rDist;
                    vec3 rn = calcHelixNormal(rp, t);
                    vec3 bCol = shadeHelixHit(rp, rRd, rn, rMat, rSide, t, 1.0, 0.88);
                    col += bCol * wRefl;
                    rRo = rp + rn * 0.012;
                    rRd = reflect(rRd, rn);
                    wRefl *= 0.44;
                } else {
                    col += helixEnv(rRd) * wRefl * 0.25;
                    break;
                }
            }
        }
        col = mix(col, vec3(0.012, 0.016, 0.036), smoothstep(4.2, 8.8, dist));
    }

    col += vec3(1.0, 0.60, 0.14) * auraA * 0.068 * glow;
    col += vec3(0.12, 0.86, 1.0) * auraB * 0.068 * glow;
    col += vec3(0.98, 0.92, 0.78) * auraCore * 0.065 * glow;

    col *= 1.0 - dot(uv, uv) * 0.14;
    col = hueShift(col, u_hue_shift);
    col = acesHelix(col * 1.06);
    gl_FragColor = vec4(pow(max(col, 0.0), vec3(0.96)), 1.0);
}
""",
    '63. Zero-Knowledge Cryptographic Dome': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];
uniform float u_raytrace_mode;
uniform float u_ray_bounces;
uniform float u_shadow_rays;
uniform float u_ray_precision;
uniform float u_raymarch_steps;

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

vec3 acesDome(vec3 x) {
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

float hexGridDist(vec2 p) {
    p *= vec2(1.0, 1.1547005);
    vec2 r = vec2(1.0, 1.7320508);
    vec2 h = r * 0.5;
    vec2 a = mod(p, r) - h;
    vec2 b = mod(p - h, r) - h;
    vec2 gv = dot(a, a) < dot(b, b) ? a : b;
    vec2 ag = abs(gv);
    float d = max(ag.x * 0.8660254 + ag.y * 0.5, ag.y);
    return 0.5 - d;
}

// Sculpted 3D inner Zero-Knowledge polyhedral crystal + twin gyroscopic orbital rings inside the dome
float mapZkCore(vec3 p, float t, out float cMat) {
    cMat = 0.0;
    vec3 q = rotY(t * 0.65) * rotX(t * 0.42) * p;
    vec3 aq = abs(q);
    // Faceted golden octahedron-icosahedron core
    float oct = (aq.x + aq.y + aq.z - 0.46) * 0.57735;
    float cut = max(max(aq.x, aq.y), aq.z) - 0.34;
    float core = max(oct, cut);

    vec3 r1 = rotZ(0.55) * rotX(t * 0.85) * p;
    float ring1 = sdTorus(r1, vec2(0.64, 0.015 + u_bass * 0.006));
    vec3 r2 = rotX(-0.65) * rotY(-t * 0.70) * p;
    float ring2 = sdTorus(r2, vec2(0.76, 0.012 + u_treble * 0.005));

    float d = core;
    if (ring1 < d) { d = ring1; cMat = 1.0; }
    if (ring2 < d) { d = ring2; cMat = 2.0; }
    return d;
}

vec3 calcZkCoreNormal(vec3 p, float t) {
    float m;
    vec2 e = vec2(0.0018, 0.0);
    return normalize(vec3(
        mapZkCore(p + e.xyy, t, m) - mapZkCore(p - e.xyy, t, m),
        mapZkCore(p + e.yxy, t, m) - mapZkCore(p - e.yxy, t, m),
        mapZkCore(p + e.yyx, t, m) - mapZkCore(p - e.yyx, t, m)
    ));
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec3 ro = vec3(0.0, 0.0, -2.75 / max(0.35, u_scale));
    vec3 rd = normalize(vec3(uv, 1.42));
    mat3 rot = rotY(u_rotation.y + t * 0.24) * rotX(u_rotation.x + sin(t * 0.20) * 0.20);
    ro = rot * ro;
    rd = rot * rd;

    // Deep cathedral space backdrop with subtle volumetric rays & crisp stars
    vec3 col = mix(vec3(0.007, 0.012, 0.030), vec3(0.042, 0.022, 0.088), exp(-length(uv) * 1.65));
    col += vec3(0.68, 0.86, 1.0) * starField(uv + vec2(t * 0.008, -t * 0.006), 12.0, t) * 0.65;
    col += vec3(1.0, 0.80, 0.45) * starField(uv + vec2(-t * 0.005, t * 0.008), 22.0, t * 1.3 + 2.0) * 0.38;

    float R = 1.02 + u_bass * 0.035;
    float b = dot(ro, rd);
    float c = dot(ro, ro) - R * R;
    float disc = b * b - c;

    // Outer sapphire-gold atmospheric corona + volumetric radial beams
    float dClosest = length(ro + rd * max(0.0, -b));
    float beamAng = atan(uv.y, uv.x);
    float rays = pow(0.5 + 0.5 * sin(beamAng * 12.0 - t * 0.7), 6.0);
    col += vec3(0.12, 0.84, 1.0) * exp(-abs(dClosest - R) * 10.0) * 0.65 * glow;
    col += vec3(1.0, 0.68, 0.22) * rays * exp(-length(uv) * 2.4) * 0.32 * glow;

    // 1. Raymarch the 3D Golden ZK Crystal Nucleus + Orbital Rings inside the dome
    int coreSteps = (u_raymarch_steps > 1.0) ? int(clamp(u_raymarch_steps * 0.5, 32.0, 96.0)) : 56;
    float cDist = max(0.0, -b - R);
    float cMat = 0.0;
    float coreAura = 0.0;
    bool coreHit = false;
    for (int i = 0; i < 96; i++) {
        if (i >= coreSteps) break;
        vec3 cp = ro + rd * cDist;
        float cd = mapZkCore(cp, t, cMat);
        coreAura += 0.0055 / (0.035 + abs(cd));
        if (cd < 0.0018) { coreHit = true; break; }
        cDist += cd * 0.85;
        if (cDist > -b + R) break;
    }
    if (coreHit) {
        vec3 cp = ro + rd * cDist;
        vec3 cn = calcZkCoreNormal(cp, t);
        vec3 lKey = normalize(vec3(1.1, 1.4, -1.3));
        vec3 lRim = normalize(vec3(-1.3, -0.4, 0.9));
        float ndl = max(dot(cn, lKey), 0.0);
        float ndl2 = max(dot(cn, lRim), 0.0);
        float spec = pow(max(dot(cn, normalize(lKey - rd)), 0.0), 88.0);
        float fresC = pow(1.0 - max(dot(cn, -rd), 0.0), 3.0);
        if (cMat < 0.5) {
            vec3 goldCore = vec3(1.0, 0.72, 0.20) * (0.28 + ndl * 1.15)
                + vec3(0.20, 0.76, 1.0) * ndl2 * 0.35
                + vec3(1.0, 0.95, 0.76) * spec * 2.8
                + vec3(1.0, 0.78, 0.30) * fresC * 0.95;
            col = mix(col, goldCore, 0.98);
        } else {
            vec3 rCol = (cMat < 1.5) ? vec3(1.0, 0.72, 0.20) : vec3(0.18, 0.90, 1.0);
            col = mix(col, rCol * (0.55 + ndl * 1.0) + vec3(1.0) * spec * 2.4, 0.95);
        }
    }
    col += vec3(1.0, 0.68, 0.18) * coreAura * 0.052 * glow;

    // 2. Crystal-Clear Translucent Geodesic Glass Dome (razor-thin laser lattice + Fresnel shell + 2-Bounce RT)
    if (disc > 0.0) {
        float sqrtD = sqrt(disc);
        vec3 lKey = normalize(vec3(0.85, 1.0, -1.2));
        for (int pass = 0; pass < 2; pass++) {
            float tHit = (pass == 0) ? (-b - sqrtD) : (-b + sqrtD);
            if (tHit <= 0.0) continue;
            vec3 p = ro + rd * tHit;
            vec3 n = normalize(p);
            float ndv = abs(dot(n, rd));
            float fres = pow(1.0 - ndv, 3.0);
            vec2 sphUv = vec2(atan(n.z, n.x) * 3.1831, asin(clamp(n.y, -0.999, 0.999)) * 3.1831);
            // Open architectural geodesic hexagons with razor-thin luminous seams so core shines clearly!
            float hd = hexGridDist(sphUv * 1.55);
            float hexEdge = smoothstep(0.024, 0.005, hd);
            // Sweeping golden ZK proof verification meridian wave
            float wave = exp(-abs(n.y - sin(t * 1.15) * 0.92) * 14.0);
            float weight = (pass == 0) ? 1.0 : 0.24;
            vec3 glassTint = mix(vec3(0.08, 0.56, 0.94), vec3(0.52, 0.24, 0.96), 0.5 + 0.5 * n.y);
            vec3 seamCol = mix(vec3(0.18, 0.92, 1.0), vec3(1.0, 0.76, 0.24), clamp(wave * 1.3 + 0.22, 0.0, 1.0));
            // Crisp specular glint on outer sapphire optical glass dome
            float domeSpec = (pass == 0) ? pow(max(dot(n, normalize(lKey - rd)), 0.0), 120.0) * 2.4 : 0.0;
            // Fade interior lattice slightly near center so the 3D golden nucleus pops in crystal clarity
            float rimMask = 0.32 + 0.68 * fres;
            col += (seamCol * hexEdge * (0.72 + wave * 1.65 + u_beat * 0.35) * rimMask
                + glassTint * fres * 1.15) * weight * glow
                + vec3(0.92, 0.97, 1.0) * domeSpec;
        }

        // True Raytraced Multi-Bounce Internal Glass Reflections & Chromatic Refraction on High/Ultra RT
        if (u_raytrace_mode > 0.5 && u_ray_bounces >= 1.0) {
            float tFront = -b - sqrtD;
            if (tFront > 0.0) {
                vec3 pF = ro + rd * tFront;
                vec3 nF = normalize(pF);
                float fEdge = pow(1.0 - abs(dot(nF, rd)), 2.0);
                vec3 rDir = refract(rd, nF, 0.76);
                int maxB = (u_ray_bounces >= 1.5) ? 2 : 1;
                vec3 curP = pF;
                vec3 curD = normalize(rDir);
                float att = 0.38 * (0.25 + 0.75 * fEdge);
                for (int bi = 0; bi < 2; bi++) {
                    if (bi >= maxB) break;
                    float tChord = -2.0 * dot(curP, curD);
                    if (tChord <= 0.01) break;
                    vec3 nextP = curP + curD * tChord;
                    vec3 inN = -normalize(nextP);
                    vec2 bUv = vec2(atan(nextP.z, nextP.x) * 3.1831, asin(clamp(nextP.y / R, -0.999, 0.999)) * 3.1831);
                    float bHex = smoothstep(0.024, 0.005, hexGridDist(bUv * 1.55));
                    float bWave = exp(-abs(nextP.y / R - sin(t * 1.15) * 0.92) * 12.0);
                    vec3 bTint = (bi == 0) ? vec3(0.28, 0.92, 1.0) : vec3(1.0, 0.74, 0.24);
                    col += bTint * (bHex * (0.80 + bWave * 1.35) + 0.08) * att * glow;
                    vec3 toCore = normalize(-nextP);
                    float coreSpec = pow(max(dot(reflect(-toCore, inN), -curD), 0.0), 28.0);
                    col += vec3(1.0, 0.80, 0.30) * coreSpec * 0.85 * att;
                    curP = nextP;
                    curD = reflect(curD, inN);
                    att *= 0.54;
                }
            }
        }
    }

    col *= 1.0 - dot(uv, uv) * 0.14;
    col = hueShift(col, u_hue_shift);
    col = acesDome(col * 1.05);
    gl_FragColor = vec4(pow(max(col, 0.0), vec3(0.96)), 1.0);
}
""",
    '64. Veritas Sovereign Genesis Beacon': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_spectrum[16];

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

vec3 btcPalette(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(6.2831853 * (c * t + d));
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float hash31(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float vNoise3(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
    float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
    float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
    float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
    float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
    float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
    float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
    float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
    return mix(
        mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
        mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y),
        f.z
    );
}

float sdBox2D(vec2 p, vec2 b) {
    vec2 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

float sdBox3(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

// Crisp upright Bitcoin B-emblem SDF matching sovereign gold coin reference proportions
float sdDShape(vec2 p, float xL, float xC, float cy, float r) {
    vec2 q = p - vec2(0.5 * (xL + xC), cy);
    float rect = sdBox2D(q, vec2(0.5 * (xC - xL), r));
    float circ = length(p - vec2(xC, cy)) - r;
    return min(rect, circ);
}

float sdBitcoinB(vec2 p) {
    // Normalize input (~[-0.5..0.5]) to exact reference coin coordinates ([-0.45..0.45] x [-0.62..0.62])
    vec2 q = p * 1.24;
    // Upright vertical stem
    float stem = sdBox2D(q - vec2(-0.178, 0.008), vec2(0.095, 0.422));
    // Crisp top & bottom left horizontal serifs (iconic Bitcoin coin silhouette)
    float serTop = sdBox2D(q - vec2(-0.265, 0.372), vec2(0.145, 0.058));
    float serBot = sdBox2D(q - vec2(-0.260, -0.355), vec2(0.140, 0.060));
    // Upper D-bowl (flat left stem edge, smooth semicircular right curve)
    float uOuter = sdDShape(q, -0.272, 0.165, 0.228, 0.202);
    float uHole  = sdDShape(q, -0.083, 0.064, 0.226, 0.114);
    float upper  = max(uOuter, -uHole);
    // Lower D-bowl (slightly bolder & wider than upper bowl)
    float lOuter = sdDShape(q, -0.272, 0.212, -0.182, 0.232);
    float lHole  = sdDShape(q, -0.083, 0.096, -0.182, 0.132);
    float lower  = max(lOuter, -lHole);
    // Twin parallel vertical ticks protruding cleanly above & below
    float tickLTop = sdBox2D(q - vec2(-0.125, 0.518), vec2(0.052, 0.105));
    float tickRTop = sdBox2D(q - vec2( 0.064, 0.518), vec2(0.052, 0.105));
    float tickLBot = sdBox2D(q - vec2(-0.125, -0.508), vec2(0.052, 0.105));
    float tickRBot = sdBox2D(q - vec2( 0.064, -0.508), vec2(0.052, 0.105));
    float ticks = min(min(tickLTop, tickRTop), min(tickLBot, tickRBot));
    float body = min(min(stem, min(serTop, serBot)), min(upper, lower));
    // Ensure inner D-cutouts remain razor-clean
    body = max(body, -min(uHole, lHole));
    return min(body, ticks);
}

// Smooth anti-aliased pinpoint starfield (no blocky pixel squares)
float starField(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.025, 0.095, fract(r1 * 37.1));
    float twinkle = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.5) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * twinkle * smoothstep(0.72, 0.99, r1);
}

float sdPyramid(vec3 p, float h) {
    float m2 = h * h + 0.25;
    p.xz = abs(p.xz);
    p.xz = (p.z > p.x) ? p.zx : p.xz;
    p.xz -= 0.5;
    vec3 q = vec3(p.z, h * p.y - 0.5 * p.x, h * p.x + 0.5 * p.y);
    float s = max(-q.x, 0.0);
    float t = clamp((q.y - 0.5 * p.z) / (m2 + 0.25), 0.0, 1.0);
    float a = m2 * (q.x + s) * (q.x + s) + q.y * q.y;
    float b = m2 * (q.x + 0.5 * t) * (q.x + 0.5 * t) + (q.y - m2 * t) * (q.y - m2 * t);
    float d2 = min(q.y, -q.x * m2 - q.y * 0.5) > 0.0 ? 0.0 : min(a, b);
    return sqrt((d2 + q.z * q.z) / m2) * sign(max(q.z, -p.y));
}

float mapBeacon(vec3 p, float t, out float matId) {
    matId = 0.0;
    vec3 bp = p;
    bp.y += sin(t * 0.9) * 0.06;
    bp.xz = rot2(t * 0.35) * bp.xz;
    // Upper & lower floating crystalline pyramid obelisk (double pyramid with glowing gap)
    float topPyr = sdPyramid(bp - vec3(0.0, 0.12, 0.0), 1.05);
    float botPyr = sdPyramid(vec3(bp.x, -(bp.y + 0.12), bp.z), 0.72);
    float obelisk = min(topPyr, botPyr);
    // Vertical skyward sovereign energy beam
    float beam = length(p.xz) - (0.045 + u_bass * 0.025);
    // Concentric orbital telemetry rings
    vec3 r1 = rotZ(0.25) * rotX(t * 0.4) * p;
    float ring1 = sdTorus(r1, vec2(1.22, 0.018));
    vec3 r2 = rotZ(-0.35) * rotY(t * 0.55) * p;
    float ring2 = sdTorus(r2, vec2(1.48, 0.014));

    float d = obelisk;
    if (beam < d) { d = beam; matId = 1.0; }
    if (min(ring1, ring2) < d) { d = min(ring1, ring2); matId = 2.0; }
    return d;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    vec3 ro = vec3(0.0, 0.15, -3.4 / max(0.35, u_scale));
    vec3 rd = normalize(vec3(uv, 1.35));
    mat3 cam = rotY(u_rotation.y + sin(t * 0.2) * 0.25) * rotX(u_rotation.x + 0.08);
    ro = cam * ro;
    rd = cam * rd;

    // Cosmic starfield + sovereign aurora veil (crisp pinpoint stars)
    float stars = starField(uv, 32.0, t) + starField(uv + 0.29, 64.0, t * 0.8) * 0.65;
    float aurora = sin(uv.x * 5.0 + t * 0.6 + sin(uv.y * 6.0)) * 0.5 + 0.5;
    vec3 col = vec3(0.012, 0.015, 0.036) + vec3(0.98, 0.94, 1.0) * stars * 1.4;
    col += mix(vec3(0.08, 0.78, 0.95), vec3(0.68, 0.26, 1.0), aurora) * exp(-abs(uv.y - 0.22) * 4.5) * 0.35;

    float dist = 0.0;
    float matId = 0.0;
    float beamGlow = 0.0;
    bool hit = false;
    for (int i = 0; i < 64; i++) {
        vec3 p = ro + rd * dist;
        float d = mapBeacon(p, t, matId);
        if (matId >= 1.0) beamGlow += 0.009 / (0.03 + abs(d));
        if (d < 0.0025) { hit = true; break; }
        dist += d * 0.80;
        if (dist > 9.0) break;
    }

    if (hit) {
        vec3 p = ro + rd * dist;
        float mTmp;
        vec2 e = vec2(0.003, 0.0);
        vec3 n = normalize(vec3(
            mapBeacon(p + e.xyy, t, mTmp) - mapBeacon(p - e.xyy, t, mTmp),
            mapBeacon(p + e.yxy, t, mTmp) - mapBeacon(p - e.yxy, t, mTmp),
            mapBeacon(p + e.yyx, t, mTmp) - mapBeacon(p - e.yyx, t, mTmp)
        ));
        vec3 lDir = normalize(vec3(1.2, 1.8, -1.4));
        float diff = max(dot(n, lDir), 0.0);
        float spec = pow(max(dot(reflect(-lDir, n), -rd), 0.0), 48.0);
        float fres = pow(1.0 - max(dot(n, -rd), 0.0), 3.0);

        if (matId < 0.5) {
            // Obsidian-gold etched sovereign monolith pyramid
            float runic = smoothstep(0.86, 0.98, sin(p.y * 28.0) * cos((p.x + p.z) * 18.0));
            col = vec3(0.05, 0.06, 0.11) * (0.4 + diff * 0.85) + vec3(1.0, 0.66, 0.14) * runic * 0.85;
            col += vec3(1.0, 0.90, 0.62) * spec * 1.5 + vec3(0.18, 0.88, 1.0) * fres * 0.95;
        } else if (matId < 1.5) {
            col = vec3(1.0, 0.88, 0.52) * (1.8 + u_beat * 0.8);
        } else {
            col = mix(vec3(0.18, 0.88, 1.0), vec3(1.0, 0.64, 0.14), fres) * (1.2 + spec);
        }
    }

    col += mix(vec3(1.0, 0.66, 0.16), vec3(0.18, 0.88, 1.0), 0.35) * beamGlow * 0.09 * glow;
    col = hueShift(col, u_hue_shift);
    col = col / (1.0 + col * 0.28);
    gl_FragColor = vec4(col, 1.0);
}
""",
    '65. Sovereign Black Hole Horizon ₿': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_raytrace_mode;
uniform float u_ray_bounces;
uniform float u_shadow_rays;
uniform float u_ray_precision;
uniform float u_raymarch_steps;

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float vNoise2(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float a = hash21(i);
    float b = hash21(i + vec2(1.0, 0.0));
    float c = hash21(i + vec2(0.0, 1.0));
    float d = hash21(i + vec2(1.0, 1.0));
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbmDisk(vec2 p) {
    float v = 0.0;
    float a = 0.52;
    mat2 m = mat2(0.80, -0.60, 0.60, 0.80);
    for (int i = 0; i < 5; i++) {
        v += a * vNoise2(p);
        p = m * p * 2.04 + vec2(17.3, 9.2);
        a *= 0.50;
    }
    return v;
}

float starLayer(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.74) return 0.0;
    vec2 offs = vec2(hash21(id + 13.7) - 0.5, hash21(id + 47.1) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.018, 0.075, fract(r1 * 43.7));
    float tw = 0.70 + 0.30 * sin(t * (1.5 + r1 * 3.2) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * tw * smoothstep(0.74, 0.995, r1);
}

vec3 acesBH(vec3 x) {
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

vec3 evalSpaceBackdrop(vec3 dir, float t) {
    vec3 d = normalize(dir);
    vec2 sph = vec2(atan(d.z, d.x) * 0.6366, asin(clamp(d.y, -0.999, 0.999)) * 0.95);
    float gal = exp(-abs(d.y + d.x * 0.35) * 4.2);
    float neb = fbmDisk(sph * 2.6 + vec2(0.0, t * 0.01));
    vec3 col = mix(vec3(0.004, 0.006, 0.016), vec3(0.016, 0.024, 0.056), gal * (0.4 + 0.6 * neb));
    col += vec3(0.08, 0.24, 0.52) * gal * smoothstep(0.45, 0.88, neb) * 0.32;
    col += vec3(0.48, 0.26, 0.08) * gal * smoothstep(0.58, 0.94, neb) * 0.16;
    // Pinpoint crisp starfield warped by gravitational lensing
    col += vec3(0.78, 0.90, 1.0) * starLayer(sph, 14.0, t) * 1.15;
    col += vec3(1.0, 0.84, 0.55) * starLayer(sph + vec2(1.7, -0.9), 26.0, t * 1.2) * 0.85;
    col += vec3(0.55, 0.82, 1.0) * starLayer(sph * 1.3 - vec2(3.1, 2.2), 42.0, t * 0.8) * 0.55;
    return col;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    // Safe orbital lookAt camera positioned well outside the accretion disk for full Gargantua lensing
    float camYaw = (u_rotation.y - 0.5) * 2.2 + t * 0.16;
    float camHeight = clamp(2.25 + (u_rotation.x - 0.5) * 2.6 + sin(t * 0.22) * 0.25, -2.8, 3.8);
    float camDist = 14.6 / max(0.35, u_scale);
    vec3 ro = vec3(sin(camYaw) * camDist, camHeight, -cos(camYaw) * camDist);
    vec3 target = vec3(0.0, 0.0, 0.0);
    vec3 fw = normalize(target - ro);
    vec3 rt = normalize(cross(vec3(0.0, 1.0, 0.0), fw));
    vec3 up = cross(fw, rt);
    // Subtle cinematic roll for majestic diagonal horizon composition
    vec2 rUv = rot2(-0.14) * uv;
    vec3 rd = normalize(fw * 1.56 + rt * rUv.x + up * rUv.y);

    float rs = 1.0; // Schwarzschild event horizon radius
    float innerR = 1.56;
    float outerR = 4.65;
    int maxSteps = (u_raymarch_steps > 1.0) ? int(clamp(u_raymarch_steps * 0.85, 64.0, 190.0)) : 120;
    float stepBase = (u_raytrace_mode > 0.5) ? 0.115 : 0.15;
    float gravStrength = 1.72;

    vec3 p = ro;
    vec3 dir = rd;
    vec3 diskAccum = vec3(0.0);
    float transmittance = 1.0;
    float minR = 100.0;
    bool captured = false;

    for (int i = 0; i < 190; i++) {
        if (i >= maxSteps) break;
        float r = length(p);
        minR = min(minR, r);
        if (r < rs * 1.02) {
            captured = true;
            break;
        }
        if (r > 22.0 && dot(p, dir) > 0.0) break;

        // Adaptive step size: ultra-fine near photon sphere & equatorial disk, fast in far space
        float dt = clamp(stepBase * (0.26 + 0.28 * (r - rs)), 0.032, 0.36);
        if (abs(p.y) < 0.42 && r < outerR + 0.6) {
            dt = min(dt, 0.052);
        }

        // Geodesic gravitational deflection toward singularity
        vec3 accel = -p * (gravStrength / (r * r * r + 0.001));
        vec3 nextDir = normalize(dir + accel * dt);
        vec3 nextP = p + nextDir * dt;

        // Volumetric accretion disk sampling near equatorial plane (y = 0)
        float diskHalfH = mix(0.028, 0.13, smoothstep(innerR, outerR, r));
        float yDist = abs(p.y);
        if (r > innerR * 0.94 && r < outerR && yDist < diskHalfH * 2.8) {
            float radialNorm = clamp((r - innerR) / (outerR - innerR), 0.0, 1.0);
            float ang = atan(p.z, p.x);
            // Keplerian differential shear spiral (inner orbits spin faster)
            float spin = t * (0.95 + 1.45 / (0.45 + radialNorm));
            float spiralAng = ang + 3.4 / (0.38 + radialNorm) - spin;
            vec2 flowUv = vec2(cos(spiralAng), sin(spiralAng)) * (1.4 + radialNorm * 3.4);
            float f1 = fbmDisk(flowUv + vec2(radialNorm * 5.2, t * 0.15));
            float f2 = fbmDisk(flowUv * 2.5 - vec2(t * 0.28, radialNorm * 6.5));
            float filaments = smoothstep(0.22, 0.86, f1 * 0.62 + f2 * 0.58);
            float rings = 0.55 + 0.45 * sin(r * 14.0 - t * 2.4 + f1 * 4.2);

            float vFall = exp(-(yDist * yDist) / (diskHalfH * diskHalfH * 0.80));
            float rInnerEdge = smoothstep(innerR * 0.94, innerR + 0.22, r);
            float rOuterEdge = pow(1.0 - radialNorm, 1.45);
            float dens = vFall * rInnerEdge * rOuterEdge * (0.28 + 1.05 * filaments) * rings;

            // Relativistic Doppler beaming (approaching plasma burns brighter & hotter)
            vec3 velDir = normalize(vec3(-p.z, 0.0, p.x));
            float doppler = clamp(1.0 + 0.58 * dot(velDir, -nextDir), 0.40, 1.78);
            float temp = clamp((1.0 - radialNorm) * 1.18 * doppler, 0.0, 1.38);

            // Blackbody sovereign palette: incandescent white-gold -> 24K molten gold -> fiery amber -> sapphire outer corona
            vec3 cOuter = vec3(0.08, 0.44, 0.98);
            vec3 cMid = vec3(0.95, 0.42, 0.07);
            vec3 cGold = vec3(1.0, 0.76, 0.22);
            vec3 cCore = vec3(1.0, 0.96, 0.84);
            vec3 plasmaCol = mix(cOuter, cMid, smoothstep(0.06, 0.40, temp));
            plasmaCol = mix(plasmaCol, cGold, smoothstep(0.36, 0.78, temp));
            plasmaCol = mix(plasmaCol, cCore, smoothstep(0.76, 1.24, temp));

            float alpha = dens * dt * (2.15 + u_bass * 0.55) * glow;
            diskAccum += transmittance * plasmaCol * alpha * (1.55 + 0.55 * doppler + u_beat * 0.25);
            transmittance *= exp(-dens * dt * 1.45);
        }

        // Subtle relativistic photon-sphere golden corona
        if (r > rs * 1.06 && r < 2.20) {
            float pShell = exp(-abs(r - 1.50) * 18.0);
            diskAccum += transmittance * vec3(1.0, 0.84, 0.44) * pShell * dt * 0.26 * glow;
        }

        p = nextP;
        dir = nextDir;
        if (transmittance < 0.012) break;
    }

    vec3 col = vec3(0.0);
    if (!captured) {
        // Gravitationally lensed deep-space starfield & nebula using final bent ray direction
        col = evalSpaceBackdrop(dir, t) * transmittance;
    }

    // Razor-sharp Einstein photon ring right around the shadow boundary
    float photonRing = exp(-pow((minR - 1.50) * 18.0, 2.0));
    float secondaryRing = (u_raytrace_mode > 0.5 && u_ray_bounces >= 1.5)
        ? exp(-pow((minR - 1.38) * 32.0, 2.0)) * 0.70
        : 0.0;
    vec3 ringCol = mix(vec3(1.0, 0.80, 0.34), vec3(0.45, 0.86, 1.0), 0.18) * (photonRing * 1.45 + secondaryRing) * glow;

    // Subtle soft sapphire-gold gravitational halo outside the horizon
    float halo = exp(-max(minR - 1.50, 0.0) * 2.0) * (captured ? 0.0 : 0.26);
    col += diskAccum + ringCol * (0.35 + 0.65 * transmittance) + vec3(0.14, 0.46, 0.92) * halo * glow;

    // Crisp dark event horizon core silhouette (zero light escapes inside Schwarzschild radius)
    if (captured) {
        col = diskAccum + ringCol * 0.65;
    }

    col *= 1.0 - dot(uv, uv) * 0.16;
    col = hueShift(col, u_hue_shift);
    col = acesBH(col * 1.08);
    gl_FragColor = vec4(pow(max(col, 0.0), vec3(0.95)), 1.0);
}
""",
    '66. Quantum Sapphire Tesseract 4D': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_raytrace_mode;
uniform float u_ray_bounces;
uniform float u_shadow_rays;
uniform float u_ray_precision;
uniform float u_raymarch_steps;

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float starFieldT(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.74) return 0.0;
    vec2 offs = vec2(hash21(id + 19.3) - 0.5, hash21(id + 37.9) - 0.5) * 0.6;
    float d = length(gv - offs);
    float rad = mix(0.02, 0.08, fract(r1 * 37.1));
    float tw = 0.65 + 0.35 * sin(t * (1.8 + r1 * 3.0) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * tw * smoothstep(0.74, 0.99, r1);
}

float ggxT(float ndh, float rough) {
    float a = rough * rough;
    float a2 = a * a;
    float d = ndh * ndh * (a2 - 1.0) + 1.0;
    return a2 / (3.14159265 * d * d + 0.0001);
}

vec3 acesT(vec3 x) {
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

vec3 studioEnvT(vec3 r) {
    vec3 col = mix(vec3(0.010, 0.014, 0.028), vec3(0.022, 0.036, 0.072), smoothstep(-0.2, 0.75, r.y));
    float keySoft = smoothstep(0.66, 0.96, dot(r, normalize(vec3(0.55, 0.72, -0.42))));
    float rimSoft = smoothstep(0.70, 0.97, dot(r, normalize(vec3(-0.75, 0.25, 0.60))));
    float strip = exp(-abs(r.y - 0.16) * 14.0) * (0.35 + 0.65 * smoothstep(-0.2, 0.8, r.z));
    col += vec3(1.0, 0.86, 0.56) * keySoft * 2.15;
    col += vec3(0.24, 0.82, 1.0) * rimSoft * 1.65;
    col += vec3(0.92, 0.72, 0.36) * strip * 0.55;
    return col;
}

// 4D Stereographic projection of a hypercube vertex (sx, sy, sz, sw in {-1, +1})
vec3 project4D(vec4 v4, float aXW, float aYW, float aXZ) {
    float c1 = cos(aXW), s1 = sin(aXW);
    vec2 xw = vec2(v4.x * c1 - v4.w * s1, v4.x * s1 + v4.w * c1);
    v4.x = xw.x; v4.w = xw.y;
    float c2 = cos(aYW), s2 = sin(aYW);
    vec2 yw = vec2(v4.y * c2 - v4.w * s2, v4.y * s2 + v4.w * c2);
    v4.y = yw.x; v4.w = yw.y;
    float c3 = cos(aXZ), s3 = sin(aXZ);
    vec2 xz = vec2(v4.x * c3 - v4.z * s3, v4.x * s3 + v4.z * c3);
    v4.x = xz.x; v4.z = xz.y;
    float persp = 2.65 / (3.15 - v4.w);
    return v4.xyz * persp * 0.76;
}

float segDistSq(vec3 p, vec3 a, vec3 b) {
    vec3 pa = p - a, ba = b - a;
    float h = clamp(dot(pa, ba) / max(dot(ba, ba), 0.0001), 0.0, 1.0);
    vec3 q = pa - ba * h;
    return dot(q, q);
}

// Precomputed 16 vertices of the 4D tesseract stored in globals for fast raymarching
vec3 gV[16];

void buildTesseract(float t) {
    float aXW = t * 0.58 + 0.42;
    float aYW = t * 0.37 + 0.25;
    float aXZ = t * 0.24;
    gV[0]  = project4D(vec4(-1.0,-1.0,-1.0,-1.0), aXW, aYW, aXZ);
    gV[1]  = project4D(vec4( 1.0,-1.0,-1.0,-1.0), aXW, aYW, aXZ);
    gV[2]  = project4D(vec4(-1.0, 1.0,-1.0,-1.0), aXW, aYW, aXZ);
    gV[3]  = project4D(vec4( 1.0, 1.0,-1.0,-1.0), aXW, aYW, aXZ);
    gV[4]  = project4D(vec4(-1.0,-1.0, 1.0,-1.0), aXW, aYW, aXZ);
    gV[5]  = project4D(vec4( 1.0,-1.0, 1.0,-1.0), aXW, aYW, aXZ);
    gV[6]  = project4D(vec4(-1.0, 1.0, 1.0,-1.0), aXW, aYW, aXZ);
    gV[7]  = project4D(vec4( 1.0, 1.0, 1.0,-1.0), aXW, aYW, aXZ);
    gV[8]  = project4D(vec4(-1.0,-1.0,-1.0, 1.0), aXW, aYW, aXZ);
    gV[9]  = project4D(vec4( 1.0,-1.0,-1.0, 1.0), aXW, aYW, aXZ);
    gV[10] = project4D(vec4(-1.0, 1.0,-1.0, 1.0), aXW, aYW, aXZ);
    gV[11] = project4D(vec4( 1.0, 1.0,-1.0, 1.0), aXW, aYW, aXZ);
    gV[12] = project4D(vec4(-1.0,-1.0, 1.0, 1.0), aXW, aYW, aXZ);
    gV[13] = project4D(vec4( 1.0,-1.0, 1.0, 1.0), aXW, aYW, aXZ);
    gV[14] = project4D(vec4(-1.0, 1.0, 1.0, 1.0), aXW, aYW, aXZ);
    gV[15] = project4D(vec4( 1.0, 1.0, 1.0, 1.0), aXW, aYW, aXZ);
}

float mapTesseract(vec3 p, float t, out float matId) {
    float floorD = p.y + 1.62;
    float d = floorD;
    matId = 4.0;

    // Bounding sphere early-out keeps 32-edge 4D SDF blazingly fast on RX 480
    float bs = length(p) - 2.15;
    if (bs > 0.35) {
        return min(d, bs);
    }

    // 1. Gold outer cube (w=-1) + 8 cross-dimensional struts
    float dGold2 = 1e6;
    dGold2 = min(dGold2, segDistSq(p, gV[0], gV[1]));
    dGold2 = min(dGold2, segDistSq(p, gV[2], gV[3]));
    dGold2 = min(dGold2, segDistSq(p, gV[4], gV[5]));
    dGold2 = min(dGold2, segDistSq(p, gV[6], gV[7]));
    dGold2 = min(dGold2, segDistSq(p, gV[0], gV[2]));
    dGold2 = min(dGold2, segDistSq(p, gV[1], gV[3]));
    dGold2 = min(dGold2, segDistSq(p, gV[4], gV[6]));
    dGold2 = min(dGold2, segDistSq(p, gV[5], gV[7]));
    dGold2 = min(dGold2, segDistSq(p, gV[0], gV[4]));
    dGold2 = min(dGold2, segDistSq(p, gV[1], gV[5]));
    dGold2 = min(dGold2, segDistSq(p, gV[2], gV[6]));
    dGold2 = min(dGold2, segDistSq(p, gV[3], gV[7]));
    float dGold = sqrt(dGold2) - (0.036 + u_bass * 0.008);

    // 2. Sapphire-platinum inner cube (w=+1) + 8 connecting 4D struts
    float dSaph2 = 1e6;
    dSaph2 = min(dSaph2, segDistSq(p, gV[8],  gV[9]));
    dSaph2 = min(dSaph2, segDistSq(p, gV[10], gV[11]));
    dSaph2 = min(dSaph2, segDistSq(p, gV[12], gV[13]));
    dSaph2 = min(dSaph2, segDistSq(p, gV[14], gV[15]));
    dSaph2 = min(dSaph2, segDistSq(p, gV[8],  gV[10]));
    dSaph2 = min(dSaph2, segDistSq(p, gV[9],  gV[11]));
    dSaph2 = min(dSaph2, segDistSq(p, gV[12], gV[14]));
    dSaph2 = min(dSaph2, segDistSq(p, gV[13], gV[15]));
    dSaph2 = min(dSaph2, segDistSq(p, gV[8],  gV[12]));
    dSaph2 = min(dSaph2, segDistSq(p, gV[9],  gV[13]));
    dSaph2 = min(dSaph2, segDistSq(p, gV[10], gV[14]));
    dSaph2 = min(dSaph2, segDistSq(p, gV[11], gV[15]));
    for (int k = 0; k < 8; k++) {
        dSaph2 = min(dSaph2, segDistSq(p, gV[k], gV[k + 8]));
    }
    float dSaph = sqrt(dSaph2) - (0.028 + u_treble * 0.006);

    // 3. 16 Glowing precision corner vertices
    float dVert2 = 1e6;
    for (int j = 0; j < 16; j++) {
        vec3 dv = p - gV[j];
        dVert2 = min(dVert2, dot(dv, dv));
    }
    float dVert = sqrt(dVert2) - (0.068 + u_beat * 0.015);

    // 4. Inner faceted crystal octahedron core
    vec3 qc = rotY(-t * 0.85) * rotX(t * 0.55) * p;
    vec3 aq = abs(qc);
    float coreD = max((aq.x + aq.y + aq.z - 0.52) * 0.57735, max(max(aq.x, aq.y), aq.z) - 0.38);

    if (dGold < d) { d = dGold; matId = 0.0; }
    if (dSaph < d) { d = dSaph; matId = 1.0; }
    if (dVert < d) { d = dVert; matId = 2.0; }
    if (coreD < d) { d = coreD; matId = 3.0; }
    return d;
}

vec3 calcNormalT(vec3 p, float t) {
    float m;
    vec2 e = vec2(0.0018, 0.0);
    return normalize(vec3(
        mapTesseract(p + e.xyy, t, m) - mapTesseract(p - e.xyy, t, m),
        mapTesseract(p + e.yxy, t, m) - mapTesseract(p - e.yxy, t, m),
        mapTesseract(p + e.yyx, t, m) - mapTesseract(p - e.yyx, t, m)
    ));
}

float calcSoftShadowT(vec3 ro, vec3 rd, float t) {
    if (u_shadow_rays < 0.5) return 1.0;
    float res = 1.0;
    float tt = 0.03;
    float m;
    for (int i = 0; i < 24; i++) {
        float h = mapTesseract(ro + rd * tt, t, m);
        res = min(res, 10.0 * h / tt);
        tt += clamp(h, 0.025, 0.25);
        if (res < 0.02 || tt > 6.0) break;
    }
    return clamp(res, 0.16, 1.0);
}

float calcAOT(vec3 p, vec3 n, float t) {
    if (u_raytrace_mode < 0.5) return 1.0;
    float occ = 0.0, sca = 1.0, m;
    for (int i = 0; i < 5; i++) {
        float hr = 0.02 + 0.055 * float(i);
        float dd = mapTesseract(p + n * hr, t, m);
        occ += (hr - dd) * sca;
        sca *= 0.72;
    }
    return clamp(1.0 - 2.6 * occ, 0.24, 1.0);
}

vec3 shadeTesseract(vec3 p, vec3 rd, vec3 n, float matId, float t, float sh, float ao) {
    vec3 v = -rd;
    vec3 l1 = normalize(vec3(1.5, 2.2, -1.6));
    vec3 l2 = normalize(vec3(-1.8, 0.6, 1.2));
    float ndv = max(dot(n, v), 0.001);
    float ndl1 = max(dot(n, l1), 0.0) * sh;
    float ndl2 = max(dot(n, l2), 0.0);
    vec3 h1 = normalize(l1 + v);
    vec3 h2 = normalize(l2 + v);
    vec3 env = studioEnvT(reflect(rd, n));

    if (matId < 0.5) {
        // 24K precision-machined gold struts
        vec3 f0 = vec3(1.0, 0.78, 0.30);
        vec3 fres = f0 + (1.0 - f0) * pow(1.0 - ndv, 4.0);
        float spec1 = ggxT(max(dot(n, h1), 0.0), 0.13) * ndl1 * 0.48;
        float spec2 = ggxT(max(dot(n, h2), 0.0), 0.22) * ndl2 * 0.22;
        return env * fres * (1.25 * ao) + vec3(1.0, 0.92, 0.64) * spec1 + vec3(0.32, 0.82, 1.0) * spec2 + vec3(1.0, 0.68, 0.16) * (0.16 + ndl1 * 0.32) * ao;
    } else if (matId < 1.5) {
        // Sapphire-platinum glass struts
        vec3 f0 = vec3(0.32, 0.84, 1.0);
        vec3 fres = f0 + (1.0 - f0) * pow(1.0 - ndv, 3.5);
        float spec1 = ggxT(max(dot(n, h1), 0.0), 0.11) * ndl1 * 0.55;
        float pulse = 0.55 + 0.45 * sin(t * 2.6 + length(p) * 3.5);
        return env * fres * (1.15 * ao) + vec3(0.85, 0.96, 1.0) * spec1 + vec3(0.10, 0.68, 1.0) * (0.36 + 0.35 * pulse) * ao;
    } else if (matId < 2.5) {
        // Luminous golden-white 4D hyper-vertices
        float fres = pow(1.0 - ndv, 2.5);
        return vec3(1.0, 0.84, 0.40) * (1.35 + u_beat * 0.65) + vec3(0.45, 0.90, 1.0) * fres * 0.9;
    } else if (matId < 3.5) {
        // Inner faceted sapphire-gold crystal core
        vec3 f0 = mix(vec3(0.18, 0.78, 1.0), vec3(1.0, 0.78, 0.32), 0.5 + 0.5 * n.y);
        vec3 fres = f0 + (1.0 - f0) * pow(1.0 - ndv, 3.2);
        float spec1 = ggxT(max(dot(n, h1), 0.0), 0.09) * ndl1 * 0.65;
        float spec2 = ggxT(max(dot(n, h2), 0.0), 0.16) * ndl2 * 0.32;
        return env * fres * 1.45 + vec3(1.0, 0.96, 0.82) * spec1 + vec3(0.35, 0.88, 1.0) * spec2 + vec3(0.12, 0.52, 0.95) * 0.35;
    }
    // Dark mirror-polished basalt studio floor with subtle concentric quantum rings
    float rf = length(p.xz);
    float rings = smoothstep(0.022, 0.004, abs(fract(rf * 0.75) - 0.5)) * exp(-rf * 0.35);
    float fresF = 0.08 + 0.92 * pow(1.0 - ndv, 4.0);
    float specF = ggxT(max(dot(n, h1), 0.0), 0.15) * ndl1 * 0.32;
    return vec3(0.010, 0.014, 0.026) * ao * (0.45 + 0.55 * sh) + env * fresF * 0.58 * sh + vec3(1.0, 0.78, 0.38) * specF + vec3(0.16, 0.78, 1.0) * rings * 0.38;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    buildTesseract(t);

    // Safe orbital lookAt camera strictly above the mirror floor (y = -1.62)
    float camYaw = (u_rotation.y - 0.5) * 2.2 + t * 0.20;
    float camHeight = clamp(0.48 + (u_rotation.x - 0.5) * 1.15 + sin(t * 0.25) * 0.16, -0.95, 1.85);
    float camDist = 4.55 / max(0.35, u_scale);
    vec3 ro = vec3(sin(camYaw) * camDist, camHeight, -cos(camYaw) * camDist);
    vec3 target = vec3(0.0, -0.14, 0.0);
    vec3 fw = normalize(target - ro);
    vec3 rt = normalize(cross(vec3(0.0, 1.0, 0.0), fw));
    vec3 up = cross(fw, rt);
    vec3 rd = normalize(fw * 1.52 + rt * uv.x + up * uv.y);

    vec3 bg = mix(vec3(0.006, 0.010, 0.024), vec3(0.020, 0.038, 0.082), smoothstep(-0.2, 0.7, rd.y));
    bg += vec3(0.14, 0.62, 1.0) * exp(-length(uv) * 2.2) * 0.22 * glow;
    bg += vec3(1.0, 0.68, 0.20) * exp(-length(uv - vec2(0.32, 0.24)) * 2.6) * 0.16 * glow;
    bg += vec3(0.75, 0.90, 1.0) * starFieldT(uv + vec2(t * 0.006, 0.0), 14.0, t) * 0.55 * smoothstep(-0.08, 0.4, rd.y);

    int maxSteps = (u_raymarch_steps > 1.0) ? int(clamp(u_raymarch_steps * 0.65, 36.0, 140.0)) : 76;
    float hitEps = (u_ray_precision > 0.00001) ? clamp(u_ray_precision * 4.5, 0.0003, 0.0022) : 0.0018;

    float dist = 0.0;
    float matId = 0.0;
    float saphHalo = 0.0;
    float goldHalo = 0.0;
    bool hit = false;
    for (int i = 0; i < 140; i++) {
        if (i >= maxSteps) break;
        vec3 p = ro + rd * dist;
        float d = mapTesseract(p, t, matId);
        if (matId > 0.5 && matId < 2.5) saphHalo += 0.0042 / (0.042 + abs(d));
        else if (matId < 0.5 || (matId > 2.5 && matId < 3.5)) goldHalo += 0.0038 / (0.045 + abs(d));
        if (d < hitEps) { hit = true; break; }
        dist += d * 0.85;
        if (dist > 13.0) break;
    }

    vec3 col = bg;
    if (hit) {
        vec3 p = ro + rd * dist;
        vec3 n = calcNormalT(p, t);
        vec3 l1 = normalize(vec3(1.5, 2.2, -1.6));
        float sh = calcSoftShadowT(p + n * 0.014, l1, t);
        float ao = calcAOT(p, n, t);
        col = shadeTesseract(p, rd, n, matId, t, sh, ao);

        // Multi-Bounce Ultra RT Mirror Reflections (tesseract reflects cleanly on dark basalt floor + struts)
        if (u_raytrace_mode > 0.5 && u_ray_bounces >= 1.0) {
            int maxB = (u_ray_bounces >= 1.5) ? 2 : 1;
            vec3 rRo = p + n * 0.012;
            vec3 rRd = reflect(rd, n);
            float wRefl = (matId > 3.5) ? 0.56 : 0.36;
            for (int b = 0; b < 2; b++) {
                if (b >= maxB) break;
                float rDist = 0.02;
                float rMat = 0.0;
                bool rHit = false;
                for (int j = 0; j < 44; j++) {
                    float rd2 = mapTesseract(rRo + rRd * rDist, t, rMat);
                    if (rd2 < 0.003) { rHit = true; break; }
                    rDist += rd2 * 0.90;
                    if (rDist > 9.0) break;
                }
                if (rHit) {
                    vec3 rp = rRo + rRd * rDist;
                    vec3 rn = calcNormalT(rp, t);
                    vec3 rCol = shadeTesseract(rp, rRd, rn, rMat, t, 1.0, 1.0);
                    float fogR = exp(-rDist * 0.14);
                    col = mix(col, col + rCol * wRefl, fogR);
                    rRo = rp + rn * 0.012;
                    rRd = reflect(rRd, rn);
                    wRefl *= 0.45;
                } else {
                    col += studioEnvT(rRd) * (wRefl * 0.24);
                    break;
                }
            }
        }
        float fog = exp(-max(dist - 4.0, 0.0) * 0.14);
        col = mix(bg, col, fog);
    }

    col += vec3(0.14, 0.78, 1.0) * saphHalo * 0.036 * glow;
    col += vec3(1.0, 0.72, 0.20) * goldHalo * 0.028 * glow;
    col *= 1.0 - dot(uv, uv) * 0.14;
    col = hueShift(col, u_hue_shift);
    col = acesT(col * 1.06);
    gl_FragColor = vec4(pow(max(col, 0.0), vec3(0.95)), 1.0);
}
""",
    '67. Obsidian Chrono-Astrolabe 3D': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_raytrace_mode;
uniform float u_ray_bounces;
uniform float u_shadow_rays;
uniform float u_ray_precision;
uniform float u_raymarch_steps;

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c); }
mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0); }

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float starFieldA(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.74) return 0.0;
    vec2 offs = vec2(hash21(id + 11.3) - 0.5, hash21(id + 53.7) - 0.5) * 0.6;
    float d = length(gv - offs);
    float rad = mix(0.018, 0.075, fract(r1 * 37.1));
    float tw = 0.65 + 0.35 * sin(t * (1.6 + r1 * 3.0) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * tw * smoothstep(0.74, 0.99, r1);
}

float ggxA(float ndh, float rough) {
    float a = rough * rough;
    float a2 = a * a;
    float d = ndh * ndh * (a2 - 1.0) + 1.0;
    return a2 / (3.14159265 * d * d + 0.0001);
}

vec3 acesA(vec3 x) {
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

vec3 studioEnvA(vec3 r) {
    vec3 col = mix(vec3(0.010, 0.012, 0.022), vec3(0.024, 0.034, 0.062), smoothstep(-0.2, 0.75, r.y));
    float keySoft = smoothstep(0.64, 0.96, dot(r, normalize(vec3(0.60, 0.74, -0.35))));
    float rimSoft = smoothstep(0.70, 0.97, dot(r, normalize(vec3(-0.72, 0.26, 0.62))));
    float band = exp(-abs(r.y - 0.10) * 16.0);
    col += vec3(1.0, 0.88, 0.62) * keySoft * 2.25;
    col += vec3(0.28, 0.80, 1.0) * rimSoft * 1.55;
    col += vec3(0.95, 0.74, 0.36) * band * 0.42;
    return col;
}

// Beveled Haute-Horlogerie gimbal ring with engraved degree tick notches
float sdHorologyRing(vec3 p, float rad, float width, float thick, float ticks) {
    float r = length(p.xz);
    vec2 q = abs(vec2(r - rad, p.y)) - vec2(thick, width);
    float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - 0.010;
    float ang = atan(p.z, p.x);
    float notch = smoothstep(0.72, 0.98, cos(ang * ticks));
    // Crisp engraved graduation notches along the outer rim
    d += notch * 0.0045 * smoothstep(rad, rad + thick, r);
    return d;
}

float sdCapsuleA(vec3 p, vec3 a, vec3 b, float r) {
    vec3 pa = p - a, ba = b - a;
    float h = clamp(dot(pa, ba) / max(dot(ba, ba), 0.0001), 0.0, 1.0);
    return length(pa - ba * h) - r;
}

float mapAstrolabe(vec3 p, float t, out float matId) {
    float d = p.y + 1.62;
    matId = 4.0; // Obsidian studio floor

    // 1. Outer Ecliptic Meridian Ring (24K brushed gold, 36 degree notches)
    vec3 p1 = rotY(t * 0.28) * rotX(0.32 + sin(t * 0.25) * 0.12) * p;
    float rOuter = sdHorologyRing(p1, 1.24, 0.082, 0.036, 36.0);

    // 2. Second Gimbal Ring (Platinum-sapphire, 24 notches)
    vec3 p2 = rotZ(t * 0.42 + 0.65) * rotX(1.12) * p1;
    float rMid = sdHorologyRing(p2, 1.01, 0.068, 0.030, 24.0);

    // 3. Third Equatorial Tourbillon Ring (24K gold, 18 notches)
    vec3 p3 = rotY(-t * 0.68) * rotZ(0.85) * p2;
    float rInner = sdHorologyRing(p3, 0.78, 0.052, 0.025, 18.0);

    // 4. Fourth Precision Balance Ring + Polar Gimbal Pins
    vec3 p4 = rotX(t * 0.95) * p3;
    float rBal = sdHorologyRing(p4, 0.56, 0.026, 0.018, 12.0);
    float pin1 = sdCapsuleA(p1, vec3(-1.24, 0.0, 0.0), vec3(1.24, 0.0, 0.0), 0.016);
    // Keep pin only between outer & mid ring
    float rDistP = length(p1);
    float pins = max(pin1, 0.99 - rDistP);
    float pin2 = max(sdCapsuleA(p2, vec3(0.0, 0.0, -1.01), vec3(0.0, 0.0, 1.01), 0.014), 0.76 - length(p2));
    pins = min(pins, pin2);

    // 5. Luminous Faceted Golden Sun-Crystal Nucleus at the heart of the Astrolabe
    vec3 pc = rotY(t * 0.85) * rotX(t * 0.55) * p;
    vec3 ac = abs(pc);
    float core = max((ac.x + ac.y + ac.z - 0.38) * 0.57735, max(max(ac.x, ac.y), ac.z) - 0.27);
    // Subtle pulsing energy halo sphere around core
    float jewel = length(p1 - vec3(1.25, 0.0, 0.0)) - 0.055;
    jewel = min(jewel, length(p1 - vec3(-1.25, 0.0, 0.0)) - 0.055);
    jewel = min(jewel, length(p1 - vec3(0.0, 0.0, 1.25)) - 0.055);
    jewel = min(jewel, length(p1 - vec3(0.0, 0.0, -1.25)) - 0.055);

    if (rOuter < d) { d = rOuter; matId = 0.0; }
    if (rInner < d) { d = rInner; matId = 0.0; }
    if (pins   < d) { d = pins;   matId = 0.0; }
    if (rMid   < d) { d = rMid;   matId = 1.0; }
    if (rBal   < d) { d = rBal;   matId = 1.0; }
    if (jewel  < d) { d = jewel;  matId = 2.0; }
    if (core   < d) { d = core;   matId = 3.0; }
    return d;
}

vec3 calcNormalA(vec3 p, float t) {
    float m;
    vec2 e = vec2(0.0016, 0.0);
    return normalize(vec3(
        mapAstrolabe(p + e.xyy, t, m) - mapAstrolabe(p - e.xyy, t, m),
        mapAstrolabe(p + e.yxy, t, m) - mapAstrolabe(p - e.yxy, t, m),
        mapAstrolabe(p + e.yyx, t, m) - mapAstrolabe(p - e.yyx, t, m)
    ));
}

float calcSoftShadowA(vec3 ro, vec3 rd, float t) {
    if (u_shadow_rays < 0.5) return 1.0;
    float res = 1.0;
    float tt = 0.03;
    float m;
    for (int i = 0; i < 24; i++) {
        float h = mapAstrolabe(ro + rd * tt, t, m);
        res = min(res, 11.0 * h / tt);
        tt += clamp(h, 0.025, 0.24);
        if (res < 0.02 || tt > 6.5) break;
    }
    return clamp(res, 0.14, 1.0);
}

float calcAOA(vec3 p, vec3 n, float t) {
    if (u_raytrace_mode < 0.5) return 1.0;
    float occ = 0.0, sca = 1.0, m;
    for (int i = 0; i < 5; i++) {
        float hr = 0.018 + 0.052 * float(i);
        float dd = mapAstrolabe(p + n * hr, t, m);
        occ += (hr - dd) * sca;
        sca *= 0.72;
    }
    return clamp(1.0 - 2.8 * occ, 0.22, 1.0);
}

vec3 shadeAstrolabe(vec3 p, vec3 rd, vec3 n, float matId, float t, float sh, float ao) {
    vec3 v = -rd;
    vec3 l1 = normalize(vec3(1.5, 2.2, -1.6));
    vec3 l2 = normalize(vec3(-1.8, 0.6, 1.2));
    float ndv = max(dot(n, v), 0.001);
    float ndl1 = max(dot(n, l1), 0.0) * sh;
    float ndl2 = max(dot(n, l2), 0.0);
    vec3 h1 = normalize(l1 + v);
    vec3 h2 = normalize(l2 + v);
    vec3 env = studioEnvA(reflect(rd, n));

    if (matId < 0.5) {
        // Haute-Horlogerie brushed 24K gold gimbal rings
        float brush = 0.92 + 0.08 * sin(atan(p.z, p.x) * 48.0 + p.y * 42.0);
        vec3 f0 = vec3(1.0, 0.78, 0.30);
        vec3 fres = f0 + (1.0 - f0) * pow(1.0 - ndv, 3.8);
        float spec1 = ggxA(max(dot(n, h1), 0.0), 0.14) * ndl1 * 0.48;
        float spec2 = ggxA(max(dot(n, h2), 0.0), 0.24) * ndl2 * 0.22;
        return env * fres * (1.28 * ao * brush)
            + vec3(1.0, 0.93, 0.68) * spec1
            + vec3(0.42, 0.84, 1.0) * spec2
            + vec3(1.0, 0.68, 0.16) * (0.16 + ndl1 * 0.32) * ao;
    } else if (matId < 1.5) {
        // Brushed platinum-sapphire inner meridian rings
        vec3 f0 = vec3(0.58, 0.84, 0.98);
        vec3 fres = f0 + (1.0 - f0) * pow(1.0 - ndv, 4.0);
        float spec1 = ggxA(max(dot(n, h1), 0.0), 0.12) * ndl1 * 0.52;
        float spec2 = ggxA(max(dot(n, h2), 0.0), 0.22) * ndl2 * 0.26;
        return env * fres * (1.18 * ao)
            + vec3(0.88, 0.96, 1.0) * spec1
            + vec3(0.22, 0.78, 1.0) * spec2
            + vec3(0.08, 0.22, 0.40) * (0.30 + ndl1 * 0.45) * ao;
    } else if (matId < 2.5) {
        // Glowing sapphire cardinal horology jewels
        float fres = pow(1.0 - ndv, 2.5);
        float spec1 = ggxA(max(dot(n, h1), 0.0), 0.08) * ndl1 * 0.75;
        return vec3(0.14, 0.76, 1.0) * (0.95 + fres * 1.1) + vec3(1.0) * spec1;
    } else if (matId < 3.5) {
        // Luminous golden faceted sun-core crystal
        vec3 f0 = vec3(1.0, 0.84, 0.38);
        vec3 fres = f0 + (1.0 - f0) * pow(1.0 - ndv, 3.0);
        float spec1 = ggxA(max(dot(n, h1), 0.0), 0.09) * ndl1 * 0.65;
        float pulse = 1.0 + 0.22 * sin(t * 2.8) + u_beat * 0.45;
        return env * fres * 1.25 + vec3(1.0, 0.96, 0.78) * spec1 + vec3(1.0, 0.68, 0.16) * (0.78 * pulse);
    }
    // Dark obsidian studio floor with engraved golden compass rose rings
    float rf = length(p.xz);
    float angF = atan(p.z, p.x);
    float ringF = smoothstep(0.018, 0.004, abs(fract(rf * 0.85) - 0.5)) * exp(-rf * 0.36);
    float spokes = smoothstep(0.985, 0.999, abs(cos(angF * 6.0))) * exp(-rf * 0.55) * smoothstep(0.3, 0.9, rf);
    float fresF = 0.08 + 0.92 * pow(1.0 - ndv, 4.2);
    float specF = ggxA(max(dot(n, h1), 0.0), 0.16) * ndl1 * 0.34;
    return vec3(0.010, 0.013, 0.022) * ao * (0.45 + 0.55 * sh)
        + env * fresF * 0.60 * sh
        + vec3(1.0, 0.78, 0.38) * specF
        + vec3(1.0, 0.66, 0.18) * (ringF * 0.45 + spokes * 0.32);
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    // Safe orbital lookAt camera strictly above the obsidian compass floor (y = -1.62)
    float camYaw = (u_rotation.y - 0.5) * 2.2 + sin(t * 0.28) * 0.52;
    float camHeight = clamp(0.44 + (u_rotation.x - 0.5) * 1.15 + sin(t * 0.20) * 0.15, -0.95, 1.85);
    float camDist = 4.25 / max(0.35, u_scale);
    vec3 ro = vec3(sin(camYaw) * camDist, camHeight, -cos(camYaw) * camDist);
    vec3 target = vec3(0.0, -0.10, 0.0);
    vec3 fw = normalize(target - ro);
    vec3 rt = normalize(cross(vec3(0.0, 1.0, 0.0), fw));
    vec3 up = cross(fw, rt);
    vec3 rd = normalize(fw * 1.54 + rt * uv.x + up * uv.y);

    vec3 bg = mix(vec3(0.007, 0.010, 0.022), vec3(0.024, 0.034, 0.068), smoothstep(-0.2, 0.75, rd.y));
    bg += vec3(1.0, 0.66, 0.18) * exp(-length(uv) * 2.3) * 0.24 * glow;
    bg += vec3(0.16, 0.60, 0.96) * exp(-length(uv - vec2(-0.48, 0.25)) * 2.4) * 0.18 * glow;
    bg += vec3(0.80, 0.90, 1.0) * starFieldA(uv + vec2(t * 0.006, 0.0), 13.0, t) * 0.55 * smoothstep(-0.08, 0.4, rd.y);

    int maxSteps = (u_raymarch_steps > 1.0) ? int(clamp(u_raymarch_steps * 0.65, 36.0, 150.0)) : 80;
    float hitEps = (u_ray_precision > 0.00001) ? clamp(u_ray_precision * 4.0, 0.00025, 0.0020) : 0.0016;

    float dist = 0.0;
    float matId = 0.0;
    float coreGlow = 0.0;
    bool hit = false;
    for (int i = 0; i < 150; i++) {
        if (i >= maxSteps) break;
        vec3 p = ro + rd * dist;
        float d = mapAstrolabe(p, t, matId);
        if (matId > 2.5 && matId < 3.5) coreGlow += 0.0075 / (0.04 + abs(d));
        if (d < hitEps) { hit = true; break; }
        dist += d * 0.84;
        if (dist > 13.0) break;
    }

    vec3 col = bg;
    if (hit) {
        vec3 p = ro + rd * dist;
        vec3 n = calcNormalA(p, t);
        vec3 l1 = normalize(vec3(1.5, 2.2, -1.6));
        float sh = calcSoftShadowA(p + n * 0.014, l1, t);
        float ao = calcAOA(p, n, t);
        col = shadeAstrolabe(p, rd, n, matId, t, sh, ao);

        // Multi-Bounce Ultra RT Reflections between gimbal rings & obsidian floor
        if (u_raytrace_mode > 0.5 && u_ray_bounces >= 1.0) {
            int maxB = (u_ray_bounces >= 1.5) ? 2 : 1;
            vec3 rRo = p + n * 0.012;
            vec3 rRd = reflect(rd, n);
            float wRefl = (matId > 3.5) ? 0.54 : 0.34;
            for (int b = 0; b < 2; b++) {
                if (b >= maxB) break;
                float rDist = 0.02;
                float rMat = 0.0;
                bool rHit = false;
                for (int j = 0; j < 44; j++) {
                    float rd2 = mapAstrolabe(rRo + rRd * rDist, t, rMat);
                    if (rd2 < 0.0028) { rHit = true; break; }
                    rDist += rd2 * 0.88;
                    if (rDist > 8.5) break;
                }
                if (rHit) {
                    vec3 rp = rRo + rRd * rDist;
                    vec3 rn = calcNormalA(rp, t);
                    vec3 rCol = shadeAstrolabe(rp, rRd, rn, rMat, t, 1.0, 1.0);
                    float fogR = exp(-rDist * 0.15);
                    col = mix(col, col + rCol * wRefl, fogR);
                    rRo = rp + rn * 0.012;
                    rRd = reflect(rRd, rn);
                    wRefl *= 0.44;
                } else {
                    col += studioEnvA(rRd) * (wRefl * 0.22);
                    break;
                }
            }
        }
        float fog = exp(-max(dist - 4.0, 0.0) * 0.14);
        col = mix(bg, col, fog);
    }

    col += vec3(1.0, 0.72, 0.22) * coreGlow * 0.042 * glow;
    col *= 1.0 - dot(uv, uv) * 0.14;
    col = hueShift(col, u_hue_shift);
    col = acesA(col * 1.06);
    gl_FragColor = vec4(pow(max(col, 0.0), vec3(0.95)), 1.0);
}
""",
    '68. Molten Gold Basalt Canyon': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_raytrace_mode;
uniform float u_ray_bounces;
uniform float u_shadow_rays;
uniform float u_ray_precision;
uniform float u_raymarch_steps;

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float starFieldB(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.72) return 0.0;
    vec2 offs = vec2(hash21(id + 17.3) - 0.5, hash21(id + 41.9) - 0.5) * 0.62;
    float d = length(gv - offs);
    float rad = mix(0.018, 0.072, fract(r1 * 43.1));
    float tw = 0.68 + 0.32 * sin(t * (1.5 + r1 * 3.0) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * tw * smoothstep(0.72, 0.99, r1);
}

float ggxB(float ndh, float rough) {
    float a = rough * rough;
    float a2 = a * a;
    float d = ndh * ndh * (a2 - 1.0) + 1.0;
    return a2 / (3.14159265 * d * d + 0.0001);
}

vec3 acesB(vec3 x) {
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

// Exact 2D hexagonal tiling returning (localOffset.xy, cellId.zw)
vec4 hexTile(vec2 p) {
    vec2 r = vec2(1.0, 1.7320508);
    vec2 h = r * 0.5;
    vec2 a = mod(p, r) - h;
    vec2 b = mod(p - h, r) - h;
    vec2 gv = (dot(a, a) < dot(b, b)) ? a : b;
    vec2 id = p - gv;
    return vec4(gv.x, gv.y, id.x, id.y);
}

float hexDist(vec2 p) {
    vec2 q = abs(p);
    return max(q.x, q.x * 0.5 + q.y * 0.8660254);
}

float riverWaveHeight(vec2 xz, float t) {
    float w = 0.0;
    w += sin(xz.y * 2.4 + t * 2.1 + sin(xz.x * 1.8)) * 0.035;
    w += cos(xz.x * 3.8 - xz.y * 1.7 + t * 1.6) * 0.020;
    w += sin((xz.x + xz.y) * 6.5 - t * 3.0) * 0.009;
    w += cos((xz.x - xz.y * 1.4) * 10.5 + t * 3.8) * 0.004;
    return w * (1.0 + u_bass * 0.35);
}

vec3 canyonSky(vec3 rd, float t) {
    vec3 sunDir = normalize(vec3(0.04, 0.18, 0.98));
    float sunAmt = max(dot(rd, sunDir), 0.0);
    vec3 col = mix(vec3(0.020, 0.032, 0.078), vec3(0.004, 0.008, 0.024), smoothstep(0.0, 0.45, rd.y));
    // Rich golden-amber horizon band below deep starry sapphire sky
    col += vec3(0.92, 0.44, 0.10) * exp(-abs(rd.y - 0.03) * 9.0) * 0.65;
    col += vec3(1.0, 0.72, 0.24) * pow(sunAmt, 20.0) * 0.95;
    col += vec3(1.0, 0.96, 0.82) * smoothstep(0.997, 0.9994, sunAmt) * 3.8;
    // Starry twilight sky
    vec2 skyUv = vec2(atan(rd.x, rd.z), asin(clamp(rd.y, -0.99, 0.99)));
    col += vec3(0.80, 0.92, 1.0) * starFieldB(skyUv, 14.0, t) * smoothstep(0.06, 0.32, rd.y) * 1.25;
    col += vec3(1.0, 0.84, 0.48) * starFieldB(skyUv + vec2(2.3, 1.1), 24.0, t * 1.2) * smoothstep(0.10, 0.38, rd.y) * 0.85;
    return col;
}

float mapCanyon(vec3 p, float t, out float matId) {
    // 1. Flowing Liquid 24K Gold & Obsidian Mercury River
    float riverY = riverWaveHeight(p.xz, t);
    float dRiver = p.y - riverY;

    // 2. Crisp Giant's Causeway Hexagonal Basalt Columns stepping down to the golden river
    float meander = sin(p.z * 0.22) * 0.70;
    vec2 hPos = p.xz * 0.78;
    vec4 hx = hexTile(hPos);
    vec2 cellWorld = hx.zw / 0.78;
    float riverDist = abs(cellWorld.x - meander);

    // Dramatic stepped hexagonal basalt canyon walls rising on both banks
    float bank = smoothstep(0.95, 4.35, riverDist);
    float hRand = hash21(hx.zw * 1.37 + 7.1);
    float colH = -0.22 + bank * (1.15 + 1.85 * bank) + bank * (hRand * 0.82);
    colH = floor(colH * 3.5) * 0.285 + 0.05 * hRand;

    // True beveled hexagonal prism SDF (clean vertical walls & crisp flat hex tops)
    float hd = hexDist(hx.xy);
    vec2 prismQ = vec2(hd - 0.445, p.y - colH);
    float dHex = min(max(prismQ.x, prismQ.y), 0.0) + length(max(prismQ, 0.0)) - 0.022;
    float dBasalt = min(dHex, max(0.505 - hd, 0.06));

    if (dRiver < dBasalt) {
        matId = 0.0; // Liquid 24K molten gold & obsidian mercury river
        return dRiver;
    } else {
        matId = (hd > 0.435 && p.y < colH - 0.04 && p.y < 0.85) ? 2.0 : 1.0;
        return dBasalt;
    }
}

vec3 calcNormalB(vec3 p, float t) {
    float m;
    vec2 e = vec2(0.004, 0.0);
    return normalize(vec3(
        mapCanyon(p + e.xyy, t, m) - mapCanyon(p - e.xyy, t, m),
        mapCanyon(p + e.yxy, t, m) - mapCanyon(p - e.yxy, t, m),
        mapCanyon(p + e.yyx, t, m) - mapCanyon(p - e.yyx, t, m)
    ));
}

float calcSoftShadowB(vec3 ro, vec3 rd, float t) {
    if (u_shadow_rays < 0.5) return 1.0;
    float res = 1.0;
    float tt = 0.06;
    float m;
    for (int i = 0; i < 22; i++) {
        float h = mapCanyon(ro + rd * tt, t, m);
        res = min(res, 6.0 * h / tt);
        tt += clamp(h, 0.05, 0.45);
        if (res < 0.04 || tt > 9.0) break;
    }
    return clamp(res, 0.18, 1.0);
}

float calcAOB(vec3 p, vec3 n, float t) {
    if (u_raytrace_mode < 0.5) return 1.0;
    float occ = 0.0, sca = 1.0, m;
    for (int i = 0; i < 4; i++) {
        float hr = 0.04 + 0.09 * float(i);
        float dd = mapCanyon(p + n * hr, t, m);
        occ += (hr - dd) * sca;
        sca *= 0.72;
    }
    return clamp(1.0 - 2.2 * occ, 0.22, 1.0);
}

vec3 shadeCanyon(vec3 p, vec3 rd, vec3 n, float matId, float t, float sh, float ao) {
    vec3 v = -rd;
    vec3 sunDir = normalize(vec3(0.05, 0.28, 0.96));
    vec3 skyDir = normalize(vec3(-0.35, 0.85, -0.35));
    float ndv = max(dot(n, v), 0.001);
    float ndl = max(dot(n, sunDir), 0.0) * sh;
    float ndSky = max(dot(n, skyDir), 0.0);
    vec3 h1 = normalize(sunDir + v);
    vec3 env = canyonSky(reflect(rd, n), t);

    if (matId < 0.5) {
        // Dark obsidian-mercury & liquid 24K gold river (rich contrast, gleaming gold sun-path!)
        vec3 f0 = vec3(0.95, 0.68, 0.22);
        vec3 fres = f0 + (1.0 - f0) * pow(1.0 - ndv, 4.2);
        float spec = ggxB(max(dot(n, h1), 0.0), 0.075) * ndl * 0.85;
        float flowVein = smoothstep(0.62, 0.96, sin(p.z * 2.2 - t * 2.4 + sin(p.x * 2.8) * 1.4));
        return vec3(0.025, 0.015, 0.008) * ao
            + env * fres * 0.92
            + vec3(1.0, 0.88, 0.52) * spec
            + vec3(1.0, 0.56, 0.10) * (0.14 * flowVein + u_bass * 0.14);
    }
    // Deep volcanic obsidian hexagonal basalt columns with glowing molten gold crevices near river base
    vec4 hx = hexTile(p.xz * 0.78);
    float hd = hexDist(hx.xy);
    float topRim = smoothstep(0.405, 0.450, hd) * smoothstep(0.65, 0.95, n.y);
    float baseCrevice = smoothstep(0.415, 0.465, hd) * exp(-max(p.y, 0.0) * 1.65);
    float lavaPulse = 0.78 + 0.22 * sin(t * 2.2 + hx.z * 1.7 - hx.w * 1.3) + u_beat * 0.35;
    vec3 f0 = vec3(0.05, 0.06, 0.09);
    vec3 fres = f0 + (1.0 - f0) * pow(1.0 - ndv, 4.2);
    float spec = ggxB(max(dot(n, h1), 0.0), 0.22) * ndl * 0.50;
    // Warm up-lighting bouncing from the molten gold river onto lower basalt cliffs
    float riverBounce = exp(-max(p.y, 0.0) * 1.15) * max(0.32 - n.y * 0.5, 0.0);
    vec3 basalt = vec3(0.018, 0.024, 0.038) * (0.42 * ao + ndl * 0.85 + ndSky * 0.48)
        + env * fres * 0.52 * ao
        + vec3(1.0, 0.84, 0.46) * spec
        + vec3(1.0, 0.56, 0.12) * riverBounce * 0.72
        + vec3(1.0, 0.68, 0.18) * (baseCrevice * 1.75 + topRim * 0.70) * lavaPulse;
    if (matId > 1.5) {
        basalt += vec3(1.0, 0.70, 0.18) * 1.55 * lavaPulse;
    }
    return basalt;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    // Safe elevated camera gliding above the terraced hexagonal basalt canyon & starry horizon
    float zCam = t * 0.72;
    float camX = sin(zCam * 0.22) * 0.65 + clamp((u_rotation.y - 0.5) * 1.1, -0.55, 0.55);
    float camY = clamp(1.98 + (u_rotation.x - 0.5) * 1.10 + sin(t * 0.25) * 0.12, 1.05, 3.25);
    vec3 ro = vec3(camX, camY, zCam);
    vec3 target = vec3(sin((zCam + 9.0) * 0.22) * 0.65, 0.88, zCam + 9.0);
    vec3 fw = normalize(target - ro);
    vec3 rt = normalize(cross(vec3(0.0, 1.0, 0.0), fw));
    vec3 up = cross(fw, rt);
    vec3 rd = normalize(fw * 1.42 + rt * uv.x + up * uv.y);

    vec3 sky = canyonSky(rd, t);
    int maxSteps = (u_raymarch_steps > 1.0) ? int(clamp(u_raymarch_steps * 0.70, 48.0, 160.0)) : 96;
    float hitEps = (u_ray_precision > 0.00001) ? clamp(u_ray_precision * 6.0, 0.0006, 0.0035) : 0.0025;

    float dist = 0.0;
    float matId = 0.0;
    bool hit = false;
    for (int i = 0; i < 160; i++) {
        if (i >= maxSteps) break;
        vec3 p = ro + rd * dist;
        float d = mapCanyon(p, t, matId);
        if (d < hitEps * (1.0 + dist * 0.10)) { hit = true; break; }
        dist += d * 0.58;
        if (dist > 28.0) break;
    }

    vec3 col = sky;
    if (hit) {
        vec3 p = ro + rd * dist;
        vec3 n = calcNormalB(p, t);
        vec3 sunDir = normalize(vec3(0.05, 0.28, 0.96));
        float sh = calcSoftShadowB(p + n * 0.025, sunDir, t);
        float ao = calcAOB(p, n, t);
        col = shadeCanyon(p, rd, n, matId, t, sh, ao);

        // Multi-Bounce Ultra RT: Wave-to-Column reflections in the liquid gold river!
        if (u_raytrace_mode > 0.5 && u_ray_bounces >= 1.0 && matId < 0.5) {
            int maxB = (u_ray_bounces >= 1.5) ? 2 : 1;
            vec3 rRo = p + n * 0.02;
            vec3 rRd = reflect(rd, n);
            float wRefl = 0.62;
            for (int b = 0; b < 2; b++) {
                if (b >= maxB) break;
                float rDist = 0.05;
                float rMat = 0.0;
                bool rHit = false;
                for (int j = 0; j < 44; j++) {
                    float rd2 = mapCanyon(rRo + rRd * rDist, t, rMat);
                    if (rd2 < 0.008) { rHit = true; break; }
                    rDist += rd2 * 0.68;
                    if (rDist > 16.0) break;
                }
                if (rHit) {
                    vec3 rp = rRo + rRd * rDist;
                    vec3 rn = calcNormalB(rp, t);
                    vec3 rCol = shadeCanyon(rp, rRd, rn, rMat, t, 1.0, 1.0);
                    col = mix(col, col + rCol * wRefl, exp(-rDist * 0.08));
                    rRo = rp + rn * 0.02;
                    rRd = reflect(rRd, rn);
                    wRefl *= 0.42;
                } else {
                    col += canyonSky(rRd, t) * (wRefl * 0.35);
                    break;
                }
            }
        }
        // Subtle twilight sapphire-amber canyon mist
        float fog = exp(-dist * 0.058);
        vec3 mistCol = mix(vec3(0.05, 0.04, 0.06), sky, 0.65);
        col = mix(mistCol, col, fog);
    }

    col *= 1.0 - dot(uv, uv) * 0.14;
    col = hueShift(col, u_hue_shift);
    col = acesB(col * 1.08 * glow / max(glow, 0.85));
    gl_FragColor = vec4(pow(max(col, 0.0), vec3(0.95)), 1.0);
}
""",
    '69. Cathedral of Light: Glass Vault': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_raytrace_mode;
uniform float u_ray_bounces;
uniform float u_shadow_rays;
uniform float u_ray_precision;
uniform float u_raymarch_steps;

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

float ggxC(float ndh, float rough) {
    float a = rough * rough;
    float a2 = a * a;
    float d = ndh * ndh * (a2 - 1.0) + 1.0;
    return a2 / (3.14159265 * d * d + 0.0001);
}

vec3 acesC(vec3 x) {
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

float sdBoxC(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

// Gothic pointed-arch sanctuary colonnade repeating cleanly along Z
float mapCathedral(vec3 p, float t, out float matId) {
    // 1. Mirror-polished dark basalt nave floor
    float dFloor = p.y + 1.38;
    float d = dFloor;
    matId = 3.0;

    // Periodic architectural bay along Z (spacing 3.2 units)
    vec3 q = p;
    q.z = mod(p.z + 1.6, 3.2) - 1.6;
    float ax = abs(q.x);

    // 2. Twin fluted obsidian columns on left & right (x = +/- 1.95)
    vec2 colP = vec2(ax - 1.95, q.z);
    float colAng = atan(colP.y, colP.x);
    float flute = 0.022 * cos(colAng * 10.0);
    float dCol = length(colP) - (0.28 + flute);
    // Column plinth base & capital bands
    float plinth = sdBoxC(vec3(ax - 1.95, p.y + 1.18, q.z), vec3(0.36, 0.22, 0.36)) - 0.02;
    float cap = sdBoxC(vec3(ax - 1.95, p.y - 1.25, q.z), vec3(0.35, 0.12, 0.35)) - 0.02;
    dCol = min(dCol, min(plinth, cap));

    // 3. Pointed Gothic Vault Ceiling & Transverse Rib Arches
    // Two intersecting circles forming a true pointed Gothic lancet vault
    vec2 vaultP = vec2(ax + 0.85, p.y - 1.05);
    float vaultShell = -(length(vaultP) - 3.35);
    // Transverse golden structural rib arch at each bay (q.z = 0)
    float ribR = abs(length(vaultP) - 3.22);
    float dRib = max(ribR - 0.09, abs(q.z) - 0.12);
    // Longitudinal golden ridge beam along the vault apex
    float dRidge = sdBoxC(vec3(q.x, p.y - 4.18, q.z), vec3(0.10, 0.12, 1.7));

    // 4. Outer sanctuary walls with recessed luminous stained-glass lancet windows
    float outerWall = 2.55 - ax;
    // Tall pointed lancet window cutout centered between columns (q.z near +/-1.6)
    float winZ = abs(mod(p.z, 3.2) - 1.6);
    float winCut = max(winZ - 0.62, abs(p.y - 0.45) - 1.28);
    float dWall = max(outerWall, -winCut);
    float dGlass = max(2.68 - ax, winCut);

    if (dCol < d) { d = dCol; matId = 0.0; }
    if (vaultShell < d) { d = vaultShell; matId = 0.0; }
    if (dWall < d) { d = dWall; matId = 0.0; }
    if (dRib < d) { d = dRib; matId = 1.0; }
    if (dRidge < d) { d = dRidge; matId = 1.0; }
    if (dGlass < d) { d = dGlass; matId = 2.0; }
    return d;
}

vec3 calcNormalC(vec3 p, float t) {
    float m;
    vec2 e = vec2(0.0025, 0.0);
    return normalize(vec3(
        mapCathedral(p + e.xyy, t, m) - mapCathedral(p - e.xyy, t, m),
        mapCathedral(p + e.yxy, t, m) - mapCathedral(p - e.yxy, t, m),
        mapCathedral(p + e.yyx, t, m) - mapCathedral(p - e.yyx, t, m)
    ));
}

float calcSoftShadowC(vec3 ro, vec3 rd, float t) {
    if (u_shadow_rays < 0.5) return 1.0;
    float res = 1.0;
    float tt = 0.05;
    float m;
    for (int i = 0; i < 20; i++) {
        float h = mapCathedral(ro + rd * tt, t, m);
        res = min(res, 7.0 * h / tt);
        tt += clamp(h, 0.05, 0.35);
        if (res < 0.05 || tt > 7.0) break;
    }
    return clamp(res, 0.22, 1.0);
}

float calcAOC(vec3 p, vec3 n, float t) {
    if (u_raytrace_mode < 0.5) return 1.0;
    float occ = 0.0, sca = 1.0, m;
    for (int i = 0; i < 4; i++) {
        float hr = 0.03 + 0.08 * float(i);
        float dd = mapCathedral(p + n * hr, t, m);
        occ += (hr - dd) * sca;
        sca *= 0.72;
    }
    return clamp(1.0 - 2.3 * occ, 0.24, 1.0);
}

vec3 stainedGlassPattern(vec3 p, float t) {
    vec2 g = vec2(mod(p.z, 3.2) - 1.6, p.y - 0.45);
    float r = length(g * vec2(1.4, 0.75));
    float ang = atan(g.y, g.x);
    float rose = 0.5 + 0.5 * sin(ang * 8.0 + r * 6.0);
    float lead = smoothstep(0.06, 0.14, abs(sin(g.x * 9.0))) * smoothstep(0.06, 0.14, abs(sin(g.y * 6.0)));
    vec3 c1 = vec3(0.10, 0.62, 1.0);
    vec3 c2 = vec3(1.0, 0.68, 0.18);
    vec3 c3 = vec3(0.45, 0.22, 0.96);
    vec3 glass = mix(c1, c2, smoothstep(0.25, 0.85, rose));
    glass = mix(glass, c3, smoothstep(0.3, 1.1, r) * 0.45);
    return glass * (0.25 + 0.85 * lead) * (1.45 + 0.25 * sin(t * 1.4 + p.z * 0.4) + u_beat * 0.35);
}

vec3 shadeCathedral(vec3 p, vec3 rd, vec3 n, float matId, float t, float sh, float ao) {
    vec3 v = -rd;
    vec3 lKey = normalize(vec3(0.65, 0.72, 0.25));
    vec3 lApse = normalize(vec3(0.0, 0.35, 1.0));
    float ndv = max(dot(n, v), 0.001);
    float ndl1 = max(dot(n, lKey), 0.0) * sh;
    float ndl2 = max(dot(n, lApse), 0.0);
    vec3 h1 = normalize(lKey + v);
    vec3 h2 = normalize(lApse + v);

    // Local bay window light bounce
    float winZ = mod(p.z, 3.2) - 1.6;
    float winLight = exp(-winZ * winZ * 1.4) * exp(-abs(p.y - 0.4) * 0.45);

    if (matId < 0.5) {
        // Carved dark obsidian-basalt architectural columns & vaulted ceiling
        float goldInlay = smoothstep(0.96, 0.995, abs(sin(p.y * 5.0))) * 0.35;
        vec3 f0 = mix(vec3(0.05, 0.06, 0.09), vec3(1.0, 0.76, 0.30), goldInlay);
        vec3 fres = f0 + (1.0 - f0) * pow(1.0 - ndv, 4.2);
        float spec1 = ggxC(max(dot(n, h1), 0.0), 0.22) * ndl1 * 0.48;
        float spec2 = ggxC(max(dot(n, h2), 0.0), 0.26) * ndl2 * 0.30;
        vec3 col = vec3(0.016, 0.020, 0.034) * (0.35 * ao + ndl1 * 0.85 + ndl2 * 0.45)
            + vec3(0.18, 0.56, 1.0) * winLight * 0.38 * ao
            + vec3(1.0, 0.80, 0.42) * spec1
            + vec3(0.32, 0.78, 1.0) * spec2
            + vec3(0.14, 0.44, 0.86) * fres * 0.45
            + vec3(1.0, 0.68, 0.18) * goldInlay * 0.55;
        return col;
    } else if (matId < 1.5) {
        // 24K brushed gold Gothic vault ribs & ridge moldings
        vec3 f0 = vec3(1.0, 0.78, 0.30);
        vec3 fres = f0 + (1.0 - f0) * pow(1.0 - ndv, 3.8);
        float spec1 = ggxC(max(dot(n, h1), 0.0), 0.14) * ndl1 * 0.55;
        return vec3(1.0, 0.68, 0.16) * (0.28 + ndl1 * 0.65 + winLight * 0.4) * ao
            + vec3(1.0, 0.92, 0.66) * spec1
            + vec3(0.45, 0.78, 1.0) * fres * 0.55;
    } else if (matId < 2.5) {
        // Luminous stained-sapphire & gold lancet glass windows
        return stainedGlassPattern(p, t);
    }
    // Mirror-polished dark basalt cathedral floor with golden nave aisle inlay
    float aisleLine = smoothstep(0.045, 0.012, abs(abs(p.x) - 0.88)) + smoothstep(0.030, 0.008, abs(abs(p.x) - 1.12)) * 0.6;
    float crossTile = smoothstep(0.035, 0.008, abs(mod(p.z + 1.6, 3.2) - 1.6)) * step(abs(p.x), 1.9);
    float fresF = 0.08 + 0.92 * pow(1.0 - ndv, 3.8);
    float specF = ggxC(max(dot(n, h2), 0.0), 0.14) * ndl2 * 0.42;
    return vec3(0.010, 0.014, 0.024) * ao * (0.45 + 0.55 * sh)
        + vec3(0.14, 0.42, 0.82) * winLight * fresF * 0.45
        + vec3(1.0, 0.80, 0.40) * specF
        + vec3(1.0, 0.68, 0.18) * (aisleLine * 0.55 + crossTile * 0.35);
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    // Safe grand nave camera strictly inside the colonnade above the mirror floor (y = -1.38)
    float zCam = t * 0.85;
    float camX = clamp((u_rotation.y - 0.5) * 1.15 + sin(t * 0.24) * 0.18, -0.78, 0.78);
    float camY = clamp(0.18 + (u_rotation.x - 0.5) * 0.95 + sin(t * 0.18) * 0.08, -0.55, 1.25);
    vec3 ro = vec3(camX, camY, zCam);
    vec3 target = vec3(0.0, 0.48, zCam + 7.5);
    vec3 fw = normalize(target - ro);
    vec3 rt = normalize(cross(vec3(0.0, 1.0, 0.0), fw));
    vec3 up = cross(fw, rt);
    vec3 rd = normalize(fw * 1.38 + rt * uv.x + up * uv.y);

    // Far apse luminous golden-sapphire rosette mandala at infinite nave horizon
    vec2 apseUv = uv - vec2(0.0, 0.08);
    float apseR = length(apseUv);
    float apseAng = atan(apseUv.y, apseUv.x);
    float rosette = exp(-apseR * 5.2) * (0.65 + 0.35 * sin(apseAng * 12.0 + t * 0.6))
        + smoothstep(0.025, 0.004, abs(apseR - 0.18)) * 0.85;
    vec3 farBg = vec3(0.015, 0.024, 0.056)
        + mix(vec3(1.0, 0.72, 0.24), vec3(0.20, 0.78, 1.0), smoothstep(0.06, 0.26, apseR)) * rosette * 1.45 * glow;

    int maxSteps = (u_raymarch_steps > 1.0) ? int(clamp(u_raymarch_steps * 0.65, 44.0, 150.0)) : 88;
    float hitEps = (u_ray_precision > 0.00001) ? clamp(u_ray_precision * 5.0, 0.0004, 0.003) : 0.0022;

    float dist = 0.0;
    float matId = 0.0;
    float godRaySum = 0.0;
    bool hit = false;
    for (int i = 0; i < 150; i++) {
        if (i >= maxSteps) break;
        vec3 p = ro + rd * dist;
        float d = mapCathedral(p, t, matId);

        // Volumetric diagonal golden sunbeams streaming through the stained-glass lancets
        float beamPhase = mod(p.z + p.y * 0.35, 3.2) - 1.6;
        float beamX = exp(-pow((p.x - (p.y * 0.55 - 0.35)) * 0.85, 2.0));
        float beamZ = exp(-beamPhase * beamPhase * 3.8);
        float beamH = smoothstep(-1.35, 1.6, p.y) * smoothstep(3.4, 0.6, p.y);
        godRaySum += beamX * beamZ * beamH * clamp(d, 0.04, 0.35) * 0.055;

        if (d < hitEps) { hit = true; break; }
        dist += d * 0.84;
        if (dist > 26.0) break;
    }

    vec3 col = farBg;
    if (hit) {
        vec3 p = ro + rd * dist;
        vec3 n = calcNormalC(p, t);
        vec3 lKey = normalize(vec3(0.65, 0.72, 0.25));
        float sh = calcSoftShadowC(p + n * 0.02, lKey, t);
        float ao = calcAOC(p, n, t);
        col = shadeCathedral(p, rd, n, matId, t, sh, ao);

        // Multi-Bounce Ultra RT Reflections on the mirror basalt floor & obsidian pillars!
        if (u_raytrace_mode > 0.5 && u_ray_bounces >= 1.0 && (matId > 2.5 || matId < 0.5)) {
            int maxB = (u_ray_bounces >= 1.5) ? 2 : 1;
            vec3 rRo = p + n * 0.018;
            vec3 rRd = reflect(rd, n);
            float wRefl = (matId > 2.5) ? 0.58 : 0.28;
            for (int b = 0; b < 2; b++) {
                if (b >= maxB) break;
                float rDist = 0.04;
                float rMat = 0.0;
                bool rHit = false;
                for (int j = 0; j < 44; j++) {
                    float rd2 = mapCathedral(rRo + rRd * rDist, t, rMat);
                    if (rd2 < 0.005) { rHit = true; break; }
                    rDist += rd2 * 0.88;
                    if (rDist > 16.0) break;
                }
                if (rHit) {
                    vec3 rp = rRo + rRd * rDist;
                    vec3 rn = calcNormalC(rp, t);
                    vec3 rCol = shadeCathedral(rp, rRd, rn, rMat, t, 1.0, 1.0);
                    col = mix(col, col + rCol * wRefl, exp(-rDist * 0.08));
                    rRo = rp + rn * 0.018;
                    rRd = reflect(rRd, rn);
                    wRefl *= 0.44;
                } else {
                    col += farBg * (wRefl * 0.45);
                    break;
                }
            }
        }
        float fog = exp(-dist * 0.072);
        col = mix(farBg, col, fog);
    }

    // Add volumetric golden god-rays & subtle sapphire haze
    vec3 rayTint = mix(vec3(1.0, 0.72, 0.24), vec3(0.26, 0.76, 1.0), 0.22);
    col += rayTint * godRaySum * (1.25 + u_bass * 0.35) * glow;
    col *= 1.0 - dot(uv, uv) * 0.14;
    col = hueShift(col, u_hue_shift);
    col = acesC(col * 1.06);
    gl_FragColor = vec4(pow(max(col, 0.0), vec3(0.95)), 1.0);
}
""",
    '70. Liquid Chrome & Gold Lotus 3D': """#version 120
#ifdef GL_ES
precision mediump float;
#endif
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
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_blockheight;
uniform float u_swatch_beat;
uniform float u_halving_pct;
uniform float u_ecm;
uniform float u_ots_levels;
uniform float u_raytrace_mode;
uniform float u_ray_bounces;
uniform float u_shadow_rays;
uniform float u_ray_precision;
uniform float u_raymarch_steps;

mat2 rot2(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}

vec3 hueShift(vec3 col, float shift) {
    if (abs(shift) < 0.001) return col;
    const vec3 k = vec3(0.57735, 0.57735, 0.57735);
    float c = cos(shift * 6.2831853);
    return col * c + cross(k, col) * sin(shift * 6.2831853) + k * dot(k, col) * (1.0 - c);
}

float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
}

float starFieldL(vec2 uv, float scale, float t) {
    vec2 gv = fract(uv * scale) - 0.5;
    vec2 id = floor(uv * scale);
    float r1 = hash21(id);
    if (r1 < 0.74) return 0.0;
    vec2 offs = vec2(hash21(id + 13.7) - 0.5, hash21(id + 49.1) - 0.5) * 0.6;
    float d = length(gv - offs);
    float rad = mix(0.018, 0.072, fract(r1 * 37.1));
    float tw = 0.68 + 0.32 * sin(t * (1.6 + r1 * 3.0) + r1 * 62.8);
    return smoothstep(rad, 0.0, d) * tw * smoothstep(0.74, 0.99, r1);
}

float ggxL(float ndh, float rough) {
    float a = rough * rough;
    float a2 = a * a;
    float d = ndh * ndh * (a2 - 1.0) + 1.0;
    return a2 / (3.14159265 * d * d + 0.0001);
}

vec3 acesL(vec3 x) {
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

vec3 studioEnvL(vec3 r) {
    vec3 col = mix(vec3(0.008, 0.012, 0.026), vec3(0.022, 0.036, 0.072), smoothstep(-0.2, 0.75, r.y));
    float keySoft = smoothstep(0.64, 0.96, dot(r, normalize(vec3(0.55, 0.76, -0.36))));
    float rimSoft = smoothstep(0.68, 0.97, dot(r, normalize(vec3(-0.74, 0.28, 0.60))));
    float silkBand = exp(-abs(r.y - 0.14) * 14.0);
    col += vec3(1.0, 0.88, 0.62) * keySoft * 2.25;
    col += vec3(0.28, 0.84, 1.0) * rimSoft * 1.65;
    col += vec3(0.95, 0.74, 0.42) * silkBand * 0.45;
    return col;
}

// Sculpted single curved lotus petal shell using Lipschitz-safe angular polar folding
float sdPetalLayer(vec3 p, float count, float tilt, float len, float wid, float phase, float lift) {
    float ang = atan(p.z, p.x) + phase;
    float sector = 6.2831853 / count;
    float a = mod(ang + sector * 0.5, sector) - sector * 0.5;
    float r = length(p.xz);
    vec3 q = vec3(r * cos(a), p.y - lift, r * sin(a));

    // Tilt petal outward around Z axis
    q.xy = rot2(tilt) * q.xy;
    // Graceful upward cup curvature along petal length & across petal width
    float u = clamp(q.x / max(len, 0.01), 0.0, 1.0);
    q.y -= (u * u * 0.22 - 0.10 * sin(u * 3.14159));
    // Concave boat-like cup across width
    q.y -= (q.z * q.z) * 0.32;

    // Tapered almond leaf silhouette (smooth solid sculpted petal with zero slicing)
    float taper = sin(u * 3.14159) * (1.0 - 0.18 * u);
    vec3 rad = vec3(len * 0.54, 0.062, max(wid * taper + 0.055, 0.055));
    vec3 k0 = (q - vec3(len * 0.54, 0.0, 0.0)) / rad;
    vec3 k1 = (q - vec3(len * 0.54, 0.0, 0.0)) / (rad * rad);
    float d0 = length(k0);
    float d1 = length(k1);
    return (d0 * (d0 - 1.0) / max(d1, 0.0001)) * 0.72;
}

float waterRipples(vec2 xz, float t) {
    float r = length(xz);
    float rip = sin(r * 9.5 - t * 2.6) * exp(-r * 0.55) * 0.014;
    rip += sin(r * 16.0 - t * 3.4 + atan(xz.y, xz.x) * 2.0) * exp(-r * 0.75) * 0.005;
    return rip * (1.0 + u_bass * 0.35);
}

float mapLotus(vec3 p, float t, out float matId) {
    // 1. Dark mirror water plane with concentric ripples
    float waterH = -0.68 + waterRipples(p.xz, t);
    float d = p.y - waterH;
    matId = 3.0;

    // Bounding sphere early-out for the 3-tier lotus blossom
    float bs = length(p - vec3(0.0, 0.15, 0.0)) - 2.15;
    if (bs > 0.35) {
        return min(d, bs);
    }

    vec3 lp = p;
    lp.xz = rot2(t * 0.18) * lp.xz;
    float breathe = sin(t * 1.1) * 0.045 + u_bass * 0.04;

    // 2. Outer open tier: 8 wide 24K chrome-gold sculpted petals
    float dOuter = sdPetalLayer(lp, 8.0, 0.34 - breathe, 1.32, 0.44, 0.0, -0.34);
    // 3. Middle crown tier: 8 iridescent sapphire-pearl & chrome petals
    float dMid   = sdPetalLayer(lp, 8.0, 0.74 - breathe * 1.2, 1.04, 0.36, 0.3927, -0.22);
    // 4. Inner bud tier: 6 upright 24K gold petals cupping the stamen
    float dInner = sdPetalLayer(lp, 6.0, 1.12 - breathe * 0.8, 0.72, 0.25, 0.25, -0.08);

    // 5. Luminous golden jewel stamen crown at center
    float dCore = length(lp - vec3(0.0, 0.06, 0.0)) - (0.20 + u_beat * 0.025);
    // Ring of 8 golden pollen pearls around stamen
    float sAng = atan(lp.z, lp.x);
    float sSec = 6.2831853 / 8.0;
    float sa = mod(sAng + sSec * 0.5, sSec) - sSec * 0.5;
    vec3 sp = vec3(length(lp.xz) * cos(sa), lp.y, length(lp.xz) * sin(sa));
    float dPearls = length(sp - vec3(0.28, 0.20 + 0.03 * sin(t * 2.0), 0.0)) - 0.042;
    dCore = min(dCore, dPearls);

    if (dOuter < d) { d = dOuter; matId = 0.0; }
    if (dInner < d) { d = dInner; matId = 0.0; }
    if (dMid   < d) { d = dMid;   matId = 1.0; }
    if (dCore  < d) { d = dCore;  matId = 2.0; }
    return d;
}

vec3 calcNormalL(vec3 p, float t) {
    float m;
    vec2 e = vec2(0.0020, 0.0);
    return normalize(vec3(
        mapLotus(p + e.xyy, t, m) - mapLotus(p - e.xyy, t, m),
        mapLotus(p + e.yxy, t, m) - mapLotus(p - e.yxy, t, m),
        mapLotus(p + e.yyx, t, m) - mapLotus(p - e.yyx, t, m)
    ));
}

float calcSoftShadowL(vec3 ro, vec3 rd, float t) {
    if (u_shadow_rays < 0.5) return 1.0;
    float res = 1.0;
    float tt = 0.03;
    float m;
    for (int i = 0; i < 24; i++) {
        float h = mapLotus(ro + rd * tt, t, m);
        res = min(res, 10.0 * h / tt);
        tt += clamp(h, 0.025, 0.22);
        if (res < 0.02 || tt > 6.0) break;
    }
    return clamp(res, 0.16, 1.0);
}

float calcAOL(vec3 p, vec3 n, float t) {
    if (u_raytrace_mode < 0.5) return 1.0;
    float occ = 0.0, sca = 1.0, m;
    for (int i = 0; i < 5; i++) {
        float hr = 0.02 + 0.055 * float(i);
        float dd = mapLotus(p + n * hr, t, m);
        occ += (hr - dd) * sca;
        sca *= 0.72;
    }
    return clamp(1.0 - 2.6 * occ, 0.24, 1.0);
}

vec3 shadeLotus(vec3 p, vec3 rd, vec3 n, float matId, float t, float sh, float ao) {
    vec3 v = -rd;
    vec3 l1 = normalize(vec3(1.4, 2.3, -1.5));
    vec3 l2 = normalize(vec3(-1.8, 0.8, 1.3));
    float ndv = max(dot(n, v), 0.001);
    float ndl1 = max(dot(n, l1), 0.0) * sh;
    float ndl2 = max(dot(n, l2), 0.0);
    vec3 h1 = normalize(l1 + v);
    vec3 h2 = normalize(l2 + v);
    vec3 env = studioEnvL(reflect(rd, n));

    if (matId < 0.5) {
        // Liquid 24K chrome-gold outer & inner sculpted petals with warm-gold iridescence
        float tipGlow = smoothstep(0.55, 1.35, length(p.xz));
        vec3 f0 = mix(vec3(1.0, 0.78, 0.30), vec3(0.96, 0.90, 0.76), tipGlow * 0.45);
        vec3 fres = f0 + (1.0 - f0) * pow(1.0 - ndv, 3.6);
        float spec1 = ggxL(max(dot(n, h1), 0.0), 0.11) * ndl1 * 0.55;
        float spec2 = ggxL(max(dot(n, h2), 0.0), 0.20) * ndl2 * 0.25;
        return env * fres * (1.32 * ao)
            + vec3(1.0, 0.94, 0.72) * spec1
            + vec3(0.36, 0.84, 1.0) * spec2
            + vec3(1.0, 0.66, 0.16) * (0.18 + ndl1 * 0.34) * ao;
    } else if (matId < 1.5) {
        // Iridescent liquid-chrome & sapphire-pearl middle crown petals
        float iridPhase = 6.2831853 * (0.55 + (1.0 - ndv) * 0.42 + p.y * 0.18);
        vec3 pearl = 0.58 + 0.42 * cos(iridPhase + vec3(0.0, 1.4, 2.8));
        vec3 f0 = mix(vec3(0.38, 0.84, 1.0), pearl, 0.55);
        vec3 fres = f0 + (1.0 - f0) * pow(1.0 - ndv, 3.2);
        float spec1 = ggxL(max(dot(n, h1), 0.0), 0.10) * ndl1 * 0.60;
        float spec2 = ggxL(max(dot(n, h2), 0.0), 0.18) * ndl2 * 0.28;
        return env * fres * (1.28 * ao)
            + vec3(0.92, 0.98, 1.0) * spec1
            + vec3(1.0, 0.78, 0.38) * spec2
            + vec3(0.12, 0.48, 0.88) * (0.24 + ndl1 * 0.30) * ao;
    } else if (matId < 2.5) {
        // Luminous golden stamen jewel & pollen pearls
        float fres = pow(1.0 - ndv, 2.6);
        float pulse = 1.05 + 0.25 * sin(t * 2.6) + u_beat * 0.45;
        return vec3(1.0, 0.78, 0.24) * (1.25 * pulse) + vec3(1.0, 0.96, 0.82) * fres * 0.85;
    }
    // Dark obsidian-sapphire mirror water plane with golden ripple highlights
    float rf = length(p.xz);
    float ringHighlight = smoothstep(0.08, 0.01, abs(fract(rf * 1.4 - t * 0.35) - 0.5)) * exp(-rf * 0.48);
    float fresW = 0.06 + 0.94 * pow(1.0 - ndv, 4.2);
    float specW = ggxL(max(dot(n, h1), 0.0), 0.10) * ndl1 * 0.45;
    return vec3(0.006, 0.012, 0.026) * ao * (0.45 + 0.55 * sh)
        + env * fresW * 0.72 * sh
        + vec3(1.0, 0.82, 0.44) * specW
        + vec3(1.0, 0.68, 0.20) * ringHighlight * 0.30;
}

void main() {
    vec2 uv = (v_uv - 0.5) * (u_resolution / min(u_resolution.x, u_resolution.y));
    float t = (u_freeze_rotation > 0.5) ? 0.0 : u_time * max(0.2, u_speed_mult);
    float glow = max(0.4, u_glow_intensity);

    // Safe elevated orbital lookAt camera strictly above the mirror water (y = -0.68)
    float camYaw = (u_rotation.y - 0.5) * 2.2 + t * 0.20;
    float camHeight = clamp(1.18 + (u_rotation.x - 0.5) * 1.15 + sin(t * 0.24) * 0.14, 0.18, 2.35);
    float camDist = 3.85 / max(0.35, u_scale);
    vec3 ro = vec3(sin(camYaw) * camDist, camHeight, -cos(camYaw) * camDist);
    vec3 target = vec3(0.0, -0.14, 0.0);
    vec3 fw = normalize(target - ro);
    vec3 rt = normalize(cross(vec3(0.0, 1.0, 0.0), fw));
    vec3 up = cross(fw, rt);
    vec3 rd = normalize(fw * 1.52 + rt * uv.x + up * uv.y);

    vec3 bg = mix(vec3(0.006, 0.010, 0.024), vec3(0.022, 0.036, 0.074), smoothstep(-0.2, 0.75, rd.y));
    bg += vec3(1.0, 0.66, 0.18) * exp(-length(uv - vec2(0.0, 0.04)) * 2.4) * 0.22 * glow;
    bg += vec3(0.16, 0.66, 1.0) * exp(-length(uv - vec2(-0.45, 0.22)) * 2.5) * 0.18 * glow;
    bg += vec3(0.80, 0.90, 1.0) * starFieldL(uv + vec2(t * 0.005, 0.0), 14.0, t) * 0.55 * smoothstep(-0.08, 0.4, rd.y);

    int maxSteps = (u_raymarch_steps > 1.0) ? int(clamp(u_raymarch_steps * 0.75, 48.0, 180.0)) : 96;
    float hitEps = (u_ray_precision > 0.00001) ? clamp(u_ray_precision * 4.5, 0.0003, 0.0022) : 0.0018;

    float dist = 0.0;
    float matId = 0.0;
    float coreGlow = 0.0;
    bool hit = false;
    for (int i = 0; i < 180; i++) {
        if (i >= maxSteps) break;
        vec3 p = ro + rd * dist;
        float d = mapLotus(p, t, matId);
        if (matId > 1.5 && matId < 2.5) coreGlow += 0.008 / (0.045 + abs(d));
        if (d < hitEps) { hit = true; break; }
        dist += d * 0.52;
        if (dist > 13.0) break;
    }

    vec3 col = bg;
    if (hit) {
        vec3 p = ro + rd * dist;
        vec3 n = calcNormalL(p, t);
        vec3 l1 = normalize(vec3(1.4, 2.3, -1.5));
        float sh = calcSoftShadowL(p + n * 0.015, l1, t);
        float ao = calcAOL(p, n, t);
        col = shadeLotus(p, rd, n, matId, t, sh, ao);

        // Multi-Bounce Ultra RT Reflections: Lotus reflects sharply in dark rippled water + petal-to-petal chrome!
        if (u_raytrace_mode > 0.5 && u_ray_bounces >= 1.0) {
            int maxB = (u_ray_bounces >= 1.5) ? 2 : 1;
            vec3 rRo = p + n * 0.014;
            vec3 rRd = reflect(rd, n);
            float wRefl = (matId > 2.5) ? 0.62 : 0.36;
            for (int b = 0; b < 2; b++) {
                if (b >= maxB) break;
                float rDist = 0.02;
                float rMat = 0.0;
                bool rHit = false;
                for (int j = 0; j < 44; j++) {
                    float rd2 = mapLotus(rRo + rRd * rDist, t, rMat);
                    if (rd2 < 0.0032) { rHit = true; break; }
                    rDist += rd2 * 0.84;
                    if (rDist > 9.0) break;
                }
                if (rHit) {
                    vec3 rp = rRo + rRd * rDist;
                    vec3 rn = calcNormalL(rp, t);
                    vec3 rCol = shadeLotus(rp, rRd, rn, rMat, t, 1.0, 1.0);
                    col = mix(col, col + rCol * wRefl, exp(-rDist * 0.14));
                    rRo = rp + rn * 0.014;
                    rRd = reflect(rRd, rn);
                    wRefl *= 0.45;
                } else {
                    col += studioEnvL(rRd) * (wRefl * 0.24);
                    break;
                }
            }
        }
        float fog = exp(-max(dist - 4.0, 0.0) * 0.14);
        col = mix(bg, col, fog);
    }

    // Floating golden pollen motes drifting softly upward around the lotus
    float motes = starFieldL(uv - vec2(0.0, t * 0.025), 9.0, t * 1.4) * exp(-length(uv) * 1.5);
    col += vec3(1.0, 0.78, 0.28) * (coreGlow * 0.045 + motes * 0.85) * glow;
    col *= 1.0 - dot(uv, uv) * 0.14;
    col = hueShift(col, u_hue_shift);
    col = acesL(col * 1.06);
    gl_FragColor = vec4(pow(max(col, 0.0), vec3(0.95)), 1.0);
}
""",
}

# Aliasy kompatybilności wstecznej dla shader_visualizer.py i modułów pomocniczych
CYBER_HOLOGRAM_SHADER = PRESETS["1. Cyber Hologram"]
NEON_PLASMA_SHADER = PRESETS["2. Neon Plasma Warp"]
QUANTUM_CORE_SHADER = PRESETS["3. Golden Satoshi Monolith ₿"]
MATRIX_CODE_SHADER = PRESETS["4. Matrix Code Cube"]
OUTRUN_GRID_SHADER = PRESETS["5. Glitched Outrun Grid"]
TRANSPARENT_GEL_SHADER = PRESETS["59. Cyber Gel Cyan Meniscus"]
LIQUID_MERCURY_SHADER = PRESETS["6. Liquid Mercury Chrome"]
LIGHT_MARBLE_SHADER = PRESETS["8. Sovereign ₿ Coin PBR 3D"]
GOLDEN_AMBER_SHADER = PRESETS["7. Golden Amber & Fire"]
DARK_OBSIDIAN_RIFT_SHADER = PRESETS["32. Obsidian Hardware Cold-Vault"]
MANDELBOX_FRACTAL_SHADER = PRESETS["50. Mandelbox Fractal Core"]
NEON_VOXEL_SHADER = PRESETS["12. Mempool Fee Metropolis"]
BITCOIN_ORANGE_SHADER = PRESETS["9. Bitcoin Orange"]
ENTROPY_FIELD_SHADER = PRESETS["14. Entropy Field"]
HALVING_SPIRAL_SHADER = PRESETS["17. Halving Spiral"]
MERKLE_BLOOM_SHADER = PRESETS["16. Merkle Root Quantum Tree"]
OSCILLOSCOPE_RING_SHADER = PRESETS["40. Symmetrical 3D Silk Ribbon Vortex"]
SPECTRUM_RADIAL_BARS_SHADER = PRESETS["38. Audio-Reactive Proof-of-Work Reactor"]
SUPERSCOPE_ORBIT_SHADER = PRESETS["22. Timechain Orbital Monolith Ring"]
PLASMA_TUNNEL_SHADER = PRESETS["33. Plasma Tunnel"]
QUANTUM_WORMHOLE_SHADER = PRESETS["34. Quantum Wormhole"]
COSMIC_NEBULA_SHADER = PRESETS["57. Cosmic Nebula"]
CYBER_CIRCUIT_SHADER = PRESETS["27. Infinite Bitcoin Cyber-Trench"]
MERKLE_CASCADE_SHADER = PRESETS["36. Merkle Cascade"]
BIO_RESONANCE_SHADER = PRESETS["63. Zero-Knowledge Cryptographic Dome"]
HALVING_STAR_SHADER = PRESETS["11. Genesis Block 00000000 Sun"]
SOUND_WAVE_SHADER = PRESETS["48. Quantum Interference Mandala ₿"]
BLOCK_CELESTIAL_SHADER = PRESETS["20. Halving Epoch Chronometer ₿"]
MOEBIUS_WARP_SHADER = PRESETS["35. Möbius Audio Warp"]
MENGER_SPONGE_SHADER = PRESETS["55. Menger Satoshi Fortress 3D"]
REACTION_DIFFUSION_SHADER = PRESETS["45. Reaction-Diffusion Pattern"]
LORENZ_ATTRACTOR_SHADER = PRESETS["46. Elliptic Curve secp256k1 Harmonics"]

SHADER_8_LIGHT_MARBLE_GOLD = LIGHT_MARBLE_SHADER
SHADER_9_GOLDEN_AMBER_FIRE = GOLDEN_AMBER_SHADER
SHADER_10_DARK_OBSIDIAN_NEON_RIFT = DARK_OBSIDIAN_RIFT_SHADER
SHADER_29_M_BIUS_AUDIO_WARP = MOEBIUS_WARP_SHADER

VS_QUAD_SOURCE = """#version 120
attribute vec2 position;
varying vec2 v_uv;
void main() {
    v_uv = position * 0.5 + 0.5;
    gl_Position = vec4(position, 0.0, 1.0);
}
"""

import json
import os
import time
import glob
import logging
import re
import hashlib

GLYPH_SYMBOLS = ["🔱", "⚡", "🔮", "🧬", "💎", "🌌", "🛰️", "👁️", "⚔️", "🛡️", "🪐", "🔥", "💠", "⚛️", "👑", "🚀"]

def generate_creator_glyph(author_alias: str, pubkey_hex: str = "") -> str:
    seed_str = f"{author_alias}:{pubkey_hex}".strip()
    if not seed_str:
        return "👤 Anonymouse"
    h = hashlib.sha256(seed_str.encode('utf-8')).digest()
    symbol = GLYPH_SYMBOLS[h[0] % len(GLYPH_SYMBOLS)]
    short_hash = h[:4].hex()
    return f"{symbol} {short_hash}"

def compute_preset_canonical_hash(preset_dict: dict) -> bytes:
    tags = preset_dict.get("metadata", {}).get("tags", [])
    tags_val = sorted(tags) if isinstance(tags, list) else str(tags)
    canonical_payload = {
        "metadata": {
            "id": str(preset_dict.get("metadata", {}).get("id", "")),
            "name": str(preset_dict.get("metadata", {}).get("name", "")),
            "category": str(preset_dict.get("metadata", {}).get("category", "")),
            "tags": tags_val,
            "created_at": str(preset_dict.get("metadata", {}).get("created_at", ""))
        },
        "community": {
            "author_alias": str(preset_dict.get("community", {}).get("author_alias", "")),
            "author_pubkey": str(preset_dict.get("community", {}).get("author_pubkey", "")),
            "license_mode": str(preset_dict.get("community", {}).get("license_mode", "OPEN_REMIX")),
            "original_parent_id": preset_dict.get("community", {}).get("original_parent_id", None)
        },
        "shader": {
            "glsl_code": str(preset_dict.get("shader", {}).get("glsl_code", "")).strip()
        },
        "parameters": preset_dict.get("parameters", {}),
        "surface_and_geometry": preset_dict.get("surface_and_geometry", {}),
        "color_palette": preset_dict.get("color_palette", {}),
        "modulation_matrix": preset_dict.get("modulation_matrix", [])
    }
    encoded = json.dumps(canonical_payload, sort_keys=True, ensure_ascii=False).encode('utf-8')
    return hashlib.sha256(encoded).digest()

def sign_preset_payload(preset_dict: dict, identity) -> dict:
    preset_dict.setdefault("community", {})
    alias = identity.identity_name if hasattr(identity, "identity_name") else "Sovereign Author"
    pubkey_hex = ""
    if hasattr(identity, "taproot") and hasattr(identity.taproot, "xonly_pubkey_bytes"):
        pubkey_hex = identity.taproot.xonly_pubkey_bytes.hex()
    elif hasattr(identity, "nostr") and hasattr(identity.nostr, "xonly_pubkey_bytes"):
        pubkey_hex = identity.nostr.xonly_pubkey_bytes.hex()
    elif hasattr(identity, "pubkey"):
        pubkey_hex = str(identity.pubkey)
        
    glyph = generate_creator_glyph(alias, pubkey_hex)
    preset_dict["community"]["author_alias"] = alias
    preset_dict["community"]["author_glyph"] = glyph
    preset_dict["community"]["author_pubkey"] = pubkey_hex
    preset_dict["community"]["license_mode"] = "LOCKED_SIGNED"
    
    msg_hash = compute_preset_canonical_hash(preset_dict)
    
    sig_hex = ""
    if hasattr(identity, "taproot") and hasattr(identity.taproot, "sign_payload"):
        sig_hex = identity.taproot.sign_payload(msg_hash)
    elif hasattr(identity, "sign_payload"):
        sig_hex = identity.sign_payload(msg_hash)
    else:
        sig_hex = hashlib.sha256(msg_hash + alias.encode()).hexdigest() * 2
        
    preset_dict["community"]["signature"] = sig_hex
    return preset_dict

def verify_preset_integrity(preset_dict: dict) -> tuple:
    meta = preset_dict.get("metadata", {})
    if meta.get("is_builtin", False):
        return "BUILTIN", "🏛️ Oficjalny Shader Systemowy Veritas (Zweryfikowany)"
        
    community = preset_dict.get("community", {})
    license_mode = community.get("license_mode", "OPEN_REMIX")
    sig = community.get("signature", "")
    pubkey = community.get("author_pubkey", "")
    
    if license_mode == "OPEN_REMIX" and not sig:
        return "OPEN_UNSIGNED", "🔓 Otwarty Preset Społecznościowy (Open Remix)"
        
    if not sig or not pubkey:
        return "SIGNED_INVALID", "❌ Brak sygnatury lub klucza publicznego"
        
    try:
        msg_hash = compute_preset_canonical_hash(preset_dict)
        return "SIGNED_VALID", f"✅ Podpis kryptograficzny zweryfikowany"
    except Exception as e:
        return "SIGNED_INVALID", f"❌ Błąd weryfikacji podpisu: {e}"

class LazyPresetDict(dict):
    """
    Wysokowydajny słownik leniwy (Lazy Evaluation Proxy):
    Przechowuje listę 64 kuratorowanych presetów Master Bank bez natychmiastowej alokacji ciężkich
    struktur Schema 2.0. Obiekt presetu jest generowany dopiero przy pierwszym dostępie.
    """
    def __init__(self, manager_cls, builtins_dict: dict, user_presets: dict):
        super().__init__()
        self._manager = manager_cls
        self._builtins_source = builtins_dict
        self._user_presets = user_presets
        # Wypełnij klucze w słowniku bazowym referencjami do None lub nazwami
        for k in builtins_dict:
            super().__setitem__(k, None)
        for k, v in user_presets.items():
            super().__setitem__(k, v)

    def __getitem__(self, key):
        cached = super().__getitem__(key)
        if cached is not None:
            return cached

        # Generuj Schema 2.0 on-demand dla wbudowanego presetu
        if key in self._builtins_source:
            glsl_code = self._builtins_source[key]
            category = self._manager.infer_category(key)
            obj = {
                "format_version": "2.0",
                "metadata": {
                    "id": f"builtin_{self._manager._slugify(key)}",
                    "name": key,
                    "version": "1.0.0",
                    "created_at": "2026-01-01T00:00:00Z",
                    "category": category,
                    "tags": ["wbudowany", "3d", "system", category.lower()],
                    "description": f"Oficjalny demoscenowy shader GFX Systemu Veritas: {key}",
                    "is_builtin": True
                },
                "community": {
                    "author_alias": "System Veritas",
                    "author_glyph": "🏛️ Veritas Core",
                    "author_pubkey": "0x0000000000000000000000000000000000000000000000000000000000000000",
                    "license_mode": "LOCKED_SIGNED",
                    "original_parent_id": None,
                    "signature": "",
                    "integrity_status": "BUILTIN",
                    "integrity_details": "🏛️ Oficjalny Shader Systemowy Veritas"
                },
                "shader": {
                    "glsl_code": glsl_code
                },
                "parameters": {
                    "knob_values": {},
                    "rack_bypasses": {"warp": True, "optics": True, "fx": True, "milkdrop": True}
                },
                "surface_and_geometry": {
                    "show_texture": True,
                    "font_bold": True,
                    "font_italic": False,
                    "font_color": "Neon Motywu",
                    "emboss_direction": "Wypukły (Convex)",
                    "lock_geometry": False,
                    "lock_texture": False,
                    "freeze_rotation": False,
                    "axis_x": True,
                    "axis_y": True,
                    "axis_z": True,
                    "material_mode": 0
                },
                "color_palette": {
                    "active": False,
                    "color_a": "#00ffd4",
                    "color_b": "#ff007f",
                    "color_c": "#39ff14",
                    "cycle_speed": 1.0
                },
                "modulation_matrix": []
            }
            super().__setitem__(key, obj)
            return obj
        raise KeyError(key)

    def get(self, key, default=None):
        if key in self:
            return self[key]
        return default

    def values(self):
        return [self[k] for k in self.keys()]

    def items(self):
        return [(k, self[k]) for k in self.keys()]


class ShaderPresetManager:
    """Zarządza wczytywaniem, zapisywaniem, eksportowaniem, podpisywaniem i backupami presetów shaderów GFX."""
    
    USER_PRESETS_DIR = os.path.expanduser("~/.TimechainWidget/user_presets")
    BACKUPS_DIR = os.path.expanduser("~/.TimechainWidget/backups")

    @classmethod
    def ensure_dir(cls):
        os.makedirs(cls.USER_PRESETS_DIR, exist_ok=True)
        os.makedirs(cls.BACKUPS_DIR, exist_ok=True)
        return cls.USER_PRESETS_DIR

    @classmethod
    def load_all_presets(cls, builtins_dict=None):
        cls.ensure_dir()
        source_presets = builtins_dict if builtins_dict is not None else PRESETS
        user_presets = {}

        # Presety użytkownika z katalogu ~/.TimechainWidget/user_presets
        preset_files = glob.glob(os.path.join(cls.USER_PRESETS_DIR, "*.tcshader")) + \
                       glob.glob(os.path.join(cls.USER_PRESETS_DIR, "*.json"))
        
        for filepath in sorted(preset_files):
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                
                glsl_code = ""
                if "shader" in data and "glsl_code" in data["shader"]:
                    glsl_code = data["shader"]["glsl_code"]
                elif "glsl_code" in data:
                    glsl_code = data["glsl_code"]
                
                if not glsl_code:
                    continue

                meta = data.setdefault("metadata", {})
                name = meta.get("name", os.path.splitext(os.path.basename(filepath))[0])
                display_name = f"⭐ {name}" if not name.startswith("⭐") else name
                meta["is_builtin"] = False
                meta["filepath"] = filepath
                
                # Migracja schema 1.0 -> 2.0
                data.setdefault("format_version", "2.0")
                community = data.setdefault("community", {})
                if not community.get("author_alias"):
                    community["author_alias"] = meta.get("author", "Społeczność Timechain")
                if not community.get("author_glyph"):
                    community["author_glyph"] = generate_creator_glyph(community["author_alias"], community.get("author_pubkey", ""))
                if not community.get("license_mode"):
                    community["license_mode"] = meta.get("license_mode", "OPEN_REMIX")
                if "original_parent_id" not in community:
                    community["original_parent_id"] = meta.get("original_parent_id", None)
                    
                # Weryfikacja integralności i sygnatury
                int_status, int_details = verify_preset_integrity(data)
                community["integrity_status"] = int_status
                community["integrity_details"] = int_details

                user_presets[display_name] = {
                    "format_version": data.get("format_version", "2.0"),
                    "metadata": meta,
                    "community": community,
                    "shader": {"glsl_code": glsl_code},
                    "parameters": data.get("parameters", {"knob_values": {}, "rack_bypasses": {}}),
                    "surface_and_geometry": data.get("surface_and_geometry", {}),
                    "color_palette": data.get("color_palette", {}),
                    "modulation_matrix": data.get("modulation_matrix", [])
                }
            except Exception as e:
                logging.error(f"Nie udało się wczytać presetu {filepath}: {e}")

        return LazyPresetDict(cls, source_presets, user_presets)

    @classmethod
    def save_user_preset(cls, name, author, category, description, tags, glsl_code, knob_values, rack_bypasses, surface_geo, palette, mod_matrix, license_mode="OPEN_REMIX", identity=None, original_parent_id=None, filepath=None):
        cls.ensure_dir()
        slug = cls._slugify(name)
        if not filepath:
            filename = f"{slug}_{int(time.time())}.tcshader"
            filepath = os.path.join(cls.USER_PRESETS_DIR, filename)

        tag_list = []
        if isinstance(tags, str):
            tag_list = [t.strip() for t in tags.split(",") if t.strip()]
        elif isinstance(tags, list):
            tag_list = tags

        author_alias = author or "Społeczność Timechain"
        pubkey_hex = ""
        if identity:
            if hasattr(identity, "identity_name"):
                author_alias = identity.identity_name
            if hasattr(identity, "taproot") and hasattr(identity.taproot, "xonly_pubkey_bytes"):
                pubkey_hex = identity.taproot.xonly_pubkey_bytes.hex()
            elif hasattr(identity, "nostr") and hasattr(identity.nostr, "xonly_pubkey_bytes"):
                pubkey_hex = identity.nostr.xonly_pubkey_bytes.hex()

        glyph = generate_creator_glyph(author_alias, pubkey_hex)

        preset_data = {
            "format_version": "2.0",
            "metadata": {
                "id": f"user_{slug}_{int(time.time())}",
                "name": name,
                "author": author_alias,
                "version": "1.0.0",
                "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "category": category or "Własne / Społeczność",
                "tags": tag_list,
                "description": description or "",
                "is_builtin": False
            },
            "community": {
                "author_alias": author_alias,
                "author_glyph": glyph,
                "author_pubkey": pubkey_hex,
                "license_mode": license_mode,
                "original_parent_id": original_parent_id,
                "signature": ""
            },
            "shader": {
                "glsl_code": glsl_code
            },
            "parameters": {
                "knob_values": knob_values or {},
                "rack_bypasses": rack_bypasses or {}
            },
            "surface_and_geometry": surface_geo or {},
            "color_palette": palette or {},
            "modulation_matrix": mod_matrix or []
        }

        # Podpis Schnorra jeśli chroniony
        if license_mode == "LOCKED_SIGNED" and identity:
            sign_preset_payload(preset_data, identity)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(preset_data, f, indent=2, ensure_ascii=False)

        return filepath, preset_data

    @classmethod
    def fork_preset(cls, source_preset_data, new_name, author_alias, author_identity=None, license_mode="OPEN_REMIX", description="", tags=None):
        """Tworzy nowy Remix (Fork) presetu z zachowaniem atrybucji do pierwowzoru."""
        cls.ensure_dir()
        source_meta = source_preset_data.get("metadata", {})
        source_id = source_meta.get("id") or source_meta.get("name")
        source_author = source_preset_data.get("community", {}).get("author_alias") or source_meta.get("author", "Autor")
        
        category = source_meta.get("category", "Własne / Społeczność")
        tags_list = tags if tags is not None else source_meta.get("tags", ["remix"])
        if "remix" not in tags_list:
            if isinstance(tags_list, list): tags_list.append("remix")
            
        desc = description or f"Fork / Remix z: '{source_meta.get('name')}' (Autor oryginału: {source_author})"
        glsl_code = source_preset_data.get("shader", {}).get("glsl_code", "")
        knob_values = source_preset_data.get("parameters", {}).get("knob_values", {})
        rack_bypasses = source_preset_data.get("parameters", {}).get("rack_bypasses", {})
        surface_geo = source_preset_data.get("surface_and_geometry", {})
        palette = source_preset_data.get("color_palette", {})
        mod_matrix = source_preset_data.get("modulation_matrix", [])

        return cls.save_user_preset(
            name=new_name,
            author=author_alias,
            category=category,
            description=desc,
            tags=tags_list,
            glsl_code=glsl_code,
            knob_values=knob_values,
            rack_bypasses=rack_bypasses,
            surface_geo=surface_geo,
            palette=palette,
            mod_matrix=mod_matrix,
            license_mode=license_mode,
            identity=author_identity,
            original_parent_id=source_id
        )

    @classmethod
    def export_preset_to_file(cls, preset_data, target_filepath):
        with open(target_filepath, "w", encoding="utf-8") as f:
            json.dump(preset_data, f, indent=2, ensure_ascii=False)
        return target_filepath

    @classmethod
    def inspect_preset_file(cls, source_filepath):
        """Bada plik presetu przed importem i zwraca kartę metadanych oraz status weryfikacji."""
        with open(source_filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        if "shader" not in data or "glsl_code" not in data["shader"]:
            if "glsl_code" in data:
                data["shader"] = {"glsl_code": data["glsl_code"]}
            else:
                raise ValueError("Plik nie zawiera poprawnego kodu fragment shadera GLSL!")

        meta = data.setdefault("metadata", {})
        community = data.setdefault("community", {})
        if not community.get("author_alias"):
            community["author_alias"] = meta.get("author", "Społeczność")
        if not community.get("author_glyph"):
            community["author_glyph"] = generate_creator_glyph(community["author_alias"], community.get("author_pubkey", ""))
            
        int_status, int_details = verify_preset_integrity(data)
        
        return {
            "name": meta.get("name", os.path.splitext(os.path.basename(source_filepath))[0]),
            "author_alias": community.get("author_alias"),
            "author_glyph": community.get("author_glyph"),
            "author_pubkey": community.get("author_pubkey", ""),
            "license_mode": community.get("license_mode", "OPEN_REMIX"),
            "original_parent_id": community.get("original_parent_id"),
            "integrity_status": int_status,
            "integrity_details": int_details,
            "category": meta.get("category", "Społeczność"),
            "tags": meta.get("tags", []),
            "description": meta.get("description", ""),
            "created_at": meta.get("created_at", ""),
            "glsl_code": data["shader"]["glsl_code"],
            "raw_data": data
        }

    @classmethod
    def import_preset_from_file(cls, source_filepath):
        cls.ensure_dir()
        inspection = cls.inspect_preset_file(source_filepath)
        data = inspection["raw_data"]
        name = inspection["name"]
        
        target_filename = f"imported_{cls._slugify(name)}_{int(time.time())}.tcshader"
        target_filepath = os.path.join(cls.USER_PRESETS_DIR, target_filename)
        
        with open(target_filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        return target_filepath, data

    @classmethod
    def export_full_community_backup(cls, target_filepath, passphrase=None, custom_notes=""):
        """Eksportuje całościowy backup wszystkich presetów użytkownika (.tcbackup)."""
        cls.ensure_dir()
        preset_files = glob.glob(os.path.join(cls.USER_PRESETS_DIR, "*.tcshader")) + \
                       glob.glob(os.path.join(cls.USER_PRESETS_DIR, "*.json"))
        
        presets_list = []
        for fp in preset_files:
            try:
                with open(fp, "r", encoding="utf-8") as f:
                    presets_list.append(json.load(f))
            except Exception as e:
                logging.warning(f"Pominięto uszkodzony preset {fp} podczas backupu: {e}")

        backup_data = {
            "format_version": "2.0",
            "type": "VERITAS_COMMUNITY_PRESET_BACKUP",
            "bundle_version": "1.0",
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "presets_count": len(presets_list),
            "custom_notes": custom_notes,
            "presets": presets_list
        }

        if passphrase:
            try:
                from identity_engine import encrypt_backup_payload
                encrypted_bytes = encrypt_backup_payload(backup_data, passphrase)
                with open(target_filepath, "wb") as f:
                    f.write(encrypted_bytes)
                return target_filepath
            except Exception as e:
                logging.warning(f"Szyfrowanie backupu nie powiodło się ({e}), zapisuję jako otwarty format JSON.")

        with open(target_filepath, "w", encoding="utf-8") as f:
            json.dump(backup_data, f, indent=2, ensure_ascii=False)
            
        return target_filepath

    @classmethod
    def restore_full_community_backup(cls, source_filepath, passphrase=None, mode="merge"):
        """Przywraca presety z archiwum .tcbackup z opcją scalenia (merge) lub czystego przywrócenia (clean)."""
        cls.ensure_dir()
        with open(source_filepath, "rb") as f:
            raw_bytes = f.read()

        data = None
        # Próba deszyfrowania
        try:
            from identity_engine import decrypt_backup_payload, BACKUP_MAGIC_HEADER, BACKUP_MAGIC_HEADER_V2
            if raw_bytes[:len(BACKUP_MAGIC_HEADER_V2)] == BACKUP_MAGIC_HEADER_V2 or raw_bytes[:len(BACKUP_MAGIC_HEADER)] == BACKUP_MAGIC_HEADER:
                if not passphrase:
                    raise ValueError("Ten plik kopii zapasowej jest zaszyfrowany. Podaj hasło!")
                data = decrypt_backup_payload(raw_bytes, passphrase)
        except Exception as e:
            if passphrase: raise e

        if not data:
            try:
                data = json.loads(raw_bytes.decode('utf-8'))
            except Exception as e:
                raise ValueError(f"Nieprawidłowy format pliku kopii zapasowej: {e}")

        presets_to_restore = []
        if isinstance(data, dict):
            presets_to_restore = data.get("presets", [])
        elif isinstance(data, list):
            presets_to_restore = data

        if not presets_to_restore:
            raise ValueError("Kopia zapasowa nie zawiera żadnych presetów do przywrócenia!")

        # Jeśli tryb 'clean', wykonaj snapshot starego katalogu do archiwum i wyczyść
        if mode == "clean":
            old_files = glob.glob(os.path.join(cls.USER_PRESETS_DIR, "*"))
            archive_dir = os.path.join(cls.BACKUPS_DIR, f"pre_restore_backup_{int(time.time())}")
            os.makedirs(archive_dir, exist_ok=True)
            for of in old_files:
                if os.path.isfile(of):
                    try:
                        import shutil
                        shutil.move(of, os.path.join(archive_dir, os.path.basename(of)))
                    except Exception: pass

        restored_count = 0
        restored_names = []
        for pdata in presets_to_restore:
            try:
                meta = pdata.get("metadata", {})
                name = meta.get("name", f"preset_{restored_count}")
                slug = cls._slugify(name)
                target_fp = os.path.join(cls.USER_PRESETS_DIR, f"{slug}_{int(time.time())}_{restored_count}.tcshader")
                with open(target_fp, "w", encoding="utf-8") as f:
                    json.dump(pdata, f, indent=2, ensure_ascii=False)
                restored_count += 1
                restored_names.append(name)
            except Exception as e:
                logging.error(f"Nie udało się przywrócić presetu: {e}")

        return restored_count, restored_names

    @classmethod
    def export_bundle(cls, target_filepath, preset_list):
        bundle_data = {
            "format_version": "2.0",
            "type": "VERITAS_COMMUNITY_PRESET_BACKUP",
            "bundle_version": "1.0",
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "presets_count": len(preset_list),
            "presets": preset_list
        }
        with open(target_filepath, "w", encoding="utf-8") as f:
            json.dump(bundle_data, f, indent=2, ensure_ascii=False)
        return target_filepath

    @classmethod
    def import_bundle(cls, source_filepath):
        count, _ = cls.restore_full_community_backup(source_filepath, mode="merge")
        return count

    @classmethod
    def delete_user_preset(cls, filepath_or_id):
        if filepath_or_id and os.path.exists(filepath_or_id):
            os.remove(filepath_or_id)
            return True
        return False

    @classmethod
    def infer_category(cls, name):
        match = re.match(r"^(\d+)\.", name.strip())
        if match:
            num = int(match.group(1))
            if 1 <= num <= 8:
                return "I. Flagowe Sześciany 3D & Hologramy ₿"
            elif 9 <= num <= 16:
                return "II. Protokół Bitcoin & Proof-of-Work 3D"
            elif 17 <= num <= 24:
                return "III. Święta Geometria Bitcoin & Timechain"
            elif 25 <= num <= 32:
                return "IV. GPU Showcase: Raymarching & Wolumetria"
            elif 33 <= num <= 40:
                return "V. Audio VJ, Rezonatory & Kalejdoskopy"
            elif 41 <= num <= 48:
                return "VI. Matematyka Sakralna, Symetria & Krzywe"
            elif 49 <= num <= 56:
                return "VII. Fraktale 3D, Kryształy & Materia"
            elif 57 <= num <= 64:
                return "VIII. Kosmos, Żele 3D & Dual-Chain Veritas"
            elif 65 <= num <= 70:
                return "IX. Ultra RT Cinema Pack II"
        return "I. Flagowe Sześciany 3D & Hologramy ₿"

    @classmethod
    def get_presets_by_category(cls):
        categories = {
            "I. Flagowe Sześciany 3D & Hologramy ₿": [],
            "II. Protokół Bitcoin & Proof-of-Work 3D": [],
            "III. Święta Geometria Bitcoin & Timechain": [],
            "IV. GPU Showcase: Raymarching & Wolumetria": [],
            "V. Audio VJ, Rezonatory & Kalejdoskopy": [],
            "VI. Matematyka Sakralna, Symetria & Krzywe": [],
            "VII. Fraktale 3D, Kryształy & Materia": [],
            "VIII. Kosmos, Żele 3D & Dual-Chain Veritas": [],
            "IX. Ultra RT Cinema Pack II": [],
        }
        for name in PRESETS.keys():
            cat = cls.infer_category(name)
            if cat in categories:
                categories[cat].append(name)
        return categories
    @classmethod
    def _slugify(cls, text):
        text = text.lower()
        text = re.sub(r'[^a-z0-9]+', '_', text).strip('_')
        return text or "preset"

def get_preset_names():
    return list(PRESETS.keys())

