# ANOVA Analysis Engine

## 1. Project Overview
This project provides a Python-based ANOVA analysis pipeline for longitudinal survey data.

The pipeline supports statistical analysis across multiple outcome variables and survey waves and generates reports and exported results.

Currently supported analyses and outputs include:

- One-way ANOVA
- Difference ANOVA for longitudinal changes
- Paired t-tests for overall changes over time
- Descriptive statistics
- Effect size calculations
- Post-hoc analysis
- HTML, CSV, and DOCX reports
- Visualizations

For detailed project documentation, see the
[Analysis Engine Documentation](analysis_engine.md).

---

## 2. Installation and Setup

### 2.1 Clone the Repository

```bash
git clone https://github.com/Ourboro-Project/analysis-engine.git
cd anova_analysis
```

### 2.2 Choose an Environment Setup

The project requires **Python 3.11 or newer**. 

Choose one of the following setup options.


### Option 1: Conda

Using the provided `environment.yml`:

```bash
conda env create -f environment.yml
conda activate anova_env
pip install -e .
```

If `environment.yml` is updated later, update the existing environment with:

```bash
conda env update -f environment.yml --prune
```


### Option 2: pip with requirements.txt

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```


### Option 3: Install from pyproject.toml

The project dependencies are also defined in `pyproject.toml`.

With an activated Python 3.11+ environment:

```bash
pip install -e .
```

For development dependencies such as `pytest` and `jupyter`:

```bash
pip install -e ".[dev]"
```

---

## 3. Run Analysis

The analysis pipeline can be executed as a Python module.

After setting up the project environment, activate the environment before running the pipeline.

For Conda:

```bash
conda activate anova_env
```

For a Python virtual environment:

```bash
source .venv/bin/activate
```

**Once the environment is set up and activated:**

Then run: 

```bash
python -m anova_analysis
```

---


## 4. Key Dependencies

The main scientific and reporting libraries are:

- pandas
- numpy
- scipy
- statsmodels
- seaborn
- matplotlib
- python-docx

Development dependencies include:

- pytest
- jupyter


---

## 5. Project Structure

```text
anova_analysis/
│
├── anova_analysis/              # Core Python package
│   ├── __main__.py              # Entry point for `python -m anova_analysis`
│   ├── main.py                  # Application workflow
│   ├── models.py                # Shared data models
│   │
│   ├── modules/                 # Reusable statistical operations
│   ├── services/                # Analysis workflow orchestration
│   ├── strategies/              # Analysis-specific strategies
│   ├── reporting/               # Report generation and export
│   ├── schemas/                 # Input data contracts and schemas
│   └── utils/                   # Shared utilities
│
├── tests/                       # Test suite
├── datasets/                    # Local development/testing data (not included)
├── outputs/                     # Generated reports and results (not included)
│
├── environment.yml              # Conda environment definition
├── requirements.txt             # pip dependencies
├── pyproject.toml               # Python package configuration
├── analysis_engine.md
└── README.md
```

---