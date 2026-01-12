"""
Download ASL Alphabet Dataset
-----------------------------

This script helps download the ASL Alphabet Dataset used for training.
The dataset contains ~80,000+ images of ASL letters organized by folders.

Dataset Source: Kaggle - ASL Alphabet Dataset
URL: https://www.kaggle.com/datasets/grassknoted/asl-alphabet

Note: You need a Kaggle account and API credentials to download.
Alternatively, you can manually download from the Kaggle website.
"""

import os
import sys
import zipfile
import subprocess
from pathlib import Path


def check_kaggle_installed():
    """Check if kaggle CLI is installed."""
    try:
        subprocess.run(["kaggle", "--version"], capture_output=True, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def download_with_kaggle_cli(dataset_path: str):
    """Download dataset using Kaggle CLI."""
    print("📥 Downloading ASL Alphabet Dataset using Kaggle CLI...")
    print("Dataset: grassknoted/asl-alphabet")
    
    try:
        # Download the dataset
        cmd = [
            "kaggle", "datasets", "download",
            "-d", "grassknoted/asl-alphabet",
            "-p", dataset_path,
            "--unzip"
        ]
        subprocess.run(cmd, check=True)
        print("✅ Download complete!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error downloading: {e}")
        return False


def extract_zip(zip_path: str, extract_to: str):
    """Extract zip file to destination."""
    print(f"📦 Extracting {zip_path} to {extract_to}...")
    try:
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(extract_to)
        print("✅ Extraction complete!")
        return True
    except Exception as e:
        print(f"❌ Error extracting: {e}")
        return False


def verify_dataset_structure(dataset_path: str):
    """Verify that dataset has the expected structure."""
    expected_classes = [
        'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M',
        'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z',
        'space', 'del', 'nothing'
    ]
    
    dataset_dir = Path(dataset_path)
    if not dataset_dir.exists():
        return False
    
    # Check for asl_alphabet_train folder
    train_folder = dataset_dir / "asl_alphabet_train"
    if not train_folder.exists():
        # Maybe it's directly in the dataset_path
        train_folder = dataset_dir
    
    found_classes = sorted([d.name for d in train_folder.iterdir() if d.is_dir()])
    
    print(f"\n📊 Dataset Structure:")
    print(f"   Location: {train_folder}")
    print(f"   Found {len(found_classes)} class folders")
    
    missing = set(expected_classes) - set(found_classes)
    if missing:
        print(f"   ⚠️  Missing classes: {missing}")
    else:
        print(f"   ✅ All expected classes found!")
    
    # Count images
    total_images = 0
    for class_dir in train_folder.iterdir():
        if class_dir.is_dir():
            images = list(class_dir.glob("*.jpg")) + list(class_dir.glob("*.jpeg")) + list(class_dir.glob("*.png"))
            total_images += len(images)
            if len(images) > 0:
                print(f"   {class_dir.name}: {len(images)} images")
    
    print(f"\n   Total images: {total_images}")
    return len(found_classes) >= 26  # At least A-Z


def main():
    project_root = Path(__file__).parent
    raw_data_dir = project_root / "data" / "raw"
    raw_data_dir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 60)
    print("ASL Alphabet Dataset Downloader")
    print("=" * 60)
    print(f"\nTarget directory: {raw_data_dir}")
    print("\nThis script will download the ASL Alphabet Dataset.")
    print("The dataset contains ~80,000+ images of ASL letters.\n")
    
    # Check if dataset already exists
    dataset_path = raw_data_dir / "asl_alphabet_train"
    if dataset_path.exists() and verify_dataset_structure(str(raw_data_dir)):
        print("\n✅ Dataset already exists!")
        response = input("Do you want to re-download? (y/N): ").strip().lower()
        if response != 'y':
            print("Skipping download.")
            return
    
    # Method 1: Try Kaggle CLI
    if check_kaggle_installed():
        print("\n✅ Kaggle CLI detected!")
        response = input("Use Kaggle CLI to download? (Y/n): ").strip().lower()
        if response != 'n':
            if download_with_kaggle_cli(str(raw_data_dir)):
                verify_dataset_structure(str(raw_data_dir))
                return
    
    # Method 2: Manual download instructions
    print("\n" + "=" * 60)
    print("MANUAL DOWNLOAD INSTRUCTIONS")
    print("=" * 60)
    print("\n1. Go to: https://www.kaggle.com/datasets/grassknoted/asl-alphabet")
    print("2. Click 'Download' button (requires Kaggle account)")
    print("3. Extract the zip file to:", raw_data_dir)
    print("4. Expected structure:")
    print("   data/raw/asl_alphabet_train/")
    print("   ├── A/")
    print("   │   ├── hand1_A_back_seg_1_cropped.jpeg")
    print("   │   └── ...")
    print("   ├── B/")
    print("   ├── ...")
    print("   ├── Z/")
    print("   ├── space/")
    print("   ├── del/")
    print("   └── nothing/")
    print("\n5. After extraction, run this script again to verify.")
    print("\nAlternative: If you have the zip file, place it in:")
    print(f"   {raw_data_dir}")
    print("   Then run this script again - it will extract automatically.")
    
    # Check for zip file
    zip_files = list(raw_data_dir.glob("*.zip"))
    if zip_files:
        print(f"\n📦 Found zip file(s): {[f.name for f in zip_files]}")
        response = input("Extract now? (Y/n): ").strip().lower()
        if response != 'n':
            for zip_file in zip_files:
                if extract_zip(str(zip_file), str(raw_data_dir)):
                    # Remove zip after extraction
                    zip_file.unlink()
                    print(f"🗑️  Removed {zip_file.name}")
            verify_dataset_structure(str(raw_data_dir))


if __name__ == "__main__":
    main()

