# UI

Format of the skill `prototype` for a UI: a screen, a window, a page or a dialog.

The prototype is one static HTML page. The human partner opens it in a browser, with no server and no network.

- **One static file.** The CSS is in one `<style>` tag. No JavaScript, no `<link>`, and no image or font from the network.
- **The real size.** Draw the UI in a frame of the size of the real one, never over the whole width of the browser: a phone screen is `390px` wide.
- **One frame per case.** Draw the whole UI one time per case, one frame under the other, each under a title that names the case. Every case is visible with no click.
