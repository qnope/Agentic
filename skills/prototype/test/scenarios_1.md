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
