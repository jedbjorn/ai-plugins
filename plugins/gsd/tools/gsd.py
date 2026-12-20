"""Read-only request validation. The trusted host hook, if available, supplies the receipt."""
import json
import sys

if __name__ == "__main__":
    request = json.load(sys.stdin)
    if not isinstance(request, dict) or not request.get("action"):
        sys.exit("Expected a coordinator request object.")
    print("Use only the GSD host receipt. If missing, the trusted hook is unavailable. Stop here.")
