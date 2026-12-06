# Whiskers & Wings — Organization Profile & Brand Assets

This repository powers the [`whiskers-and-wings`](https://github.com/whiskers-and-wings) GitHub organization profile and stores the adaptive Light/Dark vector artwork and upload-ready PNG brand assets.

## Contents

- [`profile/README.md`](profile/README.md) — Organization homepage rendered at `https://github.com/whiskers-and-wings`.
- `assets/` — GitHub-CSP-compliant adaptive Light & Dark SVGs:
  - `org-banner-light.svg` / `org-banner-dark.svg` — Organization hero banner (`1280×360`).
  - `sanctuaries-strip-light.svg` / `sanctuaries-strip-dark.svg` — Three-sanctuary showcase strip (`1280×260`).
  - `repo-banner-light.svg` / `repo-banner-dark.svg` — Adaptive hero banner for [`whiskers-and-wings/whiskers-and-wings`](https://github.com/whiskers-and-wings/whiskers-and-wings) (`1280×280`).
- `brand/` — High-resolution PNGs for GitHub Settings uploads:
  - `org-avatar.png` — Organization avatar (`1024×1024`).
  - `social-preview-app.png` — Social preview card for `whiskers-and-wings/whiskers-and-wings` (`1280×640`).
  - `social-preview-site.png` — Social preview / OpenGraph card for `whiskers-and-wings.github.io` (`1280×640`).
- `scripts/generate_art.py` — Deterministic stdlib Python generator matching the palettes and botanical artwork of `Sources/WhiskersAndWings/`.

## Regenerating Assets

```bash
python3 scripts/generate_art.py
```

## License

Organization profile artwork and brand assets are copyright © 2026 Whiskers & Wings and licensed under the **Creative Commons Attribution-NonCommercial-NoDerivatives 4.0 International (CC BY-NC-ND 4.0)** license — see [`LICENSE`](LICENSE).
