import json
import os
import argparse
from datetime import datetime
from pathlib import Path
from PIL import Image
from PIL.ExifTags import TAGS

def get_date_taken(path):
    """Extracts EXIF date taken or falls back to file modification time."""
    try:
        with Image.open(path) as img:
            exif = img._getexif()
            if exif:
                for tag, value in exif.items():
                    decoded = TAGS.get(tag, tag)
                    if decoded == "DateTimeOriginal":
                        return datetime.strptime(value, '%Y:%m:%d %H:%M:%S')
    except Exception:
        pass
    # Fallback to system mtime if EXIF is missing or file is not an image
    return datetime.fromtimestamp(os.path.getmtime(path))

def main():
    # Setup CLI Arguments
    parser = argparse.ArgumentParser()
    parser.add_argument("--start_date", help="Format: YYYY-MM-DD")
    parser.add_argument("--end_date", help="Format: YYYY-MM-DD")
    args = parser.parse_args()

    # Load Config
    with open('config.json', 'r') as f:
        config = json.load(f)

    # Convert Windows Path to WSL Path if necessary
    root_path = config['icloud_photos_folder'] #.replace('C:\\', '/mnt/c/').replace('\\', '/')
    extensions = tuple(ext.lower() for ext in config['include_extensions'])
    
    start_dt = datetime.strptime(args.start_date, '%Y-%m-%d') if args.start_date else None
    end_dt = datetime.strptime(args.end_date, '%Y-%m-%d') if args.end_date else None

    photo_data = []

    # Gather files
    path_obj = Path(root_path)
    glob_pattern = "**/*" if config.get('recursive') else "*"
    
    print(f"Scanning {root_path}...")

    for file_path in path_obj.glob(glob_pattern):
        if file_path.suffix.lower() in extensions:
            date_taken = get_date_taken(file_path)
            
            # Apply Date Filtering
            if start_dt and date_taken < start_dt:
                continue
            if end_dt and date_taken > end_dt:
                continue
                
            # Store Windows-style path for the JS output
            win_path = str(file_path).replace('/mnt/c/', 'C:\\').replace('/', '\\')
            photo_data.append((date_taken, win_path))

    # Sort by date (Oldest to Newest)
    photo_data.sort(key=lambda x: x[0])

    # Generate photos.js
    just_paths = [item[1] for item in photo_data]
    with open('photos.js', 'w') as f:
        f.write("window.GENERATED_IMAGE_LIST = ")
        json.dump(just_paths, f, indent=2)
        f.write(";")

    print(f"Done! Processed {len(just_paths)} photos into photos.js")

if __name__ == "__main__":
    main()