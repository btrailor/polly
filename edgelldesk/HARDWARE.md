# EdgeLLM — Hardware Inventory

## Primary Target Machine

### Machine: Brett-Mac-Studio-M4-Max
- **CPU**: Apple M4 Max (14-core P + 4-core E)
- **RAM**: 64GB unified memory
- **GPU**: M4 Max GPU (cores TBD — check System Information)
- **Neural Engine**: M4 Max NPU (cores TBD)
- **OS**: macOS (Darwin 25.5.0)
- **Storage**: SSD (capacity TBD)
- **Thermal constraints**: Desktop form factor — sustained loads should not throttle aggressively
- **Optimal backend**: MLX (native Metal 3, unified memory architecture)
- **LLM RAM budget**: ~48-56GB available for models (OS + apps reserve ~8-16GB)
- **Estimated max model size**: ~70B at Q4_K_M (~40GB), ~110B at Q4_0 (~60GB), ~30B at F16 (~60GB)
- **Architecture**: ARM64 (Apple Silicon)

## Secondary Machines
*For multi-device testing (exo cluster, etc.)*
- Mac Studio M4 Max (this machine) — primary
- No additional machines identified yet

## Benchmark Reference Machines
*Community-submitted or standard configs for comparison*

| Config | CPU | RAM | GPU | Notes |
|---|---|---|---|---|
| Mac Studio M3 Ultra | M3 Ultra | 128GB | 60-core Neural Engine | High-end reference |
| **Mac Studio M4 Max** | **M4 Max** | **64GB** | **M4 Max GPU** | **Our primary target** |
| Mac Studio M2 Ultra | M2 Ultra | 64GB | 32-core Neural Engine | Previous gen comparison |
| MacBook Pro M3 Pro | M3 Pro | 36GB | 18-core GPU | Portable reference |
| Consumer PC | Intel/AMD | 32GB | RTX 4070 | Windows/CUDA reference |
