"""
Standalone Executable Build Script using PyInstaller.
"""

import os
import shutil
import subprocess
import sys


def build():
    print("=== Starting Standalone EXE Build Pipeline ===")

    # Ensure plans directory and files are valid
    spec_file = "WhisperLabApp.spec"
    if not os.path.exists(spec_file):
        print(f"Error: Specification file '{spec_file}' not found.")
        sys.exit(1)

    # Backup existing dist/WhisperLabApp/data directory to preserve user MP3s/transcripts
    dist_data_dir = os.path.join("dist", "WhisperLabApp", "data")
    temp_data_backup = os.path.abspath("_temp_dist_data_backup")
    if os.path.exists(dist_data_dir):
        print("Preserving existing dist user data (MP3s and transcripts)...")
        if os.path.exists(temp_data_backup):
            shutil.rmtree(temp_data_backup, ignore_errors=True)
        shutil.copytree(dist_data_dir, temp_data_backup)

    try:
        # Clean previous build directories
        for path in ["build", "dist"]:
            if os.path.exists(path):
                print(f"Cleaning existing directory: {path}")
                shutil.rmtree(path, ignore_errors=True)

        # Run PyInstaller
        cmd = ["pyinstaller", spec_file, "--clean", "--noconfirm"]
        print(f"Running command: {' '.join(cmd)}")
        try:
            subprocess.run(cmd, check=True)
        except subprocess.CalledProcessError as e:
            print(f"PyInstaller build failed: {e}")
            sys.exit(1)

        # Post-build copy of example configuration & user files
        dist_dir = os.path.join("dist", "WhisperLabApp")
        if os.path.exists(dist_dir):
            dest_data_dir = os.path.join(dist_dir, "data")
            os.makedirs(dest_data_dir, exist_ok=True)
            src_cfg = os.path.join("data", "config.example.json")
            if os.path.exists(src_cfg):
                print(f"Copying template config to output distribution: {src_cfg}")
                shutil.copy(src_cfg, os.path.join(dest_data_dir, "config.example.json"))
            else:
                print("Warning: data/config.example.json not found to copy.")

            # Ensure input/output subdirectories exist
            dest_input = os.path.join(dest_data_dir, "input")
            dest_output = os.path.join(dest_data_dir, "output")
            os.makedirs(dest_input, exist_ok=True)
            os.makedirs(dest_output, exist_ok=True)

            # Sync files from root data/ into dist/data/ (preserving all user MP3s)
            for folder_name in ["input", "output"]:
                src_folder = os.path.join("data", folder_name)
                dst_folder = os.path.join(dest_data_dir, folder_name)
                if os.path.exists(src_folder):
                    for item in os.listdir(src_folder):
                        s_path = os.path.join(src_folder, item)
                        d_path = os.path.join(dst_folder, item)
                        if os.path.isfile(s_path) and not os.path.exists(d_path):
                            print(f"Copying root file to dist: {item}")
                            shutil.copy2(s_path, d_path)

            # Restore preserved user files from previous dist build
            if os.path.exists(temp_data_backup):
                print("Restoring preserved dist user files (MP3s and transcripts)...")
                for root, _, files in os.walk(temp_data_backup):
                    rel_path = os.path.relpath(root, temp_data_backup)
                    target_root = os.path.join(dest_data_dir, rel_path) if rel_path != "." else dest_data_dir
                    os.makedirs(target_root, exist_ok=True)
                    for file_name in files:
                        s_file = os.path.join(root, file_name)
                        d_file = os.path.join(target_root, file_name)
                        if not os.path.exists(d_file):
                            print(f"Restoring preserved file: {file_name}")
                            shutil.copy2(s_file, d_file)

            # Ensure Python DLLs (from sys.base_prefix) are copied to root executable directory
            py_ver_str = f"{sys.version_info.major}{sys.version_info.minor}"
            candidate_dlls = [
                os.path.join(sys.base_prefix, f"python{py_ver_str}.dll"),
                os.path.join(sys.base_prefix, "python3.dll"),
                os.path.join(sys.exec_prefix, f"python{py_ver_str}.dll"),
            ]
            for src_dll in candidate_dlls:
                if os.path.exists(src_dll):
                    dst_dll = os.path.join(dist_dir, os.path.basename(src_dll))
                    print(
                        f"Copying {os.path.basename(src_dll)} from Python installation ({src_dll}) to output..."
                    )
                    shutil.copy(src_dll, dst_dll)

            print("\n=== Build Completed Successfully! ===")
            print(f"Executable folder located at: {os.path.abspath(dist_dir)}")
            print(
                f"Executable: {os.path.abspath(os.path.join(dist_dir, 'WhisperLabApp.exe'))}"
            )
        else:
            print("Error: Build directory not created.")
            sys.exit(1)
    finally:
        if os.path.exists(temp_data_backup):
            print("Cleaning up temporary backup folder...")
            shutil.rmtree(temp_data_backup, ignore_errors=True)


if __name__ == "__main__":
    build()
