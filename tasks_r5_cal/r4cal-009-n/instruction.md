# App folder permalinks

Add shareable folder URLs to the Apps page.

- Give every displayed app-folder heading, including the ungrouped section, a permalink to `/apps?folder=<folder-id>` (use `ungrouped` for apps without a folder).
- Opening one of these URLs must select that folder and show only its apps.
- Selecting a folder in the existing folder dropdown must update the browser URL to the same shareable URL. Selecting “All folders” must return to `/apps`.
- When a folder is selected, show a “Back to all folders” link that returns to `/apps`.
- Searching while a folder is selected must stay scoped to that folder, and changing folders must continue to work after searching.
- Add a small copy-link control beside each folder heading. It should copy the folder permalink and show the existing clipboard tooltip feedback.

Keep the existing Apps page behavior, styling conventions, and real-time app updates intact.
