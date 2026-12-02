---
name: anime-code-animator
description: Create frame-by-frame 2D/2.5D anime-style videos purely with deterministic Python code (Pillow + FFmpeg). Use whenever the user asks to animate an anime scene, character, or shot frame-by-frame without using AI video or image generators.
---

# Code-Only Frame-by-Frame Anime Animator

## Hard Constraints
- NEVER use AI video generators, AI image generators, or diffusion APIs.
- Every frame, character rig, background layer, shadow, and effect MUST be drawn and animated deterministically in code.
- Always render sequential PNG frames and compile them with FFmpeg using `-c:v libx264 -pix_fmt yuv420p`.

## Visual Style & Animation Rules
1. **Timing (24 fps on 2s):** Export at 24 fps. Hold character poses for 2 frames ("on 2s", 12 unique drawings/sec) for an authentic anime cadence, while animating camera pans, speed lines, and falling petals "on 1s" (every frame).
2. **Linework & Cel Shading:** Draw with crisp dark ink outlines (2–4 px), flat base colors, and hard-edged cel shadows (no muddy airbrushing). Use 2x supersampling and downscale with Lanczos for smooth anti-aliased lines.
3. **Color Palette:** Load colors from `assets/palette.json` (warm skin tones, muted cel shadows, vibrant raglan blue, soft sky blue, sakura pink).
4. **2.5D Parallax:** Separate sky, distant skyline, midground buildings, street/crosswalk, and character into distinct depth layers that move at different speeds during camera pans.

## Workflow
1. Read `assets/palette.json` for colors and `scripts/render_anime.py` for the base renderer.
2. Customize the scene choreography, camera keyframes, character expressions/poses, and duration in Python.
3. Run the script to generate `frames/frame_0001.png` ... `frames/frame_XXXX.png` and compile `output.mp4`.
4. Verify `output.mp4` exists and is non-empty before presenting it.
