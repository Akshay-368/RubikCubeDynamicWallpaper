# Clean Uninstall & Fresh Restore Guide

This guide lets you safely delete this project (and/or uninstall Blender & Lively Wallpaper) to free laptop space, and later restore everything cleanly from GitHub with zero guesswork or errors.

---

## Disk Space Breakdown (What Actually Uses Space)

| Item | Approx. Size | Needed to Keep Wallpaper Running? |
| --- | ---: | --- |
| `RubikCubeWallpaper/` (code, `.blend`, previews, both MP4s) | **~49 MB** | No *(Lively already copied the MP4!)* |
| Lively's internal copy of `rubik_wallpaper.mp4` | **~34 MB** | Yes *(until you uninstall Lively)* |
| **Blender 5.3.1** (`C:\Program Files\Blender Foundation\Blender 5.3`) | **~940 MB (0.92 GB)** | **No** *(only needed if re-rendering)* |
| Lively Wallpaper `2.2.1.0` + WebView2 Runtime | ~300–500 MB | Yes |

> **Tip:** If you only want to save space while **keeping the wallpaper live**, just uninstall **Blender 5.3** (frees ~1 GB) and keep **Lively Wallpaper**!

---

## Part 1: Before You Delete Anything

1. **Merge your branches on GitHub** so `main` has everything when you clone later:
   - Open PR: **`feat/blender-animation` → `dev`** and merge.
   - Open PR: **`dev` → `main`** and merge.
   - *(If you skip this, just remember to run `git checkout feat/blender-animation` after cloning!)*
2. **Confirm nothing is uncommitted** (should print `nothing to commit, working tree clean`):
   ```powershell
   git -C c:\Users\aksha\RubikCubeWallpaper status
   ```

---

## Part 2: Clean Uninstall / Cleanup (Optional)

Run only the steps you want:

```powershell
# 1. Remove the local project folder (~49 MB)
#    (Safe even while Lively is running — Lively copied rubik_wallpaper.mp4 into its own library.)
Remove-Item -Recurse -Force c:\Users\aksha\RubikCubeWallpaper

# 2. Uninstall Blender 5.3.1 (frees ~0.92 GB; wallpaper keeps working!)
winget uninstall --id BlenderFoundation.Blender --exact

# 3. Uninstall Lively Wallpaper 2.2.1.0 (ONLY if you want to remove the live wallpaper too)
Stop-Process -Name Lively -Force -ErrorAction SilentlyContinue
winget uninstall --id rocksdanister.LivelyWallpaper --exact
```

*(Optional cleanup of leftover Lively library data if you uninstalled Lively:)*
```powershell
Remove-Item -Recurse -Force "$env:LOCALAPPDATA\Lively Wallpaper" -ErrorAction SilentlyContinue
```

> **Note:** Leave `Microsoft Edge WebView2 Runtime` and `Microsoft Visual C++ Redistributable` installed—many other Windows apps depend on them.

---

## Part 3: Fresh Restore From GitHub (Zero-Error Step-by-Step)

### Option A — Just Put the Wallpaper Back Live (Fastest, No Blender Needed!)

Because `runs/rubik_wallpaper.mp4` (`33.9 MB`) is stored right inside the GitHub repo, you do **not** need Python, NumPy, or Blender just to restore the live wallpaper!

1. **Clone the repo:**
   ```powershell
   git clone https://github.com/Akshay-368/RubikCubeDynamicWallpaper.git c:\Users\aksha\RubikCubeWallpaper
   cd c:\Users\aksha\RubikCubeWallpaper
   ```
   *(If you haven't merged into `main` yet, switch branch:)*
   ```powershell
   git checkout feat/blender-animation
   ```
   Verify `runs\rubik_wallpaper.mp4` exists:
   ```powershell
   Get-Item runs\rubik_wallpaper.mp4
   ```

2. **Install Lively Wallpaper `2.2.1.0`:**
   ```powershell
   winget install --id rocksdanister.LivelyWallpaper --exact --accept-package-agreements --accept-source-agreements
   ```
   - `winget` automatically installs both required dependencies (`Microsoft.VCRedist.2015+.x64` and `Microsoft.EdgeWebView2Runtime`).
   - Click **Yes** if Windows displays a UAC administrator prompt.

3. **Apply the wallpaper in Lively:**
   - Launch **Lively Wallpaper** (rainbow flower icon on Desktop / Start Menu).
   - Click **`+` (Add Wallpaper)** in the left sidebar.
   - Browse to (or drag and drop):
     ```text
     c:\Users\aksha\RubikCubeWallpaper\runs\rubik_wallpaper.mp4
     ```
   - Click **OK**—it immediately starts playing behind your desktop icons!

4. **Apply recommended laptop settings inside Lively (gear icon):**
   - **General → Start with Windows:** On
   - **Performance → Other application fullscreen:** `Pause`
   - **Performance → Laptop on battery:** `Pause` *(optional)*
   - **Wallpaper → Video Player:** `mpv`

5. **Optional:** Once Lively is playing it, Lively has its own copy inside `%LOCALAPPDATA%\Lively Wallpaper\Library\`, so you can even delete `c:\Users\aksha\RubikCubeWallpaper` again if you want!

---

### Option B — Full Dev Environment (Solver + Re-Rendering in Blender)

Follow Option A Step 1 first, then:

1. **Check Python (3.10+) & install NumPy:**
   ```powershell
   python --version
   pip install numpy
   ```
   *(If Python isn't installed: `winget install --id Python.Python.3.12 --exact`)*

2. **Verify the solver & all 23 unit tests:**
   ```powershell
   cd c:\Users\aksha\RubikCubeWallpaper
   python -m unittest cube_solver.test_cube -v
   ```

3. **Generate a fresh simplified scramble JSON (optional — use a new seed for a new scramble!):**
   ```powershell
   python -m cube_solver.main --seed 123 --colors-only --simplify --export-json runs/custom_solve.json
   ```

4. **Install Blender 5.3.1:**
   ```powershell
   winget install --id BlenderFoundation.Blender --exact --accept-package-agreements --accept-source-agreements
   ```
   Click **Yes** on the UAC prompt, then verify:
   ```powershell
   & "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --version
   ```
   *(No extra pip packages are needed for Blender—`bpy`, `bmesh`, and `mathutils` are bundled inside Blender's own Python!)*

5. **Rebuild `.blend` & render preview PNGs (fast, ~30–60s):**
   ```powershell
   & "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python blender_anim/build_and_animate.py -- --input runs/sample_solve_simplified.json --output-blend blender_anim/rubik_cube.blend --preview-dir blender_anim/previews
   ```

6. **Render a full `1920×1080 @ 30 fps` MP4 loop (~40–50 min on RTX 3050 laptop GPU):**
   ```powershell
   & "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background blender_anim/rubik_cube.blend --python-expr "import bpy; s=bpy.context.scene; s.render.image_settings.media_type='VIDEO'; s.render.ffmpeg.format='MPEG4'; s.render.ffmpeg.codec='H264'; s.render.ffmpeg.constant_rate_factor='HIGH'; s.render.ffmpeg.ffmpeg_preset='GOOD'; s.eevee.taa_render_samples=16; s.render.filepath=r'c:\Users\aksha\RubikCubeWallpaper\runs\rubik_wallpaper.mp4'; bpy.ops.render.render(animation=True)"
   ```
   > **Tip:** Plug in your charger and elevate the laptop back slightly for airflow while rendering to avoid thermal throttling.

---

## Troubleshooting Quick Reference

| Issue | Fix |
| --- | --- |
| `runs\rubik_wallpaper.mp4` missing after `git clone` | You cloned `main` before merging! Run `git checkout feat/blender-animation`. |
| Windows Settings won't pick `.mp4` | Windows Settings only accepts still pictures—always add `.mp4` inside **Lively Wallpaper** (`+`). |
| `Lively.exe setwp` didn't change the wallpaper | Normal on Lively v2.2.1.0 for unadded external files—add it through the `+` button in the Lively UI. |
| VS Code shows `Cannot find module 'bmesh'` / `'bpy'` | Harmless—editor is checking system Python 3.12 instead of Blender's bundled Python. Optionally run `pip install fake-bpy-module-latest`. |
| Cube looks all gray when opening `rubik_cube.blend` | Move mouse over the 3D viewport, press **`Z`** → **`Rendered`** (or **`Material Preview`**), and press **`Numpad 0`** for camera view. |
| Blender render feels very slow / laptop heats up | Plug in charger, ensure vents are clear, or lower `s.eevee.taa_render_samples` from `16` to `8`. |
| `winget` says package not found or fails | Run `winget source update` and retry the install command. |
| `git clone` asks for login on private repo | Sign in via Git Credential Manager or GitHub CLI (`gh auth login`). |
