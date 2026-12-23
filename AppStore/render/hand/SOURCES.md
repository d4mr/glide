# Sources

## In the images
- **Hand and forearm: "Hand Scan Sample", Digital Reality Lab.** Geometry (10.5M vertices) and the photographic colour texture (8192 px; the site says 16k).
  - https://www.digitalrealitylab.com/sample-model/
  - Terms on that page (read 23 Dec 2026): "free for personal and commercial use with credit to Digital Reality Lab wherever the work is published, including social media". Resale or free distribution on other websites, of the original **or any derivatives from the model**, is not allowed.
  - **Credit to show wherever the screenshots are published:** `3D scan by Digital Reality Lab (www.digitalrealitylab.com)`
  - **Keep the scan, `cache/` and `dl/` out of any public repository.** The scripts contain none of it.
  - The ZIP comes from a form on the site; it was put in `dl/drl/` by hand, not by a script.
- **MacBook Pro and iPhone models: Ranguel, CC BY**, as already used by `AppStore/render/shots.py` (see `site/render/devices.py`).

Nail, hair and relief maps, the rig, poses and hair strands are derived here from the scan.

## Downloaded, not used
- MakeHuman skins 01-03, CC0: https://static.makehumancommunity.org/assets/assetpacks/ (too coarse on the hands)
- Meta MHR body model, Apache 2.0: https://github.com/facebookresearch/MHR

## Looked at for pose or skin only, no pixels used
- The "Hand Test II" video, a stock photo of two hands on an iPhone, and Wikimedia Commons photos in `ref/grip`.

# Reproduce
1. Extract `Sample_Hand_CleanScan.zip` to `dl/drl/x/` here, then `PYTHON=<python> bash prepare-hand.sh` (two minutes, 1.6 GB in `cache/`). Python needs numpy, scipy, opencv-python-headless, scikit-image, pillow and OpenEXR; Blender is 5.2.
2. `PYTHON=<python> PLAYWRIGHT_FROM=<a project with playwright>/ bash finals.sh <work dir>` renders the five phone scenes. The laptop, phone and captures come from `.design/appstore-kit`, which is on this Mac and not in git.

| Script | Does |
|---|---|
| `load_scan.py`, `cage.py` | OBJ to numpy; recovers the scan's coarse level |
| `rig.py`, `naildir.py` | joints, bend axes, skin weights |
| `maps.py` | relief, nail mask and hair-free colour from the photograph |
| `pose.py` | solves the touching hand and the gripping hand against the phone, then moves every scanned vertex |
| `hairs.py` | traces the photographed hairs into strands |
| `skin.py`, `common.py` | skin, nail and hair materials |
| `shots.py`, `go.sh` | the scenes, lit by the two screens, with thin haze |
| `film.py` | the lens and sensor: bloom, colour fringing, falloff, grain |
