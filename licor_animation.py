"""
LI-COR 7815 Real-Time Data Animation
=====================================
Creates an MP4 video showing CO2 and H2O data plotting
second-by-second, simulating a live instrument feed.

Light theme — styled to match Dr. Laza's example dashboard.
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, FFMpegWriter
from datetime import datetime
import os

# ============================================================
# CONFIGURATION
# ============================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_FILE = os.path.join(BASE_DIR, "Day-2 TG15-01038-2025-10-06T100000.data")
OUTPUT_FILE = os.path.join(BASE_DIR, "output", "licor_realtime_animation.mp4")

# Video settings
FPS = 30
VIDEO_DURATION_SEC = 30
TOTAL_FRAMES = FPS * VIDEO_DURATION_SEC

# Colors
NAVY = '#0a0a5c'
DARK_NAVY = '#050530'
MID_BLUE = '#2a2a8c'
LIGHT_GRAY = '#f0f0f5'
BG_COLOR = '#ffffff'
GRID_COLOR = '#d0d0e0'
CO2_COLOR = '#1a6b3c'
H2O_COLOR = '#1a4a8c'
ACCENT_COLOR = '#cc4400'

# ============================================================
# PARSE DATA
# ============================================================
def parse_data(filepath):
    rows = []
    with open(filepath, "r") as f:
        for line in f:
            if line.startswith("DATA\t"):
                parts = line.strip().split("\t")
                rows.append(parts)

    cols = ["TAG", "SECONDS", "NANOSECONDS", "NDX", "DIAG", "REMARK",
            "DATE", "TIME", "H2O", "CO2", "CAVITY_P", "CAVITY_T",
            "LASER_PHASE_P", "LASER_T", "RESIDUAL", "RING_DOWN_TIME",
            "THERMAL_ENCLOSURE_T", "PHASE_ERROR", "LASER_T_SHIFT",
            "INPUT_VOLTAGE", "CHK"]

    df = pd.DataFrame(rows, columns=cols)
    df["CO2"] = pd.to_numeric(df["CO2"], errors="coerce")
    df["H2O"] = pd.to_numeric(df["H2O"], errors="coerce")
    df["CAVITY_T"] = pd.to_numeric(df["CAVITY_T"], errors="coerce")
    df["CAVITY_P"] = pd.to_numeric(df["CAVITY_P"], errors="coerce")
    df["REMARK"] = df["REMARK"].str.strip('"')

    df["EPOCH"] = pd.to_numeric(df["SECONDS"], errors="coerce")
    df["ELAPSED"] = df["EPOCH"] - df["EPOCH"].iloc[0]
    df["DATETIME"] = pd.to_datetime(df["DATE"] + " " + df["TIME"], errors="coerce")

    df = df.dropna(subset=["CO2", "H2O", "ELAPSED"])
    return df

print("Parsing data...")
df = parse_data(INPUT_FILE)
n_points = len(df)
print(f"  {n_points} data points loaded")
print(f"  Time range: {df['DATETIME'].iloc[0]} to {df['DATETIME'].iloc[-1]}")

points_per_frame = max(1, n_points // TOTAL_FRAMES)
print(f"  Video: {VIDEO_DURATION_SEC}s at {FPS}fps = {TOTAL_FRAMES} frames")
print(f"  {points_per_frame} data points per frame (~{points_per_frame}x speed)")

# Extract arrays
elapsed = df["ELAPSED"].values
co2 = df["CO2"].values
h2o = df["H2O"].values
remarks = df["REMARK"].values
datetimes = df["DATETIME"].values
cavity_t = df["CAVITY_T"].values
cavity_p = df["CAVITY_P"].values

# ============================================================
# SET UP FIGURE — Light theme
# ============================================================
plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.sans-serif': ['Arial', 'Helvetica', 'DejaVu Sans'],
    'font.size': 11,
    'axes.facecolor': BG_COLOR,
    'figure.facecolor': LIGHT_GRAY,
    'text.color': NAVY,
    'axes.labelcolor': NAVY,
    'xtick.color': '#444466',
    'ytick.color': '#444466',
    'mathtext.fontset': 'dejavusans',
    'mathtext.default': 'regular',
})

fig = plt.figure(figsize=(16, 9))

gs = fig.add_gridspec(2, 2, width_ratios=[3.5, 1.2], hspace=0.25, wspace=0.3,
                       left=0.07, right=0.97, top=0.88, bottom=0.08)

ax_co2 = fig.add_subplot(gs[0, 0])
ax_h2o = fig.add_subplot(gs[1, 0])
ax_info = fig.add_subplot(gs[:, 1])
ax_info.axis('off')

# ---- Title bar ----
fig.text(0.07, 0.95, "LI-COR 7815", fontsize=20, fontweight='bold',
         color=DARK_NAVY, fontfamily='sans-serif')
fig.text(0.07, 0.91, r"Real-Time CO$_2$ / H$_2$O Gas Monitoring  •  Day 2 Collection",
         fontsize=11, color=MID_BLUE, fontfamily='sans-serif')

# ---- CO2 subplot ----
ax_co2.set_ylabel(r"CO$_2$ (ppm)", fontsize=12, fontweight='bold', color=CO2_COLOR)
ax_co2.set_xlim(0, elapsed[-1])
ax_co2.set_ylim(co2.min() * 0.93, co2.max() * 1.07)
ax_co2.grid(True, alpha=0.4, color=GRID_COLOR, linewidth=0.5)
ax_co2.tick_params(labelbottom=False)
ax_co2.set_facecolor('#f8faf8')
line_co2, = ax_co2.plot([], [], color=CO2_COLOR, linewidth=1.2)
dot_co2, = ax_co2.plot([], [], 'o', color=CO2_COLOR, markersize=6, zorder=5)

# ---- H2O subplot ----
ax_h2o.set_xlabel("Elapsed Time (seconds)", fontsize=12, fontweight='bold', color=NAVY)
ax_h2o.set_ylabel(r"H$_2$O (ppm)", fontsize=12, fontweight='bold', color=H2O_COLOR)
ax_h2o.set_xlim(0, elapsed[-1])
ax_h2o.set_ylim(h2o.min() * 0.93, h2o.max() * 1.07)
ax_h2o.grid(True, alpha=0.4, color=GRID_COLOR, linewidth=0.5)
ax_h2o.set_facecolor('#f7f8fc')
line_h2o, = ax_h2o.plot([], [], color=H2O_COLOR, linewidth=1.2)
dot_h2o, = ax_h2o.plot([], [], 'o', color=H2O_COLOR, markersize=6, zorder=5)

for ax in [ax_co2, ax_h2o]:
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['bottom'].set_color('#aaaacc')
    ax.spines['left'].set_color('#aaaacc')
    ax.spines['bottom'].set_linewidth(0.8)
    ax.spines['left'].set_linewidth(0.8)

# ============================================================
# INFO PANEL
# ============================================================
info_base = dict(fontfamily='sans-serif', verticalalignment='top',
                 transform=ax_info.transAxes)

text_time = ax_info.text(0.05, 0.97, "", **info_base, fontsize=18,
                          color=DARK_NAVY, fontweight='bold')
text_date = ax_info.text(0.05, 0.91, "", **info_base, fontsize=10, color='#666688')

ax_info.plot([0.05, 0.95], [0.88, 0.88], transform=ax_info.transAxes,
             color='#ccccdd', linewidth=0.8, clip_on=False)

ax_info.text(0.05, 0.85, "LIVE READINGS", **info_base, fontsize=9,
             color='#888899', fontweight='bold', fontstyle='italic')

ax_info.text(0.05, 0.79, r"CO$_2$", **info_base, fontsize=10, color='#777788')
text_co2_val = ax_info.text(0.05, 0.74, "", **info_base, fontsize=16,
                             color=CO2_COLOR, fontweight='bold')

ax_info.text(0.05, 0.65, r"H$_2$O", **info_base, fontsize=10, color='#777788')
text_h2o_val = ax_info.text(0.05, 0.60, "", **info_base, fontsize=16,
                             color=H2O_COLOR, fontweight='bold')

ax_info.plot([0.05, 0.95], [0.54, 0.54], transform=ax_info.transAxes,
             color='#ccccdd', linewidth=0.8, clip_on=False)

ax_info.text(0.05, 0.51, "Cavity Temp", **info_base, fontsize=10, color='#777788')
text_temp = ax_info.text(0.05, 0.46, "", **info_base, fontsize=14, color=NAVY)

ax_info.text(0.05, 0.39, "Cavity Pressure", **info_base, fontsize=10, color='#777788')
text_pres = ax_info.text(0.05, 0.34, "", **info_base, fontsize=14, color=NAVY)

ax_info.plot([0.05, 0.95], [0.28, 0.28], transform=ax_info.transAxes,
             color='#ccccdd', linewidth=0.8, clip_on=False)

ax_info.text(0.05, 0.25, "Treatment", **info_base, fontsize=10, color='#777788')
text_remark = ax_info.text(0.05, 0.20, "", **info_base, fontsize=13,
                            color=ACCENT_COLOR, fontweight='bold')

ax_info.plot([0.05, 0.95], [0.12, 0.12], transform=ax_info.transAxes,
             color='#ccccdd', linewidth=0.8, clip_on=False)
ax_info.text(0.05, 0.09, "Instrument: LI-7815", **info_base, fontsize=9, color='#999999')
ax_info.text(0.05, 0.05, "SN: TG15-01038", **info_base, fontsize=9, color='#999999')
text_progress = ax_info.text(0.05, 0.01, "", **info_base, fontsize=8, color='#bbbbbb')

# Treatment change markers
treatment_changes = []
prev_remark = ""
for i, r in enumerate(remarks):
    if r != prev_remark and r != "":
        treatment_changes.append((i, r))
    prev_remark = r

# ============================================================
# ANIMATION
# ============================================================
drawn_vlines = set()

def update(frame):
    idx = min((frame + 1) * points_per_frame, n_points)

    line_co2.set_data(elapsed[:idx], co2[:idx])
    line_h2o.set_data(elapsed[:idx], h2o[:idx])

    if idx > 0:
        dot_co2.set_data([elapsed[idx-1]], [co2[idx-1]])
        dot_h2o.set_data([elapsed[idx-1]], [h2o[idx-1]])

        i = idx - 1
        dt = pd.Timestamp(datetimes[i])
        text_time.set_text(dt.strftime("%H:%M:%S"))
        text_date.set_text(dt.strftime("%B %d, %Y"))
        text_co2_val.set_text(f"{co2[i]:.2f} ppm")
        text_h2o_val.set_text(f"{h2o[i]:.1f} ppm")
        text_temp.set_text(f"{cavity_t[i]:.2f} °C")
        text_pres.set_text(f"{cavity_p[i]:.2f} kPa")

        current_remark = remarks[i] if remarks[i] != "" else "—"
        text_remark.set_text(current_remark)

        pct = idx / n_points * 100
        text_progress.set_text(f"{idx:,} / {n_points:,} pts ({pct:.0f}%)")

    for ci, (change_idx, label) in enumerate(treatment_changes):
        if change_idx < idx and ci not in drawn_vlines:
            drawn_vlines.add(ci)
            for ax in [ax_co2, ax_h2o]:
                ax.axvline(elapsed[change_idx], color=ACCENT_COLOR, alpha=0.35,
                          linewidth=0.7, linestyle='--')

    return line_co2, line_h2o, dot_co2, dot_h2o

print("\nRendering animation...")
anim = FuncAnimation(fig, update, frames=TOTAL_FRAMES, blit=False, repeat=False)

writer = FFMpegWriter(fps=FPS, bitrate=4000,
                      extra_args=['-vcodec', 'libx264', '-pix_fmt', 'yuv420p'])
anim.save(OUTPUT_FILE, writer=writer)
print(f"Saved to {OUTPUT_FILE}")
plt.close()
