"""Add real repository metadata before publishing the project to GitHub."""
import json
import re
import sys
from pathlib import Path

if len(sys.argv) != 2 or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*\/[A-Za-z0-9_.-]+", sys.argv[1]):
    sys.exit("Aufruf: python3 prepare_hacs.py GITHUB_NAME/REPOSITORY")
repo = sys.argv[1]
url = "https://github.com/" + repo
path = Path(__file__).parent / "custom_components/magentatv_one_epg/manifest.json"
data = json.loads(path.read_text())
data.update(documentation=url, issue_tracker=url + "/issues", codeowners=["@" + repo.split("/")[0]])
path.write_text(json.dumps(data, indent=2) + "\n")
print("Repository-Metadaten aktualisiert:", url)
