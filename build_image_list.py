import json
import os
import pathlib
import re

CONFIG_FILE = "config.json"
INDEX_FILE = "index.html"

def load_config():
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def find_images(root, exts, recursive=True):
    root_path = pathlib.Path(root)
    found = []
    if recursive:
        for path in root_path.rglob("*"):
            if path.is_file() and path.suffix.lower() in exts:
                found.append(path)
    else:
        for path in root_path.iterdir():
            if path.is_file() and path.suffix.lower() in exts:
                found.append(path)
    # Sort by path (and effectively by date if iCloud names encode time)
    found.sort()
    return found

def to_file_url(path_obj: pathlib.Path) -> str:
    # Convert to file:/// URL safe for Windows paths
    return path_obj.resolve().as_uri()

def update_index_html(image_urls):
    with open(INDEX_FILE, "r", encoding="utf-8") as f:
        html = f.read()

    # Regex to find "let imageList = [ ... ];"
    pattern = r"let\s+imageList\s*=\s*\[[\s\S]*?\];"
    new_list = "let imageList = [\n"
    for url in image_urls:
        new_list += f'      "{url}",\n'
    new_list += "    ];"

    if not re.search(pattern, html):
        raise RuntimeError("Could not find 'let imageList = [...]' block in index.html")

    new_html = re.sub(pattern, new_list, html)

    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        f.write(new_html)

    print(f"Updated {INDEX_FILE} with {len(image_urls)} images.")

def main():
    config = load_config()
    folder = config["icloud_photos_folder"]
    exts = [e.lower() for e in config.get("include_extensions", [])]
    recursive = bool(config.get("recursive", True))

    if not os.path.isdir(folder):
        raise SystemExit(f"Configured folder does not exist: {folder}")

    images = find_images(folder, exts, recursive=recursive)
    if not images:
        print("No images found; index.html will have an empty imageList.")
    image_urls = [to_file_url(p) for p in images]
    update_index_html(image_urls)

if __name__ == "__main__":
    main()
