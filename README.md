# Tensile analysis of electrospun PHBV fibre mats

Code and data for the mechanical characterisation of aligned and random PHBV fibre mats
(single and double layers), from the MEng dissertation *[dissertation title]*,
Rawan Mutahar, University of Glasgow, 2026.

## Files

| File | What it does |
|---|---|
| `tensile_analysis_final.py` | Reads the raw tensile data, removes slack at the start of each curve, calculates UTS, Young's modulus, ultimate strain, force per width and stiffness per width, runs Welch's t-tests with Holm correction, and saves the results tables and figures. |
| `make_photo_figures.py` | Arranges the set-up and failure photographs into labelled figure panels. |
| `261109-PHBV-tensile.xlsx` | Raw force–displacement data, first test day (aligned mats). |
| `261126-Rawan-PHBV-tensile.xlsx` | Raw force–displacement data, second test day (random mats and one aligned replacement strip). |
| `requirements.txt` | Python packages needed. |

## How to run

1. Install Python 3 and the packages:
   ```
   pip install -r requirements.txt
   ```
2. Keep the scripts and Excel files in the same folder.
3. Run:
   ```
   python tensile_analysis_final.py
   ```

This saves:
- `tensile_results_final.csv`: results for every specimen
- `tensile_statistics_final.csv`: p-values for all planned comparisons
- `tensile_statistics_sensitivity.csv`: the same with the two slipped strips included
- `tensile_summary_final.csv`: group means and standard deviations
- `tensile_figure_final.png/.pdf`, `tensile_figure_1L.png/.pdf`, `tensile_figure_2L.png/.pdf`: figures

The photo script needs the original photographs, which are not included here.

## Analysis settings

Strip widths, mat thicknesses, excluded specimens (with the reason for each) and the
planned comparisons are set at the top of `tensile_analysis_final.py`.

## Use of AI tools

Claude (Anthropic) was used to help write and debug the Python scripts, fix code errors and tidy up the files in this repository. All experimental work, data collection and decisions about the analysis (including which specimens to exclude and why) were made by the author, who checked all outputs.
