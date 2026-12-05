# Veritas Notary Desktop `v21.6.0` (with `veritas-lite 1.1.3`)

> **Layer 3 — Sovereign Desktop Notary & Optional 60 FPS Visual Workbench**  
> **License:** Apache-2.0 (code + Rust core) · CC-BY-4.0 (documentation)

---

## Release Highlights

### Layer 1 Cryptographic Core (`veritas-lite 1.1.3`)
- Full delegation of desktop sealing, canonical evidence bundles (`veritas_ai_bundle_v1`), fail-closed verification, and epistemic mass computation to **`veritas-lite 1.1.3`** (bundled inside the portable Windows executable).
- Strict JSON canonicalization, NaN/Inf guards, dual-hash (`SHA-256` + `BLAKE2b-256`) commitment IDs, and BIP-340 Schnorr / BIP-86 domain separation (`m/8374'` vs `m/86'`).
- **Notary-First Default:** Hardware Wallet / Air-Gap PSBT signing by default; hot-wallet signing remains strictly opt-in.

### 3D Glass Plate HUD (`3d_glass_plate`)
- **Proportional Lower-Chamber Resizing (`40%–300%`)** via 4 controls: live bottom-bezel drag handle with glow pill, `Shift + Mouse Wheel` (±10%), right-click submenu, and Customizer slider with `100%` reset. Oscilloscope ribbons, kaleidoscope, and spectrum bars scale proportionally inside the chamber.
- **Atmospheric Cryogenic Mist & 3D Optical Details** (`glass_atmosphere_mist_enabled`): cached volumetric mist plume sprites, 7 multi-depth parallax plumes, curling vapor tendrils, internal glass caustics, suspended motes, L-reticle optics, vernier rails, rotating horological astrolabe, animated microcircuit data pulses, and cursor AR-sapphire sheen — profiled at **12.37 ms/frame (~60 FPS)**.

### Multi-Bounce Ray Tracing in 6 Flagship 3D Shaders
Connected real multi-bounce ray tracing, soft shadows, and ambient occlusion (`u_raytrace_mode`, `u_ray_bounces`, `u_shadow_rays`, `u_ray_precision`, `u_raymarch_steps`) in:
1. **`3. Golden Satoshi Monolith ₿`** — mirror reflections of orbital rings + soft shadows + AO
2. **`8. Sovereign ₿ Coin PBR 3D`** — physical cast shadows + crevice AO + metallic self-reflections
3. **`29. Liquid Gold Mercury Ocean`** — wave-to-wave mirror raytracing + wave soft self-shadows
4. **`30. Raytraced Crystal Prism Chamber`** — 2-bounce internal crystal raytracing + Total Internal Reflection + exit RGB dispersion
5. **`62. BTC / XTB Dual-Chain Helix 3D`** — rebuilt Euclidean capsule DNA helix with strand-to-strand reflections, metallic nucleotide sockets, soft shadows, and AO
6. **`63. Zero-Knowledge Cryptographic Dome`** — 2-bounce internal geodesic reflections + chromatic shift

### Packaging & Reliability
- Fixed PyInstaller bundling (`timechain.spec`) for PEP 660 editable `veritas-lite` installations, including `veritas-lite` distribution metadata.
- Verified frozen binary (`VeritasTimechain.exe --selftest`): **12/12 core modules OK**, `veritas_lite 1.1.3` detected inside the frozen runtime.

---

## Previews

![Veritas Notary Desktop v21.6.0 Hero Showcase](media/hero_showcase.png)

### Fail-Closed Sovereign Notary (`veritas-lite 1.1.3` — Default)
![Veritas Notary Widget](media/notary_workbench.png)

### Optional Desktop Visual Workbench (60 FPS OpenGL HUD & Multi-Bounce RT)
![3D Glass Plate HUD Showcase](media/hud_3d_glass_showcase.png)

![Flagship 3D Shaders — Multi-Bounce OpenGL Ultra Ray Tracing](media/shaders_ultra_rt_gallery.png)

---

## Release Artifacts & Verification

| File | Size | SHA-256 |
| --- | --- | --- |
| `VeritasNotaryDesktop-v21.6.0-win64-portable.zip` | 132.61 MB (417 files) | `e3b504732cffc1751423d1ffb7540662d2615d8f3a5701bc8b109d7bc29c921d` |
| `VeritasTimechain/VeritasTimechain.exe` (inside archive) | — | `5565ab1a6c16830682fe2afd58dc5d12faa7f6051fa8938813c5a2fcce784660` |
| `SHA256SUMS.txt` | 220 B | Checksum manifest |
| `VeritasNotaryDesktop-v21.6.0-win64-portable.zip.veritas.json` | 1.7 KB | `seal_id`: `blake2b_318969dc5c282df0d4fa2e35619e669651e565bad0ed21afb60db74bbd3d5ac5` |

### Verify Offline (Windows PowerShell)
```powershell
Get-FileHash .\VeritasNotaryDesktop-v21.6.0-win64-portable.zip -Algorithm SHA256
# Expected: E3B504732CFFC1751423D1FFB7540662D2615D8F3A5701BC8B109D7BC29C921D
```

### Verify Cryptographic Bundle (`veritas-lite >= 1.1.3`)
```bash
python -m veritas_lite.cli verify VeritasNotaryDesktop-v21.6.0-win64-portable.zip.veritas.json --content VeritasNotaryDesktop-v21.6.0-win64-portable.zip
# Expected: OK veritas_ai_bundle_v1
```

### Quick Self-Test After Extracting
```powershell
.\VeritasTimechain\VeritasTimechain.exe --selftest
```
