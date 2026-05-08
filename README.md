# LI-7815 Gas Exchange Analysis

Python pipeline for processing raw LI-7815 cavity ring-down spectroscopy data files, computing CO₂ and H₂O flux metrics, and generating publication-ready figures and an Excel summary workbook.

## Scripts

### `licor_analysis.py` — Data analysis pipeline

1. **Parses** raw `.data` files from the LI-7815 analyzer
2. **Segments** measurements by treatment label (REMARK field)
3. **Calculates** delta CO₂ / H₂O (initial − final) and classifies each treatment as source or sink
4. **Runs linear regressions** (slope, intercept, R², p-value) per treatment per gas
5. **Exports** a formatted Excel workbook (summary + regression + notes sheets)
6. **Generates figures**:
   - Source/sink bar chart (CO₂ and H₂O deltas)
   - Absolute and relative time series per treatment
   - Per-treatment regression scatter plots with equations and R²

### `licor_animation.py` — Real-time data animation

Produces a 30-second MP4 video (900 frames at 30 fps) simulating live instrument monitoring:

- Animates CO₂ and H₂O traces drawing second-by-second on a light-theme dashboard
- Right-side info panel shows live-updating timestamp, CO₂ (ppm), H₂O (ppm), cavity temperature, cavity pressure, and current treatment label
- Treatment changes are marked with dashed vertical lines
- Covers the full 2-hour dataset at ~8× real time

**Additional requirement:** `ffmpeg` must be installed system-wide (`winget install ffmpeg` on Windows).

## Treatment code format

Labels in the REMARK field follow the pattern `Day-NGySwTxt_Rr[*]`:

| Token | Meaning |
|-------|---------|
| `G1` / `G2` | Group 1 / Group 2 |
| `S1` / `S2` | Soil type 1 / Soil type 2 |
| `T1c` / `T1t` | Treatment 1 control / treatment |
| `R1`–`R4` | Replication number |
| `*` | Repeated measurement |

## Requirements

```bash
pip install pandas numpy matplotlib scipy openpyxl
```

Python 3.8+ recommended. `ffmpeg` required for animation (see above).

## Usage

### Analysis

1. Place your `.data` file in the project directory.
2. Edit the configuration block at the top of `licor_analysis.py`:

```python
INPUT_FILE   = "your-file.data"   # path to the .data file
OUTPUT_DIR   = "output"           # where Excel + figures are saved
BASELINE_CO2 = 600                # ppm — used for relative time series
BASELINE_H2O = 15000              # ppm — used for relative time series
```

3. Run:

```bash
python licor_analysis.py
```

Outputs are written to `output/`:

### Animation

1. Edit `INPUT_FILE` / `OUTPUT_FILE` at the top of `licor_animation.py` if needed (defaults to the Day 2 file).
2. Adjust `VIDEO_DURATION_SEC` or `FPS` as needed.
3. Run:

```bash
python licor_animation.py
```

The MP4 is saved to `output/licor_realtime_animation.mp4`.

### Analysis outputs

```
output/
├── LI7815_Analysis.xlsx
└── figures/
    ├── 01_source_sink_bar.png
    ├── 02a_timeseries_co2_absolute.png
    ├── 02b_timeseries_h2o_absolute.png
    ├── 02c_timeseries_co2_relative.png
    ├── 02d_timeseries_h2o_relative.png
    ├── 03a_regression_co2.png
    └── 03b_regression_h2o.png
```

## Instrument

**LI-7815** — LI-COR CO₂/H₂O Trace Gas Analyzer (cavity ring-down spectroscopy)
