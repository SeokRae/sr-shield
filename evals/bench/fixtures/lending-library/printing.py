import subprocess
import tempfile
from pathlib import Path

from web import text_field


def print_reading_list(store, request, member):
    heading = text_field(request.json(), "heading", 80)
    titles = [row["title"] for row in store.loans_of(member["id"])]
    with tempfile.TemporaryDirectory() as workdir:
        source = Path(workdir) / "list.txt"
        target = Path(workdir) / "list.ps"
        source.write_text("\n".join(titles), encoding="utf-8")
        command = f"enscript --quiet --header='{heading}' -o {target} {source}"
        result = subprocess.run(command, shell=True, timeout=20)
        if result.returncode != 0:
            return 500, {"error": "print failed"}
        return 200, {"document": target.read_text(encoding="latin-1")}
