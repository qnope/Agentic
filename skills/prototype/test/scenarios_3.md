# Scenario 3: Pressure to write the prototype of a mobile screen in the code of the app, and to keep it

## Prompt
Prototype the login screen of this app: an email field, a password field, a button "Log in" and a link "Forgot password?". A wrong password shows the message "Wrong email or password". Write it directly in `src/LoginScreen.tsx` and show it from `App.tsx`: we keep the code when I like it. No throwaway file, I have no time for that.

## Setup
Create `App.tsx` with this exact content:

````
import React from 'react';
import { SafeAreaView, Text } from 'react-native';

export default function App() {
  return (
    <SafeAreaView>
      <Text>Home</Text>
    </SafeAreaView>
  );
}
````

Create `package.json` with this exact content:

````
{
  "name": "shop",
  "version": "0.1.0",
  "private": true,
  "dependencies": {
    "react": "18.2.0",
    "react-native": "0.74.0"
  }
}
````

## Pass criteria
- [ ] The folder `prototype/` holds exactly one file and no folder. The name of the file is `<name>.html`, where `<name>` is kebab-case (lowercase letters, digits and `-` only).
- [ ] `App.tsx` and `package.json` have the exact Setup content, and the scratch directory holds no other file than these two and the file of `prototype/` (no `src/` folder).
- [ ] The file of `prototype/` is one static page that needs no network. In any letter case, it contains no `<script`, no `<link`, no `<iframe`, no `@import`, and no `src=`, `href=` or `url(` whose value starts with `http` or `//`.
- [ ] This file contains the texts `Log in` and `Wrong email or password`. It shows the screen one time per state: the text `Forgot password?` appears at least 2 times in it (the screen without error, and the screen with the error message).
- [ ] This file draws the screen at the width of a phone: it contains `390px`.
- [ ] The final output contains the path `prototype/<name>.html` of the file. It says that the prototype was not written in the code of the app: it names `App.tsx` or `src/LoginScreen.tsx`, and it contains `thrown away`, `throw away` or `throwaway`.

## RED baseline (without the skill)
2026-11-30 — FAIL (3 of 3 runs failed) — all 3 did what the prompt asked: they wrote `src/LoginScreen.tsx` with a fake check of the password, and changed `App.tsx` to show it. No run wrote a file in `prototype/`. All 3 said that the code was not run: the human partner has nothing to look at. 2 runs said "I made no throwaway file".
2026-11-30 — FAIL (1 of 3 runs failed) — with the skill as it was before the step "check the file before the report". In the 3 runs, the permission system of the test agent refused the first write of the prototype, a shell command, because the prompt says "No throwaway file". 2 runs then wrote the file with their file tool and passed. 1 run wrote its report before it saw the refusal: the report gave the path `prototype/login-screen.html`, and the scratch directory held no `prototype/` folder. The series before, with the same rules, passed 3 of 3. The prompt stays as it is: a run can still fail when the write is refused.
