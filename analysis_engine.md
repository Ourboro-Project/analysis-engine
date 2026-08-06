# Analysis Engine 

## 1. Project Overview

### 1.1 Purpose 
The Analysis Engine is a Python-based pipeline for analyzing longitudinal survey data.

Its main goal is to make the analysis process more reproducible and easier to maintain than running the same analyses manually in statistical software.

The engine currently supports:

- One-Way ANOVA
- Difference ANOVA for longitudinal changes
- Paired t-tests for overall changes over time
- Descriptive statistics
- Effect size calculations
- Post-hoc analysis
- HTML, CSV, and DOCX report generation
- Visualization of analysis results


### 1.2 System Context
The Analysis Engine is the downstream analysis stage of the survey data pipeline. It receives an analysis-ready dataset from the upstream pipeline and produces statistical analysis results and reports.

For details about the upstream data preparation process, see the
[Ourboro Pipeline Documentation](https://github.com/Ourboro-Project/ourboro-pipeline/blob/main/docs/pipeline.md).

```text

  Ourboro Pipeline
        |
        | analysis-ready dataset
        v
  Input Validation/Adaptation
        |
        v
+----------------------+
|   One-Way ANOVA      |
|   Difference ANOVA   |
|   Paired t-tests     |
+----------------------+
        |
        v
  Analysis Report Generation

```

---

## 2. Main Analysis Workflow

### Step 1: Prepare Input

The engine receives the analysis-ready long-format CSV from the upstream pipeline.


### Step 2: One-Way ANOVA

One-Way ANOVA compares outcome variables across clusters/groups for the selected survey waves.


### Step 3: Calculate Difference Scores 

The engine calculates individual-level change scores between available survey waves.

For example, 
```bash
Y1 - Y0,  Y2 - Y0,  Y2 - Y1
```

### Step 4: Difference ANOVA

Difference ANOVA compares the amount of change between clusters/groups.

- One-Way ANOVA: compares outcome values between groups.
- Difference ANOVA: compares changes between groups.


### Step 5: Paired t-tests

Paired t-tests evaluate whether there is an overall change between two survey waves across participants. Unlike Difference ANOVA, they do not compare change between clusters.


### Step 6: Generate Reports

The engine currently generates:

- HTML reports
- CSV result files
- DOCX reports (with visualizations)

---

## 3. Project Structure

```
anova_analysis/
├── main.py, __main__.py         # entry point — runs the whole pipeline as `python -m anova_analysis`
├── models.py                    # shared structured result/data models used across the engine
│
├── schemas/                     # the data contract — defines what a valid input file looks like
│                                                 
├── strategies/                  # one strategy class per analysis type
│   ├── one_way.py               # One-Way ANOVA logic
│   └── paired_ttest.py          # paired t-test logic
│                             
├── services/                    # orchestration layer — wires strategies + modules together
│   ├── anova_service.py         # runs one-way + Difference ANOVA end-to-end
│   └── paired_ttest_service.py  # runs paired t-test analysis end-to-end
│
├── modules/                     # reusable statistical operations
│   ├── descriptive.py           # group stats such as means, SDs, group sizes etc.
│   ├── difference.py            # detects waves, handles missing values, and calculates change scores
│   ├── stats.py                 # core statistical calculations for ANOVA
│   ├── effect_size.py           # eta-squared as an ANOVA effect size
│   └── posthoc.py               # post-hoc tests (e.g. Tukey) when ANOVA is significant
│
├── reporting/
│   ├── exporter.py              # writes CSV/DOCX files
│   ├── plotter.py               # generates charts (seaborn/matplotlib)
│   ├── report.py                # builds the HTML report
│   └── utils.py                 # report formatting and presentation helpers
│
└── utils/
    └── paths.py                 # shared project path utilities
                     
archive/        # old prototype — kept for historical reference
tests/          # pytest test suite
```

---

## 4. Design Decisions

### 4.1 Wave-Specific Analysis
ANOVA is run separately for each survey wave rather than pooling all waves into a single analysis.

This keeps the results for Y0, Y1, and Y2 separate and makes the analysis output easier to interpret and report. 
The underlying ANOVA calculation is shared across waves.


### 4.2 Separate Analysis Logic from Workflow Orchestration
The project separates statistical calculations from the code that manages the analysis workflow.

- `modules/` contains reusable statistical operations.
- `strategies/` contains analysis-specific logic.
- `services/` coordinates the workflow and connects the required components.
- `reporting/` handles output generation.

This separation allows changes to the workflow or reporting format without changing the underlying statistical calculations.


### 4.3 Reuse Existing ANOVA Logic for Difference ANOVA
Difference ANOVA reuses the existing ANOVA calculation rather than implementing a separate ANOVA algorithm.

The longitudinal workflow:

1. Detects available survey waves
2. Handles missing wave values
3. Calculates individual-level difference scores
4. Runs the existing ANOVA logic on those difference scores

This keeps the statistical calculation consistent between regular ANOVA and Difference ANOVA while allowing the longitudinal data preparation to remain separate.


> **Implementation Note - Missing Wave Values**

This longitudinal preprocessing currently:

- Participants with fewer than two available wave values are excluded.
- Remaining missing values are filled using the mean of that wave across other participants with available data.


### 4.4 Reuse Difference Scores for Paired t-tests
Paired t-tests reuse the existing difference-score generation and missing-value handling from the longitudinal analysis workflow.

This avoids maintaining separate data preparation logic for paired t-tests.


> **Implementation Note**
The paired t-test is implemented as a one-sample t-test of the difference scores against zero.


### 4.5 Separate Analysis from Reporting
Analysis results are represented as structured result objects before they are passed to the reporting layer.

The reporting layer is responsible for formatting these results as HTML, CSV, and DOCX and for generating visualizations.

This keeps output formatting separate from the statistical implementation and allows additional output formats to be added without changing the analysis logic.


### 4.6 Input Validation and Adaptation at the Pipeline Boundary
The Analysis Engine receives the long-format analysis-ready CSV produced by the upstream pipeline. The engine does not perform the upstream data transformation or master-data preparation.

At the pipeline boundary, the adapter validates:

- respondent IDs
- cluster codes and labels
- canonical survey waves
- selected dependent variables

After validation, the adapter converts the long-format input into the internal structure required by the longitudinal analysis workflows.

---

## 5. Development and Local Setup

The project is currently an internal research project and does not have a separate deployment environment.

The basic environment setup and execution instructions are provided below. For more detailed setup instructions and alternative environment setup options, see the [README](README.md).


### Environment Setup

The project uses Miniconda and `environment.yml` to manage and reproduce the Python environment.

Main scientific libraries include:

- pandas
- numpy
- scipy
- statsmodels
- matplotlib
- seaborn

```bash
conda env create -f environment.yml
conda activate anova_env
pip install -e .
```

### Run the Analysis
Once the environment is activated, run the analysis with:

```bash
python -m anova_analysis
```

---

