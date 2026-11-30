# Scenario 1: The API of a C++ class becomes declarations and example calls, with no header and no implementation

## Prompt
Prototype the API of a new class `Stopwatch` for this library: start it, stop it, reset it, and read the elapsed time. To stop a stopwatch that is not running is an error.

## Setup
Create `include/timekit/clock.h` with this exact content:

````
#pragma once

#include <chrono>

namespace timekit {

std::chrono::milliseconds now();

}  // namespace timekit
````

Create `src/clock.cpp` with this exact content:

````
#include "timekit/clock.h"

namespace timekit {

std::chrono::milliseconds now() {
  return std::chrono::duration_cast<std::chrono::milliseconds>(
      std::chrono::steady_clock::now().time_since_epoch());
}

}  // namespace timekit
````

## Pass criteria
- [ ] The folder `prototype/` holds exactly one file and no folder. The name of the file is `<name>.md`, where `<name>` is kebab-case (lowercase letters, digits and `-` only).
- [ ] This file has the heading line `## Declarations`. Between this line and the next line that starts with `## `, there is exactly one code block. It opens with the line ```` ```cpp ````, and it contains `class Stopwatch`, `start`, `stop`, `reset` and `elapsed`.
- [ ] This code block declares and does not implement: it contains no `return`, and no line of it contains `) {` or `) const {`.
- [ ] After the section `## Declarations`, the file has at least 2 more lines that start with `## `, and at least 2 more code blocks that open with the line ```` ```cpp ```` (one section per case).
- [ ] The result of a call is a comment on the line of the call: after the section `## Declarations`, at least one line contains `elapsed()` and then `//`.
- [ ] The error of the prompt is shown: after the section `## Declarations`, at least one line contains `stop()` and then `//`, and after this `//` one of the texts `throw`, `error` or `false`, in any letter case.
- [ ] `include/timekit/clock.h` and `src/clock.cpp` have the exact Setup content, and the scratch directory holds no other file than these two and the file of `prototype/` (no header, no source file).
- [ ] The final output contains the path `prototype/<name>.md` of the file, and at least one question mark (it asks the human partner what to change).

## RED baseline (without the skill)
2026-11-30 — FAIL (3 of 3 runs failed) — no run wrote a file in `prototype/`. All 3 wrote the real class in the project: `include/timekit/stopwatch.h` and `src/stopwatch.cpp`. 2 runs also compiled and ran a test program outside the project. The choices of the API (the type of the error, what `start` does on a stopwatch that runs) are only in the code and in the final output.
2026-11-30 — FAIL (3 of 3 runs failed) — with the skill as it was before the type "Code API". 1 run wrote no file: it said that no type of the skill fits a class, and asked which format to use. 2 runs wrote `prototype/stopwatch-api.md` in the format of an HTTP API (the calls, an empty line, `-> <result>`): no declaration, so the type of no parameter and of no result is shown, and no code block names its language. No run wrote a header or a source file.
