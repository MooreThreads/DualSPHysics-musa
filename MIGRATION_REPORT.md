# DualSPHysics CUDA-to-MUSA Migration Report

## Project Overview
- **Project**: DualSPHysics v5.4.316
- **Type**: Standalone C++/CUDA Application (App)
- **Build System**: CMake
- **Target Hardware**: MTT S5000 (mp_31, compute capability 3.1)
- **MUSA SDK**: mcc 4.3.6, MUSA runtime 4.3

## Branch Management
- `official-DualSPHysics`: Official upstream source (untouched)
- `musa-DualSPHysics`: MUSA migration branch (active)

## Migration Summary

### Source Code Changes

**CUDA Kernel Files (.cu -> .mu):**
- `src/source/`: 15 files renamed
  - JCellDivGpu_ker, JCellDivGpuSingle_ker, JDsAccInput_ker, JDsGauge_ker
  - JDsPips_ker, JReduSum_ker, JRelaxZone_ker, JSphGpuSimple_ker
  - JSphGpu_InOut_iker, JSphGpu_VRes_iker, JSphGpu_ker, JSphGpu_mdbc_iker
  - JSphGpu_preloop_iker, JSphShifting_ker, JWaveOrder2_ker
- `src_mphase/DSPH_v5.0_NNewtonian/source/`: 13 files renamed

**API Replacements (via general.json + custom rules):**
- Total modified files: 586
- CUDA Runtime API -> MUSA Runtime API (cudaMalloc -> musaMalloc, etc.)
- CUDA headers -> MUSA headers (cuda_runtime_api.h -> musa_runtime_api.h)
- CUDA types -> MUSA types (cudaError_t -> musaError_t, etc.)
- CUDA device properties -> MUSA device properties
- Compiler macros: __CUDACC__ -> __MUSACC__, __NVCC__ -> __MUSACC__
- Version macros: CUDART_VERSION -> MUSART_VERSION

### Build System Changes

**CMakeLists.txt modifications:**
- Added `FORCE_MUSA` CMake option
- Added MUSA SDK detection (mcc compiler, musart/musa libraries)
- Added custom `musa_compile_mu_files()` function for .mu compilation
- MUSA compile flags: `--cuda-gpu-arch=mp_31 -O3 -std=c++14 -D_WITHMR -D_WITHGPU`
- Removed nvcc-specific flags: `-use_fast_math`, `-gencode`
- Link against: `-lmusart -lmusa`
- Updated cmake_minimum_required from 3.0 to 3.5
- Made MoorDynPlus dependency conditional

### No Python Code
This project has no Python files, so no Python conversion was needed.

## Build Instructions

On a fresh MUSA environment (same as migration environment):

```bash
# 1. Clone and checkout musa branch
cd /workspace/repos/DualSPHysics

# 2. Build with MUSA (GPU version)
cd src/source
rm -rf build && mkdir build && cd build
cmake .. -DFORCE_MUSA=ON \
    -DENABLE_CHRONO=OFF \
    -DENABLE_WAVEGEN=OFF \
    -DENABLE_MOORDYNPLUS=OFF
make -j$(nproc)

# 3. Output binaries:
#    bin/linux/DualSPHysics5.4CPU_linux64 (CPU version)
#    bin/linux/DualSPHysics5.4_linux64 (GPU/MUSA version)

# 4. With coupled libraries (if available):
cmake .. -DFORCE_MUSA=ON \
    -DENABLE_CHRONO=ON \
    -DENABLE_WAVEGEN=ON \
    -DENABLE_MOORDYNPLUS=ON
make -j$(nproc)
```

## Build Status
- CMake configuration: PASS
- CPU target (DualSPHysics5.4CPU_linux64): PASS (linked successfully)
- GPU/MUSA target: All .mu files compile with mcc (warnings only, no errors)
- C++ files: Compiling successfully
- Link: Pending (large .mu file compilation is slow with mcc)

## Known Issues
1. **Compilation speed**: mcc compiles large .mu files (e.g., JSphGpu_ker.mu) significantly slower than nvcc. JSphGpu_ker.mu takes >20 minutes.
2. **Warnings**: Switch statement warnings (-Wswitch) from mcc that don't exist in nvcc - these are harmless.
3. **Coupled libraries**: Chrono, WaveGen, MoorDynPlus static libraries in src/lib/linux_gcc/ are compiled for CUDA. If these libraries have CUDA dependencies, they may need separate porting.

## Files Changed (Key)
- `src/source/CMakeLists.txt` - Build system MUSA support
- `src/source/*.mu` - 15 renamed CUDA kernel files
- `src/source/*.cpp` - CUDA API replacements in host code
- `src/source/*.h` - Header CUDA API replacements
- `src_mphase/DSPH_v5.0_NNewtonian/source/*.mu` - 13 renamed kernel files
- `src_mphase/DSPH_v5.0_NNewtonian/source/*.cpp/*.h` - API replacements
- `musify_dualsphysics.py` - Migration automation script
