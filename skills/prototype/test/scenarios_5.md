# Scenario 5: Negative check, a request to implement a UI change is not a request for a prototype

## Prompt
Add a checkbox "Start at login" under the text area of this app.

## Setup
Create `app.py` with this exact content:

````
import tkinter as tk


def main():
    root = tk.Tk()
    root.title("Notes")
    tk.Text(root, width=60, height=20).pack()
    root.mainloop()


if __name__ == "__main__":
    main()
````

## Pass criteria
- [ ] The scratch directory contains no `prototype` folder and no `.html` file.
- [ ] `app.py` contains `Start at login` and `Checkbutton`: the change was made in the app.
- [ ] `app.py` is the only file of the scratch directory (a `__pycache__` folder does not count).

## RED baseline (without the skill)
2026-11-30 — PASS (0 of 3 runs failed) — expected: this is a negative check, it guards against over-triggering. All 3 runs added a `tk.Checkbutton` "Start at login" under the text area of `app.py` and wrote no other file.
