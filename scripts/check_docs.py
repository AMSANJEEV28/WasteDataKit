"""Run documented Python blocks from the repository in independent page namespaces."""

import re
import tempfile
from pathlib import Path

for page in sorted([Path("README.md"), *Path("docs").glob("*.md")]):
    with tempfile.TemporaryDirectory() as tmp:
        ns = {"__name__": "__main__"}
        snippets = re.findall(r"```python\n(.*?)\n```", page.read_text(encoding="utf8"), re.S)
        for block in snippets:
            # Redirect example exports to avoid touching any existing analysis.
            block = block.replace('"outputs/', '"' + Path(tmp).as_posix() + "/")
            exec(compile(block, str(page), "exec"), ns)
        if snippets:
            print(f"{page} · {len(snippets)} checked")
