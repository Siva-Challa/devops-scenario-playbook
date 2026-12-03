"""MkDocs hook: point the "edit this page" button at the real file in the repo.

docs/index.md is a copy of README.md, and each topic's index.md is generated,
so they have no file of their own to edit on GitHub.
"""


def on_files(files, config):
    for f in files:
        if f.src_uri == "index.md":
            f.edit_uri = "README.md"
        elif f.src_uri.endswith("/index.md"):
            f.edit_uri = None  # generated page: hide the edit button
    return files
