# Run every hour by GitHub Actions: sends the morning digests that are due.
import re
import sys

import digest

result = digest.run_scheduled()
print(f"Checked {result['checked']} trip(s) with the digest on: "
      f"{result['sent']} sent, {result['errors']} error(s).")
for message in result["messages"]:
    # Hide email addresses, because GitHub logs can be public
    print("Error:", re.sub(r"[\w.+-]+@[\w.-]+", "***@***", message)[:300])
if result["errors"]:
    sys.exit(1)        # shows a red ✗ in the Actions tab so you notice
