# Docker Image Audit Plan — btrailor/aleph-builder

**Status:** PENDING — cannot execute without Docker daemon access.

## Objective
Inspect and document the contents of the `btrailor/aleph-builder` Docker image, including:
- Base OS version
- Installed packages
- `avr32-gcc` version
- binutils version
- libc/newlib version
- Custom build scripts or entrypoints

## Commands to run once Docker is available

### 1. Image metadata
```bash
docker inspect btrailor/aleph-builder
```

### 2. Base OS
```bash
docker run --rm btrailor/aleph-builder cat /etc/os-release
```

### 3. AVR32 toolchain version
```bash
docker run --rm btrailor/aleph-builder avr32-gcc --version
docker run --rm btrailor/aleph-builder avr32-ld --version
docker run --rm btrailor/aleph-builder avr32-objdump --version
```

### 4. Host/build toolchain version
```bash
docker run --rm btrailor/aleph-builder gcc --version
```

### 5. Installed packages related to toolchain
```bash
docker run --rm btrailor/aleph-builder dpkg -l | grep -E 'avr32|gcc|binutils|newlib|libc'
docker run --rm btrailor/aleph-builder find /usr -maxdepth 3 -name '*avr32*' -o -name '*newlib*'
```

### 6. Custom build scripts / entrypoint
```bash
docker run --rm btrailor/aleph-builder ls -la /usr/local/bin/
docker inspect btrailor/aleph-builder | grep -A5 -B5 'Entrypoint\|Cmd'
```

### 7. Dockerfile/source reconstruction (if available on Docker Hub)
```bash
docker history --no-trunc btrailor/aleph-builder
```

## Where to archive results
Add findings to `/Users/brettgershon/.openclaw/workspace/projects/aleph-toolchain/.context/STATE.md` and append to this file.
