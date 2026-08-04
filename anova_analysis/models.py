import pandas as pd
from dataclasses import dataclass, field


@dataclass
class ANOVAResult:
    """
    Stores results of an ANOVA analysis.

    This is a general result container that can be used
    for different ANOVA types (one-way, two-way, etc.).

    A dataclass is used instead of a dictionary 
    for better readability, easier debugging, and future extensibility.
    """
    
    # Descriptive statistics
    group_stats: pd.DataFrame
    dv: str 

    # Sum of Squares
    SSB: float
    SSW: float
    SST: float
    
    # Degrees of freedom
    df_between: int
    df_within: int
    
    # Mean squares
    MSB: float
    MSW: float
    
    # Inference (Test Results)
    F: float
    p: float

    # Default fields
    alpha: float = 0.05 
    wave_label: str = "" 
    
    # Optional post-analysis when significant
    eta_squared: float | None = None
    posthoc_df: pd.DataFrame | None = field(default=None, repr=False)


    @property
    def is_significant(self) -> bool:
        """
        Determine if the ANOVA result is statistically significant.
        True if p-value is smaller than alpha.
        
        """
        return self.p < self.alpha
    
    
@dataclass
class PairedTTestResult:
    """
    Stores paired t-test results for generated longitudinal difference variables.

    Each result represents whether the average change between two waves
    (e.g., Y1-Y0) is significantly different from zero.
    """
    comparison: str
    mean_change: float
    t: float
    p: float

    # Raw difference values used in the paired t-test.
    # Kept for reporting and visualization (e.g., distribution plot) without recalculating differences.
    individual_changes: pd.Series | None = None 

    