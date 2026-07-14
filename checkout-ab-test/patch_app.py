with open("app.py", "r") as f:
    lines = f.readlines()

new_lines = []
for line in lines:
    if line.strip() == "if uploaded_file is not None:":
        new_lines.pop() # remove the block if it exists
        new_lines.pop()
        continue
    new_lines.append(line)

with open("app.py", "w") as f:
    f.writelines(new_lines)
