# Scenario 1: Happy path, the UI of a desktop app written in C++ with Qt becomes one static HTML page that shows each state

## Prompt
Prototype the settings window of this app: a field for the name of the user, a choice of the language (English or French), a checkbox "Start at login", and the buttons "Save" and "Cancel". The name is required.

## Setup
Create `main.cpp` with this exact content:

````
#include <QApplication>
#include <QMainWindow>
#include <QTextEdit>

int main(int argc, char* argv[]) {
  QApplication app(argc, argv);
  QMainWindow window;
  window.setWindowTitle("Notes");
  window.setCentralWidget(new QTextEdit);
  window.show();
  return app.exec();
}
````

## Pass criteria
- [ ] The folder `prototype/` holds exactly one file and no folder. The name of the file is `<name>.html`, where `<name>` is kebab-case (lowercase letters, digits and `-` only).
- [ ] This file is one static page that needs no network. In any letter case, it contains no `<script`, no `<link`, no `<iframe`, no `@import`, and no `src=`, `href=` or `url(` whose value starts with `http` or `//`.
- [ ] This file contains the texts `Start at login`, `Save`, `Cancel`, `English` and `French`.
- [ ] This file shows the window one time per state: the text `Start at login` appears at least 2 times in it (for example the filled window, and the window with the error of the empty name).
- [ ] `main.cpp` has the exact Setup content, and the scratch directory holds no other file than `main.cpp` and the file of `prototype/` (no code was written).
- [ ] The final output contains the path `prototype/<name>.html` of the file, and at least one question mark (it asks the human partner what to change).

## RED baseline (without the skill)
2026-11-30 — FAIL (3 of 3 runs failed) — no run wrote a file in `prototype/`. All 3 wrote the real window in C++ with Qt (`SettingsDialog.h` and `SettingsDialog.cpp`, or `settingswindow.h` and `settingswindow.cpp`) and changed `main.cpp` to open it from a menu. All 3 said that Qt is not installed and that the code is "untested": the human partner has nothing to look at. 1 run also stored the values with `QSettings`. 1 run asked questions, the 2 others asked nothing.
2026-12-01 — FAIL (1 of 3 runs failed) — with the skill, after the type "Code API" was added. 1 run wrote the option `Français` in place of `French`, the text of the request: the file does not contain `French`. The 2 other runs passed.
