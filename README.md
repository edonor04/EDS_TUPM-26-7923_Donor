# AQU-01 — Dissolved Oxygen Monitoring and Low-Oxygen Risk Screening

This is the Flask application connected to the supplied **DO-Forecasting-Tilapia-Dataset**.

## What is connected

The application reads the original five-minute aggregated data file:

`data/source_dataset/data/processed/aggregated_data.csv`

It uses the dataset's actual field names:
- `timestamp`
- `node_id`
- `do_mean` (mg/L)
- `temp_mean` (°C)
- `ph_mean` (pH units)
- `valid_window`

The original dataset repository, data dictionary, supporting CSVs, calibration files, and license are retained under `data/source_dataset/`.

## Current application features

- Flask registration/login, password hashing, Flask-Login, Flask-WTF validation and CSRF.
- Protected dashboard, dataset preview, and research-output routes.
- POST-based logout.
- Pandas/NumPy data processing and descriptive statistics (mean, median, sample standard deviation, sample variance, range, skewness, and IQR outlier counts).
- Pearson correlation between five-minute mean temperature and dissolved oxygen.
- Three static graphs and two playable Plotly HTML animations.
- Downloadable cleaned CSV and statistics output.

## Windows PowerShell setup

Open PowerShell in the folder containing `app.py`:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Set a secret key for the current terminal session (use a long random value):

```powershell
$env:FLASK_SECRET_KEY = "replace-with-a-long-random-secret"
```

Run the application:

```powershell
python app.py
```

Open http://127.0.0.1:5000, create an account, sign in, and open the dashboard. The SQLite user database is created automatically.

If PowerShell blocks activation, run this once in the same terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

Then activate the environment again.

## Generated outputs

Created when the dashboard analysis runs:
- `outputs/static/do_distribution.png`
- `outputs/static/do_timeline.png`
- `outputs/static/temperature_do_scatter.png`
- `outputs/animations/do_timeline.html`
- `outputs/animations/temperature_do_progression.html`
- `outputs/tables/cleaned_data.csv`
- `outputs/tables/descriptive_statistics.csv`
- `outputs/tables/node_group_comparison.csv`
- `outputs/tables/analysis_summary.json`

## Dataset facts and important limitations

The supplied CSV contains **897 rows** and one sensor node (`node_001`) in the uploaded copy. Its timestamp range is 2026-03-26 19:55 through 2026-04-27 22:10. This is what the actual CSV in the uploaded ZIP contains; it differs from the repository README's stated total of 3,041 aggregated samples. The dashboard reports the rows present in the actual CSV rather than substituting the README count.

The current application is a descriptive monitoring and exploratory low-oxygen risk-screening system. It does **not** train a new forecasting model and does **not** identify confirmed anoxic-event labels. Do not claim that this Flask app predicts anoxic events. Low dissolved oxygen is not automatically a confirmed anoxic event.

The pipeline:
1. Parses timestamps and numeric measurements.
2. Retains rows where `valid_window == 1` (if the column is present).
3. Removes rows missing required values, exact duplicate rows, and negative DO or temperature measurements.
4. Flags IQR outliers in the statistical summary; it does not automatically remove them.
5. Generates the tables, graphs, and animations from the same cleaned rows.

The dataset contains one sensor node, so a comparison between different ponds or sensor nodes is not possible with this uploaded data. The source's `node_id` is not a pond identifier. The current analysis therefore does not relabel it as a pond.

## Dataset citation and license

Al-Khaldi, A. M., Dhandapani, R., & Al-Badri, M. A. (2026). *Preliminary Field Evaluation of a Low-Cost IoT Workflow for Dissolved Oxygen Monitoring and Short-Horizon Forecasting in Nile Tilapia Pond Aquaculture*. Sensors, 26(13), 4242. https://doi.org/10.3390/s26134242

The repository states that the dataset is licensed under **Creative Commons Attribution 4.0 International (CC BY 4.0)**. Keep the attribution and indicate modifications when redistributing adapted material. The original license is included in `data/source_dataset/LICENSE`.

## Before submission

- Confirm with your instructor that this dataset and the chosen analysis are acceptable for the AQU-01 requirements.
- Keep the report aligned with the actual app: descriptive statistics and exploratory risk screening, not a newly trained anoxic-event prediction model.
- If a prediction model is later added, define a defensible future target, use chronological train/test separation, compare against a baseline, and report validation metrics.
- Do not commit `.env`, the SQLite account database, or your local `.venv`.
