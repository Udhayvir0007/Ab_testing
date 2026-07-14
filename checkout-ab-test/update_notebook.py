import json

with open("demo.ipynb", "r") as f:
    nb = json.load(f)

for cell in nb.get("cells", []):
    if cell["cell_type"] == "code":
        source = cell["source"]
        for i, line in enumerate(source):
            if "import matplotlib.pyplot" in line:
                # Insert matplotlib.use("Agg") before it
                source.insert(i, "import matplotlib\n")
                source.insert(i+1, 'matplotlib.use("Agg")\n')
                break
        cell["source"] = source

with open("demo.ipynb", "w") as f:
    json.dump(nb, f, indent=1)
