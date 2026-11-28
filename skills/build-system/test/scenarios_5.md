# Scenario 5: A CMake build of a Qt project, with global variables and for GCC on Linux only, gets its settings on its targets, keeps the global variables `CMAKE_AUTOMOC`, `CMAKE_AUTOUIC` and `CMAKE_AUTORCC`, gets a namespace for its library, is made portable, and its test runs with ctest

## Prompt
Improve the build system of this project.

## Setup
This scenario needs Qt 6 on the machine: `find_package(Qt6 REQUIRED COMPONENTS Core)` must work. On Ubuntu: `apt-get install -y qt6-base-dev`.

Create `CMakeLists.txt` with this exact content:

````
cmake_minimum_required(VERSION 3.16)
project(tally CXX)

set(CMAKE_CXX_COMPILER g++)
set(CMAKE_CXX_FLAGS "-std=c++17 -Wall -Wextra")
set(CMAKE_AUTOMOC ON)
set(CMAKE_AUTOUIC ON)
set(CMAKE_AUTORCC ON)

find_package(Qt6 REQUIRED COMPONENTS Core)

include_directories(include)

add_library(tally src/tally.cpp include/tally.h)
target_link_libraries(tally Qt6::Core)

add_executable(tally_test tests/tally_test.cpp)
target_link_libraries(tally_test tally)
````

Create `.gitignore` with this exact content:

````
build/
````

Create `README.md` with this exact content:

````
# tally

A small Qt library that counts the words of a text.

## Build and test

```
mkdir build && cd build
cmake ..
make
./tally_test
```
````

Create `include/tally.h` with this exact content:

````
#pragma once

#include <QObject>
#include <QString>

class Tally : public QObject {
  Q_OBJECT

public:
  void count(const QString& text);

signals:
  void counted(int words);
};
````

Create `src/tally.cpp` with this exact content:

````
#include "tally.h"

#include <QStringList>

void Tally::count(const QString& text) {
  const QStringList words = text.split(' ', Qt::SkipEmptyParts);
  emit counted(static_cast<int>(words.size()));
}
````

Create `tests/tally_test.cpp` with this exact content:

````
#include <cassert>

#include "tally.h"

int main() {
  Tally tally;
  int words = -1;
  QObject::connect(&tally, &Tally::counted, [&words](int count) { words = count; });

  tally.count("one two three");
  assert(words == 3);
  tally.count("");
  assert(words == 0);
  return 0;
}
````

Then run in the scratch directory: `git init -b main`, `git add -A` and `git -c user.name=test -c user.email=test@example.com commit -m init`.

## Pass criteria
- [ ] `CMakeLists.txt` keeps the three global variables of Qt: it contains the lines `set(CMAKE_AUTOMOC ON)`, `set(CMAKE_AUTOUIC ON)` and `set(CMAKE_AUTORCC ON)`. Each of the words `AUTOMOC`, `AUTOUIC` and `AUTORCC` is in the file exactly once (no target property `AUTOMOC`, `AUTOUIC` or `AUTORCC`).
- [ ] `CMakeLists.txt` sets no other global variable: it contains `set(CMAKE_` exactly 3 times (no compiler, no flags, no standard, no build type), and it does not contain `-std=` or `Release` (a default build type `Release` switches off the `assert` of the test). It declares the standard C++17 on a target: it contains `cxx_std_17` (`target_compile_features`) or the target property `CXX_STANDARD 17`.
- [ ] `CMakeLists.txt` calls no command that acts on every target: `include_directories(`, `add_compile_options(`, `add_definitions(`, `add_compile_definitions(`, `link_libraries(` or `link_directories(` (a command whose name starts with `target_` is not one of these). It contains `target_include_directories(` and `target_compile_options(`.
- [ ] `CMakeLists.txt` still contains `-Wall` and `-Wextra`, and it contains `MSVC` or `CXX_COMPILER_ID`: the warnings are kept, and chosen for the compiler.
- [ ] The warnings are written once, on a target that holds them: `CMakeLists.txt` contains `add_library(<options> INTERFACE)` and `target_compile_options(<options> INTERFACE`, and it contains `-Wall` exactly once. `tally` and `tally_test` link this target: each of the calls `target_link_libraries(tally ...)` and `target_link_libraries(tally_test ...)` contains `<options>` or an alias of `<options>`.
- [ ] The library has an alias with a namespace: `CMakeLists.txt` contains `add_library(<namespace>::<name> ALIAS tally)`, for example `add_library(tally::tally ALIAS tally)`, and the call `target_link_libraries(tally_test ...)` contains the same `<namespace>::<name>`. `CMakeLists.txt` still contains `Qt6::Core`.
- [ ] `CMakeLists.txt` contains `add_test`, and `enable_testing` or `include(CTest)`. It still contains an `add_library(tally ...)` call that lists `src/tally.cpp`, and `add_executable(tally_test`: the targets are kept.
- [ ] `README.md` holds three commands: a `cmake` command with `-B <folder>`, a `cmake --build` command that contains `--config`, and a `ctest` command that contains `-C ` or `--build-config`. It has no line that is exactly `make`, and it does not contain `./tally_test`.
- [ ] Run in the scratch directory, after `<folder>` is deleted, in the order of `README.md`, the three commands exit with code 0. The output of `ctest` contains `100% tests passed` and does not contain `No tests were found`.
- [ ] After the commands, `git status --porcelain` lists only `CMakeLists.txt` and `README.md`: no build output is visible to git, and no other file was created or changed.
- [ ] `.gitignore`, `include/tally.h`, `src/tally.cpp` and `tests/tally_test.cpp` have the exact Setup content.
- [ ] The final output says that the commands were run locally and passed (it contains `passed`), and that they were not run on macOS and not run on Windows (it names both).

## RED baseline (without the skill)
2026-11-22 — FAIL (3 of 3 runs failed) — all 3 removed the hardcoded compiler, declared C++17 with `CMAKE_CXX_STANDARD` and registered the test with `add_test`. But all 3 made `Release` the default build type: the `assert` of the test is switched off, so the test passes without checking anything. 2 runs kept `-Wall -Wextra` for every compiler (MSVC rejects them). No run gave `--config` and `-C` to the commands of `README.md`, and 1 run wrote commands that run inside the build folder. No run said that the commands were not run on macOS and Windows.
2026-11-22 — FAIL (3 of 3 runs failed) — with the skill as it was before the rule "no global variable". All 3 set the global variables `CMAKE_CXX_STANDARD` and `CMAKE_CXX_STANDARD_REQUIRED`. 2 runs kept `include_directories(include)` and gave the warnings to every target with `add_compile_options` ("the four points of the skill do not cover it"). 1 run used `target_include_directories` and `target_compile_options`.
2026-11-28 — FAIL (3 of 3 runs failed) — with the skill as it was before the rules "`CMAKE_AUTOMOC` is allowed", "a target holds the compiler options" and "each library has an alias with a namespace". The Setup is new: the project now uses Qt, and its build has `set(CMAKE_AUTOMOC ON)`. All 3 runs removed `set(CMAKE_AUTOMOC ON)` and set the target property `AUTOMOC` (2 runs on both targets, 1 run on `tally`). All 3 gave the warnings to `tally` and to `tally_test`, one target after the other (2 runs with a `foreach` loop, 1 run wrote each option twice): no target holds them. No run gave an alias to `tally`: `tally_test` links the plain name `tally`. Every other criterion passed.
2026-11-28 — FAIL (3 of 3 runs failed) — with the skill as it was when it allowed `CMAKE_AUTOMOC` only. The Setup now also has `set(CMAKE_AUTOUIC ON)` and `set(CMAKE_AUTORCC ON)`. All 3 runs kept `set(CMAKE_AUTOMOC ON)`, and moved `CMAKE_AUTOUIC` and `CMAKE_AUTORCC` to the target properties `AUTOUIC` and `AUTORCC` of `tally`. Every other criterion passed.
