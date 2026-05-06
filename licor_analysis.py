"""
LI-7815 Gas Exchange Analysis Script
=====================================
Parses LI-7815 .data files, calculates delta CO2/H2O,
runs regression, and generates all outputs (Excel + figures).

Usage:
    1. Update the INPUT_FILE path below to point to your .data file
    2. Run: python licor_analysis.py
    3. Outputs will be saved to the OUTPUT_DIR folder

Requirements:
    pip install pandas numpy matplotlib scipy openpyxl
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy import stats
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import re
import os

# ============================================================
# CONFIGURATION — Update these before running
# ============================================================
INPUT_FILE = "Day-2 TG15-01038-2025-10-06T100000.data"
OUTPUT_DIR = "output"
BASELINE_CO2 = 600      # ppm — common starting point for relative CO2
BASELINE_H2O = 15000    # ppm — common starting point for relative H2O

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(os.path.join(OUTPUT_DIR, "figures"), exist_ok=True)


# ============================================================
# PHASE 1: PARSE THE RAW DATA FILE
# ============================================================
def parse_data_file(filepath):
    """Read the LI-7815 .data file and return a cleaned DataFrame."""
    lines = []
    with open(filepath, "r") as f:
        for line in f:
            if line.startswith("DATA\t"):
                lines.append(line.strip().split("\t"))

    cols = [
        "TYPE", "SECONDS", "NANOSECONDS", "NDX", "DIAG", "REMARK",
        "DATE", "TIME", "H2O", "CO2", "CAVITY_P", "CAVITY_T",
        "LASER_PHASE_P", "LASER_T", "RESIDUAL", "RING_DOWN_TIME",
        "THERMAL_ENCLOSURE_T", "PHASE_ERROR", "LASER_T_SHIFT",
        "INPUT_VOLTAGE", "CHK"
    ]

    df = pd.DataFrame(lines, columns=cols)
    df["CO2"] = pd.to_numeric(df["CO2"], errors="coerce")
    df["H2O"] = pd.to_numeric(df["H2O"], errors="coerce")
    df["SECONDS"] = pd.to_numeric(df["SECONDS"], errors="coerce")
    df["REMARK"] = df["REMARK"].str.strip('"')

    print(f"Total rows read: {len(df)}")
    return df


# ============================================================
# PHASE 2: SEGMENT BY TREATMENT AND CLEAN
# ============================================================
def segment_treatments(df):
    """Split data into groups by REMARK label, add elapsed time."""
    labeled = df[df["REMARK"] != ""].copy()
    print(f"Labeled rows: {len(labeled)}")
    print(f"Unique treatments: {labeled['REMARK'].nunique()}")

    groups = {}
    for name, grp in labeled.groupby("REMARK"):
        grp = grp.sort_values("SECONDS").reset_index(drop=True)
        grp["elapsed"] = grp["SECONDS"] - grp["SECONDS"].iloc[0]
        groups[name] = grp

    # Report what was found
    print("\nTreatments found:")
    for name in sorted(groups):
        n = len(groups[name])
        flag = " [!] TOO FEW ROWS" if n < 2 else ""
        print(f"  {name}: {n} rows{flag}")

    return groups


def parse_treatment_code(name):
    """Extract Group, Soil, Replication from a remark like Day-2G1S1R1."""
    match = re.match(
        r"Day-2(?:G(\d+))?(?:S(\d+))?(?:T(\d+)(c|t))?R(\d+)(\*)?", name
    )
    if not match:
        return "", "", "", ""

    group_id = match.group(1) or ""
    soil_id = match.group(2) or ""
    rep_id = match.group(5) or ""
    is_repeat = "*" if match.group(6) else ""
    trt_code = match.group(3) or ""
    trt_type = match.group(4) or ""

    group_label = f"G{group_id}" if group_id else (f"T{trt_code}{trt_type}" if trt_code else "")
    soil_label = f"S{soil_id}" if soil_id else ""
    rep_label = f"R{rep_id}{is_repeat}"

    return group_label, soil_label, rep_label, name.replace("Day-2", "")


# ============================================================
# PHASE 3: CALCULATE DELTAS AND REGRESSIONS
# ============================================================
def calculate_results(groups):
    """Compute delta values and linear regressions for each treatment."""
    summary_rows = []
    regression_rows = []

    for i, name in enumerate(sorted(groups), 1):
        grp = groups[name]

        if len(grp) < 2:
            print(f"SKIPPING {name} — only {len(grp)} row(s)")
            continue

        # Initial and final values
        co2_init = grp["CO2"].iloc[0]
        co2_final = grp["CO2"].iloc[-1]
        h2o_init = grp["H2O"].iloc[0]
        h2o_final = grp["H2O"].iloc[-1]

        # Delta: Initial - Final (positive = sink)
        delta_co2 = co2_init - co2_final
        delta_h2o = h2o_init - h2o_final

        group_label, soil_label, rep_label, trt_label = parse_treatment_code(name)

        summary_rows.append({
            "Si.No": i,
            "Treatment": trt_label,
            "Group": group_label,
            "Soil": soil_label,
            "Replication": rep_label,
            "CO2_Initial (ppm)": round(co2_init, 2),
            "CO2_Final (ppm)": round(co2_final, 2),
            "Delta_CO2 (ppm)": round(delta_co2, 2),
            "CO2_Behavior": "Sink" if delta_co2 > 0 else "Source",
            "H2O_Initial (ppm)": round(h2o_init, 2),
            "H2O_Final (ppm)": round(h2o_final, 2),
            "Delta_H2O (ppm)": round(delta_h2o, 2),
            "H2O_Behavior": "Sink" if delta_h2o > 0 else "Source",
            "Duration (s)": int(grp["elapsed"].iloc[-1]),
            "N_Points": len(grp),
        })

        # Linear regression
        x = grp["elapsed"].values
        slope_co2, int_co2, r_co2, p_co2, _ = stats.linregress(x, grp["CO2"].values)
        slope_h2o, int_h2o, r_h2o, p_h2o, _ = stats.linregress(x, grp["H2O"].values)

        regression_rows.append({
            "Treatment": trt_label,
            "CO2_Slope (ppm/s)": round(slope_co2, 4),
            "CO2_Intercept": round(int_co2, 2),
            "CO2_R2": round(r_co2**2, 4),
            "CO2_p_value": f"{p_co2:.2e}",
            "CO2_Equation": f"y = {slope_co2:.4f}x + {int_co2:.2f}",
            "H2O_Slope (ppm/s)": round(slope_h2o, 4),
            "H2O_Intercept": round(int_h2o, 2),
            "H2O_R2": round(r_h2o**2, 4),
            "H2O_p_value": f"{p_h2o:.2e}",
            "H2O_Equation": f"y = {slope_h2o:.4f}x + {int_h2o:.2f}",
        })

    return pd.DataFrame(summary_rows), pd.DataFrame(regression_rows)


# ============================================================
# PHASE 4a: CREATE EXCEL WORKBOOK
# ============================================================
def create_excel(summary_df, regression_df, output_path):
    """Build a formatted Excel workbook with summary, regression, and notes."""
    wb = Workbook()

    header_font = Font(name="Arial", bold=True, size=11, color="FFFFFF")
    header_fill = PatternFill("solid", fgColor="2E86AB")
    data_font = Font(name="Arial", size=10)
    sink_fill = PatternFill("solid", fgColor="D4EDDA")
    source_fill = PatternFill("solid", fgColor="F8D7DA")
    thin_border = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"), bottom=Side(style="thin"),
    )

    # --- Sheet 1: Summary ---
    ws1 = wb.active
    ws1.title = "Summary_Delta"
    ws1.merge_cells("A1:O1")
    ws1["A1"] = "LI-7815 Gas Exchange Analysis — Summary Table"
    ws1["A1"].font = Font(name="Arial", bold=True, size=14, color="2E86AB")
    ws1["A1"].alignment = Alignment(horizontal="center")

    cols = list(summary_df.columns)
    for c, col_name in enumerate(cols, 1):
        cell = ws1.cell(row=3, column=c, value=col_name)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
        cell.border = thin_border

    for r, row in summary_df.iterrows():
        for c, col_name in enumerate(cols, 1):
            cell = ws1.cell(row=r + 4, column=c, value=row[col_name])
            cell.font = data_font
            cell.border = thin_border
            cell.alignment = Alignment(horizontal="center")
            if col_name in ("CO2_Behavior", "H2O_Behavior"):
                cell.fill = sink_fill if row[col_name] == "Sink" else source_fill

    for c in range(1, len(cols) + 1):
        ws1.column_dimensions[get_column_letter(c)].width = 16

    # --- Sheet 2: Regression ---
    ws2 = wb.create_sheet("Regression_Analysis")
    ws2.merge_cells("A1:K1")
    ws2["A1"] = "Regression Analysis — CO₂ and H₂O Fluxes per Treatment"
    ws2["A1"].font = Font(name="Arial", bold=True, size=14, color="2E86AB")
    ws2["A1"].alignment = Alignment(horizontal="center")

    reg_cols = list(regression_df.columns)
    for c, col_name in enumerate(reg_cols, 1):
        cell = ws2.cell(row=3, column=c, value=col_name)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
        cell.border = thin_border

    for r, row in regression_df.iterrows():
        for c, col_name in enumerate(reg_cols, 1):
            cell = ws2.cell(row=r + 4, column=c, value=row[col_name])
            cell.font = data_font
            cell.border = thin_border
            cell.alignment = Alignment(horizontal="center")
            if "R2" in col_name:
                val = float(row[col_name])
                if val >= 0.99:
                    cell.fill = PatternFill("solid", fgColor="D4EDDA")
                elif val >= 0.95:
                    cell.fill = PatternFill("solid", fgColor="FFF3CD")
                elif val < 0.50:
                    cell.fill = PatternFill("solid", fgColor="F8D7DA")

    for c in range(1, len(reg_cols) + 1):
        ws2.column_dimensions[get_column_letter(c)].width = 22

    # --- Sheet 3: Notes ---
    ws3 = wb.create_sheet("Notes")
    ws3["A1"] = "Data Quality & Analysis Notes"
    ws3["A1"].font = Font(name="Arial", bold=True, size=14, color="2E86AB")
    notes = [
        "",
        "TREATMENT CODE KEY:",
        "  G1/G2 = Group 1 / Group 2",
        "  S1/S2 = Soil type 1 / Soil type 2",
        "  R1-R4 = Replication 1-4",
        "  * suffix = Repeated measurement",
        "  T1c = Treatment 1 control, T1t = Treatment 1 treatment",
        "",
        "CALCULATIONS:",
        "  Delta CO2 = Initial - Final  (positive = Sink)",
        "  Delta H2O = Initial - Final  (negative = Source)",
        "  Relative values: normalized so CO2 starts at 600 ppm",
        "  Regression: linear fit of concentration vs elapsed time",
        "",
        "R² COLOR CODING:",
        "  Green >= 0.99 | Yellow >= 0.95 | Red < 0.50",
    ]
    for i, note in enumerate(notes, 2):
        ws3.cell(row=i, column=1, value=note).font = Font(name="Arial", size=10)
    ws3.column_dimensions["A"].width = 80

    wb.save(output_path)
    print(f"Excel saved: {output_path}")


# ============================================================
# PHASE 4b: GENERATE ALL FIGURES
# ============================================================
def get_valid_groups(groups):
    """Return sorted list of treatment names with enough data."""
    return [n for n in sorted(groups) if len(groups[n]) >= 2]


def plot_source_sink_bars(summary_df, fig_dir):
    """Output 1: Bar chart of Delta CO2 and Delta H2O."""
    valid = summary_df[summary_df["N_Points"] > 1]
    x_pos = np.arange(len(valid))

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10))
    fig.suptitle("Output 1: Source/Sink Analysis — Delta CO₂ and Delta H₂O",
                 fontsize=14, fontweight="bold")

    colors_co2 = ["#2E86AB" if v > 0 else "#E8593C" for v in valid["Delta_CO2 (ppm)"]]
    ax1.bar(x_pos, valid["Delta_CO2 (ppm)"], color=colors_co2, edgecolor="white", linewidth=0.5)
    ax1.set_ylabel("Delta CO₂ (ppm)")
    ax1.set_title("CO₂ Exchange (Positive = Sink, Negative = Source)")
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels(valid["Treatment"], rotation=45, ha="right", fontsize=8)
    ax1.axhline(y=0, color="black", linewidth=0.8)
    ax1.grid(axis="y", alpha=0.3)

    colors_h2o = ["#2E86AB" if v > 0 else "#E8593C" for v in valid["Delta_H2O (ppm)"]]
    ax2.bar(x_pos, valid["Delta_H2O (ppm)"], color=colors_h2o, edgecolor="white", linewidth=0.5)
    ax2.set_ylabel("Delta H₂O (ppm)")
    ax2.set_title("H₂O Exchange (Positive = Sink, Negative = Source)")
    ax2.set_xticks(x_pos)
    ax2.set_xticklabels(valid["Treatment"], rotation=45, ha="right", fontsize=8)
    ax2.axhline(y=0, color="black", linewidth=0.8)
    ax2.grid(axis="y", alpha=0.3)

    plt.tight_layout()
    path = os.path.join(fig_dir, "01_source_sink_bar.png")
    plt.savefig(path, dpi=200, bbox_inches="tight")
    plt.close()
    print(f"Saved: {path}")


def plot_timeseries(groups, fig_dir):
    """Output 2: Time series plots (absolute and relative)."""
    valid_names = get_valid_groups(groups)
    cmap = plt.cm.tab20

    configs = [
        ("CO2", "CO₂", "02a_timeseries_co2_absolute.png", False, BASELINE_CO2),
        ("H2O", "H₂O", "02b_timeseries_h2o_absolute.png", False, BASELINE_H2O),
        ("CO2", "CO₂", "02c_timeseries_co2_relative.png", True, BASELINE_CO2),
        ("H2O", "H₂O", "02d_timeseries_h2o_relative.png", True, BASELINE_H2O),
    ]

    for gas_col, gas_label, filename, relative, baseline in configs:
        fig, ax = plt.subplots(figsize=(14, 8))
        rel_tag = " (Relative)" if relative else " (Absolute)"
        ax.set_title(f"Treatment-wise {gas_label} Changes Over Time{rel_tag}",
                     fontsize=13, fontweight="bold")

        for i, name in enumerate(valid_names):
            grp = groups[name]
            y = grp[gas_col].values.copy()
            if relative:
                y = y - (y[0] - baseline)
            label = name.replace("Day-2", "")
            ax.plot(grp["elapsed"], y, label=label,
                    color=cmap(i / len(valid_names)), linewidth=1.2, alpha=0.8)

        if relative:
            ax.axhline(y=baseline, color="gray", linestyle="--", alpha=0.5,
                       label=f"Baseline ({baseline})")

        ax.set_xlabel("Elapsed Time (seconds)", fontsize=12)
        ylabel = f"{gas_label} (ppm)" + (" — Relative" if relative else "")
        ax.set_ylabel(ylabel, fontsize=12)
        ax.legend(bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=8, ncol=2)
        ax.grid(alpha=0.3)
        plt.tight_layout()

        path = os.path.join(fig_dir, filename)
        plt.savefig(path, dpi=200, bbox_inches="tight")
        plt.close()
        print(f"Saved: {path}")


def plot_regressions(groups, fig_dir):
    """Output 3: Regression scatter plots with R² and equations."""
    valid_names = get_valid_groups(groups)
    ncols = 4
    nrows = int(np.ceil(len(valid_names) / ncols))

    configs = [
        ("CO2", "CO₂", "#2E86AB", "wheat", "top", "03a_regression_co2.png"),
        ("H2O", "H₂O", "#1D9E75", "lightgreen", "bottom", "03b_regression_h2o.png"),
    ]

    for gas_col, gas_label, dot_color, box_color, va, filename in configs:
        fig, axes = plt.subplots(nrows, ncols, figsize=(18, nrows * 3.5))
        fig.suptitle(f"{gas_label} Regression Analysis per Treatment",
                     fontsize=14, fontweight="bold", y=1.01)
        axes = axes.flatten()

        for i, name in enumerate(valid_names):
            grp = groups[name]
            x = grp["elapsed"].values
            y = grp[gas_col].values
            slope, intercept, r, p, se = stats.linregress(x, y)

            axes[i].scatter(x, y, s=8, alpha=0.6, color=dot_color)
            x_line = np.linspace(x.min(), x.max(), 100)
            axes[i].plot(x_line, slope * x_line + intercept, "r-", linewidth=1.5)
            axes[i].set_title(name.replace("Day-2", ""), fontsize=9, fontweight="bold")
            axes[i].set_xlabel("Time (s)", fontsize=7)
            axes[i].set_ylabel(f"{gas_label} (ppm)", fontsize=7)
            axes[i].tick_params(labelsize=7)

            eq = f"y={slope:.3f}x+{intercept:.1f}\nR²={r**2:.4f}"
            vy = 0.95 if va == "top" else 0.05
            axes[i].text(0.05, vy, eq, transform=axes[i].transAxes, fontsize=7,
                         verticalalignment=va,
                         bbox=dict(boxstyle="round", facecolor=box_color, alpha=0.5))

        for j in range(i + 1, len(axes)):
            axes[j].set_visible(False)

        plt.tight_layout()
        path = os.path.join(fig_dir, filename)
        plt.savefig(path, dpi=200, bbox_inches="tight")
        plt.close()
        print(f"Saved: {path}")


# ============================================================
# MAIN — Run everything
# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print("LI-7815 Gas Exchange Analysis")
    print("=" * 60)

    # Step 1: Parse
    df = parse_data_file(INPUT_FILE)

    # Step 2: Segment
    groups = segment_treatments(df)

    # Step 3: Calculate
    summary_df, regression_df = calculate_results(groups)

    print("\n--- Summary ---")
    print(summary_df[["Si.No", "Treatment", "Delta_CO2 (ppm)",
                       "CO2_Behavior", "Delta_H2O (ppm)", "H2O_Behavior"]].to_string(index=False))

    print("\n--- Regression ---")
    print(regression_df[["Treatment", "CO2_Slope (ppm/s)",
                          "CO2_R2", "H2O_Slope (ppm/s)", "H2O_R2"]].to_string(index=False))

    # Step 4: Outputs
    fig_dir = os.path.join(OUTPUT_DIR, "figures")
    create_excel(summary_df, regression_df, os.path.join(OUTPUT_DIR, "LI7815_Analysis.xlsx"))
    plot_source_sink_bars(summary_df, fig_dir)
    plot_timeseries(groups, fig_dir)
    plot_regressions(groups, fig_dir)

    print("\n" + "=" * 60)
    print("DONE! All outputs saved to:", OUTPUT_DIR)
    print("=" * 60)
