# Dated snapshots of web sources

Web pages change. Before a web source is cited, save what it said on the day it was read.

## Make the snapshot

Use a headless Chromium browser to print the page to PDF, written straight into the project's linked PDF folder (`zotero.pdf_folder`).

Windows (Microsoft Edge):

```
"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" --headless --disable-gpu --print-to-pdf="<pdf_folder>\<Site> - <YYYY-MM-DD> - <Title>.pdf" "<url>"
```

macOS / Linux: the same flags with `google-chrome`, `chromium` or `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`.

Check that the file exists and is larger than a few KB; open it and confirm the page content is present, not a cookie wall or a login page. If it is blocked, tell the user and cite nothing from that page until they provide a copy.

## Link it in Zotero

1. Add the page item: `zotero_add_item(source="<url>", collections=["<collection_key>"], attach_mode="none", if_exists="file")`.
2. Attach the snapshot as a **linked file** (not an upload): `zotero_attach_file(item_key, file_path="<absolute path of the snapshot>", link_mode="linked")`. The default `link_mode` is `import`, which uploads, so always pass `linked`. To confirm, `zotero_get_item_metadata` on the attachment key with `format="json"` shows `"linkMode": "linked_file"` once Zotero desktop has synced. If the call fails, tell the user to drag the PDF onto the item in Zotero desktop with Ctrl+Shift (Windows) or Cmd+Option (macOS), which creates a link.
3. Put the snapshot date in the attachment title and the item's access date. The file plugin may rename the file itself.

## Quote it

In `verification.md`, quote the exact page text each claim relies on, with the snapshot date:

```
| <claim> | ✓ "<exact quote>" | [<Site>](<url>) [@<key>, "<section heading>"] snapshot YYYY-MM-DD |
```
