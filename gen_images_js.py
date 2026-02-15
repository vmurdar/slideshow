import os
import json
import argparse
from datetime import datetime, timezone
from PIL import Image
from PIL.ExifTags import TAGS

CONFIG_FILE = "config.json"
OUTPUT_FILE = "images.js"

def load_config(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def parse_iso_like(value):
    if not value:
        return None
    value = value.strip()
    formats = ["%Y-%m-%d", "%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S"]
    for fmt in formats:
        try:
            dt = datetime.strptime(value, fmt)
            return dt.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    raise ValueError(f"Unrecognized date/time format: {value!r}")

def get_photo_date(file_path):
    """Get DateTimeOriginal from EXIF, fallback to file mtime"""
    # Try EXIF first
    try:
        with Image.open(file_path) as img:
            exif = img.getexif()
            if exif:
                for tag_id, value in exif.items():
                    tag = TAGS.get(tag_id, tag_id)
                    if tag == 'DateTimeOriginal':
                        dt_str = value
                        dt = datetime.strptime(dt_str, "%Y:%m:%d %H:%M:%S")
                        return dt.replace(tzinfo=timezone.utc)
    except Exception as e:
        pass  # Silent fail for EXIF
    
    # Fallback to file modification time
    try:
        stat = os.stat(file_path)
        return datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)
    except OSError:
        return None

def is_allowed_extension(filename, extensions):
    _, ext = os.path.splitext(filename)
    return ext.lower() in {e.lower() for e in extensions}

def collect_images(root, extensions, recursive, start_dt, end_dt):
    results = []
    
    if recursive:
        walker = os.walk(root)
    else:
        def one_level(root_dir):
            yield root_dir, [], os.listdir(root_dir)
        walker = one_level(root)
    
    print("DEBUG: Scanning files...")
    file_count = 0
    valid_count = 0
    
    for dirpath, dirnames, filenames in walker:
        for fname in filenames:
            file_count += 1
            if not is_allowed_extension(fname, extensions):
                continue
            
            full_path = os.path.join(dirpath, fname)
            photo_dt = get_photo_date(full_path)
            
            if not photo_dt:
                print(f"DEBUG: Skipping {fname} - no date")
                continue
            
            valid_count += 1
            
            if start_dt and photo_dt < start_dt:
                print(f"DEBUG: Skipping {fname} - before start date")
                continue
            if end_dt and photo_dt > end_dt:
                print(f"DEBUG: Skipping {fname} - after end date")
                continue
            
            results.append((full_path, photo_dt))
            print(f"DEBUG: Added {os.path.basename(full_path)} - {photo_dt.date()}")
    
    print(f"DEBUG: Processed {file_count} files, {valid_count} valid, {len(results)} in results")
    
    # Sort oldest → newest
    results.sort(key=lambda x: x[1])
    
    print(f"DEBUG: After sort, first 5:")
    for i, (full_path, photo_dt) in enumerate(results[:5]):
        print(f"  {photo_dt.isoformat()}  {os.path.basename(full_path)}")
    
    return [full_path for (full_path, _) in results]

def write_images_js(paths, output_path):
    print(f"DEBUG: write_images_js called with {len(paths)} paths")
    if not paths:
        print("ERROR: No paths to write!")
        return
    
    js_lines = []
    js_lines.append("// Auto-generated; do not edit by hand.")
    js_lines.append("window.GENERATED_IMAGE_LIST = [")
    
    for i, p in enumerate(paths):
        escaped = p.replace("\\", "\\\\").replace('"', '\\"')
        comma = "," if i < len(paths) - 1 else ""
        js_lines.append(f'  "{escaped}"{comma}')
    
    js_lines.append("];")
    js_text = "\n".join(js_lines)
    
    try:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(js_text)
        print(f"SUCCESS: Wrote {len(paths)} images to {output_path}")
    except Exception as e:
        print(f"ERROR writing {output_path}: {e}")

def main():
    parser = argparse.ArgumentParser(description="Generate images.js sorted by EXIF Date taken")
    parser.add_argument("--config", default=CONFIG_FILE)
    parser.add_argument("--output", default=OUTPUT_FILE)
    parser.add_argument("--start")
    parser.add_argument("--end")
    args = parser.parse_args()
    
    print("=== Starting image list generation ===")
    
    config = load_config(args.config)
    root = config["icloud_photos_folder"]
    extensions = config["include_extensions"]
    recursive = bool(config.get("recursive", True))
    
    start_dt = parse_iso_like(args.start) if args.start else None
    end_dt = parse_iso_like(args.end) if args.end else None
    
    print(f"Root: {root}")
    print(f"Extensions: {extensions}")
    print(f"Recursive: {recursive}")
    if start_dt:
        print(f"Start: {start_dt.date()}")
    if end_dt:
        print(f"End: {end_dt.date()}")
    
    images = collect_images(root, extensions, recursive, start_dt, end_dt)
    print(f"FINAL: collect_images returned {len(images)} paths")
    
    write_images_js(images, args.output)
    print("=== Done ===")

if __name__ == "__main__":
    main()
