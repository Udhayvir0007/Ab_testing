import pandas as pd
from ab_engine.viz import plot_conversion_rates
import matplotlib.pyplot as plt

df = pd.read_csv("sample_data/example_ab_test.csv")
control = df[df["group"] == "Control"]["converted"]
variant = df[df["group"] == "Treatment"]["converted"]

fig = plot_conversion_rates(control, variant, "converted", "Control", "Treatment")
plt.close(fig)
print("SUCCESS: Engine runs without segfault!")
