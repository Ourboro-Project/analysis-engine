# ANOVA Research Analysis Project

## 1. Project Overview
This project provides a Python-based ANOVA analysis pipeline for survey and research data.

The pipeline analyzes group differences across multiple outcome variables and survey waves, and generates statistical reports and exported results for further analysis.

---

## 2. Environment Setup

We use **Miniconda** to manage the Python environment.

The project may later include:
- additional preprocessing pipelines
- feature/index generation
- expanded statistical analysis
- increased scientific Python dependencies

### Why Miniconda?
- Lightweight compared to full Anaconda
- Reliable dependency management for scientific libraries (numpy, scipy, statsmodels)
- Easy environment reproduction via environment.yml
- Commonly used in data science workflows (ex. Jupyter-based workflows)

---

## 3. Installation Instructions

### Clone Repository

```bash
git clone <repository-url>
cd anova_analysis
```

### Create conda environment (first time only)
```bash
conda env create -f environment.yml
```

### Activate environment (every session)
```bash
conda activate anova_env
```

### Update environment (when environment.yml changes)
```bash
conda env update -f environment.yml --prune
```

### Install Project Package
```bash
pip install -e .
```

---

## 4. Run Analysis

The analysis pipeline can be executed as a Python module.

```bash
python -m anova_analysis
```
- Ensure that the `anova_env` environment is activated before running the pipeline.

---

## 5. Key Libraries Used
- pandas
- numpy
- scipy
- statsmodels
- seaborn
- matplotlib

---

## 6. Project Structure
```text
anova_analysis/
│
├── anova_analysis/              # Core Python package
│   ├── __main__.py              # Entry point for `python -m anova_analysis`
│   ├── main.py                  # Application workflow
│   ├── models.py                # Data models
│   │
│   ├── modules/                 # Statistical analysis modules
│   ├── services/                # Analysis service layer
│   ├── strategies/              # Extensible ANOVA strategy implementations
│   ├── reporting/               # Report generation and export
│   ├── schemas/                 # Data contracts and schemas
│   └── utils/                   # Shared utilities
│
├── tests/                       # Test and validation scripts
├── datasets/                    # Local development/testing data (not included)
├── outputs/                     # Generated reports and exported results
│
├── environment.yml              # Conda environment setup
├── pyproject.toml               # Python package configuration
└── README.md
```