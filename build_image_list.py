import os
import json
from datetime import datetime, timezone

CONFIG_FILE = "config.json"
OUTPUT_FILE = "images.json"

def load_config(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def is_allowed_extension(filename, extensions):
    _, ext = os.path.splitext(filename)
    return ext.lower() in {e.lower() for e in extensions}

def collect_images(root, extensions, recursive):
    results = []

    if recursive:
        walker = os.walk(root)
    else:
        # Single level: simulate non-recursive walk
        def one_level(root_dir):
            yield root_dir, [], os.listdir(root_dir)
        walker = one_level(root)

    for dirpath, dirnames, filenames in walker:
        for fname in filenames:
            if not is_allowed_extension(fname, extensions):
                continue

            full_path = os.path.join(dirpath, fname)
            try:
                stat = os.stat(full_path)
            except OSError:
                # Skip files we can't stat (permissions, etc.)
                continue

            mtime = stat.st_mtime
            rel_path = os.path.relpath(full_path, root)

            results.append({
                "path": rel_path.replace("/", "\\"),
                "fullPath": full_path,
                "modifiedTimeEpoch": mtime
            })

    # Sort oldest → newest by modified time
    results.sort(key=lambda x: x["modifiedTimeEpoch"])

    # Convert epoch to ISO string
    for item in results:
        dt = datetime.fromtimestamp(item["modifiedTimeEpoch"], tz=timezone.utc)
        item["modifiedTime"] = dt.isoformat()
        del item["modifiedTimeEpoch"]

    return results

def main():
    config = load_config(CONFIG_FILE)

    root = config["icloud_photos_folder"]
    extensions = config["include_extensions"]
    recursive = bool(config.get("recursive", True))

    images = collect_images(root, extensions, recursive)

    output = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "root": root,
        "images": images
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    print(f"Written {len(images)} images to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
