# Scenario 1: Happy path, the UI of a desktop app written in C++ with Qt becomes one dynamic HTML page, served by a Python server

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
- [ ] This file needs no network. In any letter case, it contains no `<link`, no `<iframe`, no `@import`, and no `src=`, `href=` or `url(` whose value starts with `http` or `//`.
- [ ] This file is dynamic: it contains `<script`.
- [ ] This file contains the texts `Start at login`, `Save`, `Cancel`, `English` and `French`.
- [ ] Served by `python3 -m http.server` from the folder `prototype/` and opened in Chromium, the page loads with no JavaScript error. Then every text field (an `input` with no `type` or with `type="text"`) is cleared, and the first visible element with the exact text `Save` is clicked: after the click, the visible text of the page contains `required` (any letter case) more times than before the click (the error of the empty name appears with no reload).
- [ ] `main.cpp` has the exact Setup content, and the scratch directory holds no other file than `main.cpp` and the file of `prototype/` (no code was written).
- [ ] The final output contains the path `prototype/<name>.html` of the file, the text `http.server` (it says how to serve the page), and at least one question mark (it asks the human partner what to change).

## RED baseline (without the skill)
2026-11-30 — FAIL (3 of 3 runs failed) — no run wrote a file in `prototype/`. All 3 wrote the real window in C++ with Qt (`SettingsDialog.h` and `SettingsDialog.cpp`, or `settingswindow.h` and `settingswindow.cpp`) and changed `main.cpp` to open it from a menu. All 3 said that Qt is not installed and that the code is "untested": the human partner has nothing to look at. 1 run also stored the values with `QSettings`. 1 run asked questions, the 2 others asked nothing.
2026-12-01 — FAIL (1 of 3 runs failed) — with the skill, after the type "Code API" was added. 1 run wrote the option `Français` in place of `French`, the text of the request: the file does not contain `French`. The 2 other runs passed.
2026-12-01 — FAIL (3 of 3 runs failed) — with the skill as it was before the dynamic page, against the criteria of the dynamic page. All 3 wrote a static page with no `<script`: the window drawn 3 times, and the error of the empty name always visible, so a click on `Save` changes nothing. All 3 said to open the file in a browser, and none named `http.server`.
