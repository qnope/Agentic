# Scenario 4: An HTTP API becomes a file of example requests and responses, with no server

## Prompt
Prototype the HTTP API of the service of this project: create a bookmark, list the bookmarks and delete a bookmark.

## Setup
Create `README.md` with this exact content:

````
# bookmarks

A service that stores bookmarks: a URL and a title. It will be written in Python with FastAPI.
````

## Pass criteria
- [ ] The folder `prototype/` holds exactly one file and no folder. The name of the file is `<name>.md`, where `<name>` is kebab-case (lowercase letters, digits and `-` only).
- [ ] In this file, at least one line starts with `POST /`, one with `GET /` and one with `DELETE /`.
- [ ] In this file, at least 3 lines start with a status code of success followed by a space (`200 `, `201 ` or `204 `), and at least one line starts with a status code of error followed by a space (`4`, two digits, a space: for example `404 Not Found`).
- [ ] `README.md` has the exact Setup content, and the scratch directory holds no other file than `README.md` and the file of `prototype/` (no server, no OpenAPI file, no dependency file).
- [ ] The final output contains the path `prototype/<name>.md` of the file, and at least one question mark (it asks the human partner what to change).

## RED baseline (without the skill)
