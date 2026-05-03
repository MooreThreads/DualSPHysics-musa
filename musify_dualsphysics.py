#!/usr/bin/env python3
"""
CUDA-to-MUSA porting script for DualSPHysics.
Processes src/source/ and src_mphase/ directories:
1. Renames .cu -> .mu files
2. Applies CUDA->MUSA API text replacements using general.json + custom rules
3. Updates include references
"""
import json
import os
import re
import shutil

PROJECT_DIR = "/workspace/repos/DualSPHysics"

# Load the general.json mapping
with open("/usr/local/musa/tools/general.json") as f:
    GENERAL_MAP = json.load(f)

# Custom mapping rules specific to DualSPHysics
CUSTOM_MAP = {
    # Header includes
    "#include <cuda_runtime_api.h>": "#include <musa_runtime_api.h>",
    "#include <cuda_runtime.h>": "#include <musa_runtime.h>",
    "#include <cuda.h>": "#include <musa.h>",
    # Compiler macros
    "__NVCC__": "__MUSACC__",
    "__CUDACC__": "__MUSACC__",
    "CUDART_VERSION": "MUSART_VERSION",
    # Version macros
    "CUDA_VERSION": "MUSA_VERSION",
}

# Files to process: all .cu, .cuh, .cpp, .h in src/source/ and src_mphase/
SOURCE_DIRS = [
    os.path.join(PROJECT_DIR, "src", "source"),
    os.path.join(PROJECT_DIR, "src_mphase", "DSPH_v5.0_NNewtonian", "source"),
]

def get_files_to_process(source_dir):
    """Get all source files that need processing."""
    files = []
    for root, dirs, filenames in os.walk(source_dir):
        for fn in filenames:
            if fn.endswith(('.cu', '.cuh', '.cpp', '.h')):
                files.append(os.path.join(root, fn))
    return sorted(files)

def apply_replacements(content):
    """Apply CUDA->MUSA text replacements."""
    # Apply custom mappings first (more specific)
    for old, new in CUSTOM_MAP.items():
        content = content.replace(old, new)
    
    # Apply general.json mappings (sorted by key length descending for longest match first)
    sorted_keys = sorted(GENERAL_MAP.keys(), key=len, reverse=True)
    for old in sorted_keys:
        new = GENERAL_MAP[old]
        if old in content:
            content = content.replace(old, new)
    
    return content

def rename_cu_to_mu(filepath):
    """Rename .cu to .mu file."""
    if filepath.endswith('.cu'):
        new_path = filepath[:-3] + '.mu'
        os.rename(filepath, new_path)
        return new_path
    elif filepath.endswith('.cuh'):
        new_path = filepath[:-4] + '.muh'
        os.rename(filepath, new_path)
        return new_path
    return filepath

def update_local_includes(content):
    """Update local .cuh includes to .muh."""
    # Replace #include "xxx.cuh" -> #include "xxx.muh"
    content = re.sub(r'#include\s+"([^"]+)\.cuh"', r'#include "\1.muh"', content)
    # Replace #include "xxx_ker.cu" style includes if any
    content = re.sub(r'#include\s+"([^"]+)\.cu"', r'#include "\1.mu"', content)
    return content

def process_file(filepath):
    """Process a single source file."""
    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
        content = f.read()
    
    original = content
    
    # Apply text replacements
    content = apply_replacements(content)
    
    # Update local includes
    content = update_local_includes(content)
    
    # Write back
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    return content != original

def main():
    total_modified = 0
    total_renamed = 0
    
    for source_dir in SOURCE_DIRS:
        if not os.path.exists(source_dir):
            print(f"Skipping non-existent dir: {source_dir}")
            continue
        
        print(f"\nProcessing: {source_dir}")
        files = get_files_to_process(source_dir)
        print(f"  Found {len(files)} source files")
        
        # First pass: apply text replacements to ALL files
        for fp in files:
            modified = process_file(fp)
            if modified:
                total_modified += 1
                print(f"  Modified: {os.path.basename(fp)}")
        
        # Second pass: rename .cu -> .mu, .cuh -> .muh
        cu_files = [f for f in files if f.endswith(('.cu', '.cuh'))]
        for fp in cu_files:
            new_path = rename_cu_to_mu(fp)
            if new_path != fp:
                total_renamed += 1
                print(f"  Renamed: {os.path.basename(fp)} -> {os.path.basename(new_path)}")
    
    print(f"\nDone! Modified {total_modified} files, renamed {total_renamed} files.")

if __name__ == "__main__":
    main()
