# LI-7815 Gas Exchange Analysis

Python pipeline for processing raw LI-7815 cavity ring-down spectroscopy data files, computing CO₂ and H₂O flux metrics, and generating publication-ready figures and an Excel summary workbook.

## What it does

1. **Parses** raw `.data` files from the LI-7815 analyzer
2. **Segments** measurements by treatment label (REMARK field)
3. **Calculates** delta CO₂ / H₂O (initial − final) and classifies each treatment as source or sink
4. **Runs linear regressions** (slope, intercept, R², p-value) per treatment per gas
5. **Exports** a formatted Excel workbook (summary + regression + notes sheets)
6. **Generates figures**:
   - Source/sink bar chart (CO₂ and H₂O deltas)
   - Absolute and relative time series per treatment
   - Per-treatment regression scatter plots with equations and R²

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

Python 3.8+ recommended.

## Usage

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
