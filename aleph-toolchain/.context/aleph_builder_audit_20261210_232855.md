# Docker audit results for aleph-builder:latest

## Image metadata (inspect)
[
    {
        "Id": "sha256:059b369b464d8009364af217e61aee4b24a2b6201092f44ca17715808559f46c",
        "RepoTags": [
            "aleph-builder:latest"
        ],
        "RepoDigests": [
            "aleph-builder@sha256:059b369b464d8009364af217e61aee4b24a2b6201092f44ca17715808559f46c"
        ],
        "Comment": "buildkit.dockerfile.v0",
        "Created": "2026-01-12T21:54:45.026284715-05:00",
        "Config": {
            "Env": [
                "PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
                "DEBIAN_FRONTEND=noninteractive"
            ],
            "Cmd": [
                "/bin/bash"
            ],
            "WorkingDir": "/root",
            "Labels": {
                "org.opencontainers.image.ref.name": "ubuntu",
                "org.opencontainers.image.version": "24.04"
            }
        },
        "Architecture": "amd64",
        "Os": "linux",
        "Size": 1243698775,
        "RootFS": {
            "Type": "layers",
            "Layers": [
                "sha256:e8bce0aabd687e9ee90e0bada33884f40b277196f72aac9934357472863a80ae",
                "sha256:e0467b8b5f7863d8be69089b675e6a9744c9804d73d8dbadc298ebcd1ad21a21",
                "sha256:075fb1c827b8a81e58a2de3e134e3710ca6660b469f1fd8875d87b15a16acd01",
                "sha256:5f70bf18a086007016e948b04aed3b82103a36bea41755b6cddfaf10ace3c6ef",
                "sha256:59031f113fbae1280ae89dfb7224ea5ec4a781045b943821d42e4d7a786dc169",
                "sha256:7d6b6d9217ba37bb7e8e2da90d72d199b291ec0c380b327b0749c1aa3a391415",
                "sha256:458830c5c70862e56aa2496f11b8acd0c3748f37552b1c35f99bc92918c84fd7",
                "sha256:c603287534ef4bf0312344c2df445b0791afc2012ec71d7a1aa9a3deae0ad0f4",
                "sha256:c44421f0d21b2939cfa83eb75d87970aaeed7050cc936f1b0be5ae91774270b5",
                "sha256:0f24fcb441445d877e3f6938762d3b0d23489966698fa5e6106093c9debd7fce",
                "sha256:1ebbbe9837788ce73edf90141ad469e985000054abdf71e7e1704fa150f44bc2",
                "sha256:5f70bf18a086007016e948b04aed3b82103a36bea41755b6cddfaf10ace3c6ef"
            ]
        },
        "Metadata": {
            "LastTagTime": "2026-05-28T01:50:26.386735962Z"
        },
        "Descriptor": {
            "mediaType": "application/vnd.oci.image.manifest.v1+json",
            "digest": "sha256:059b369b464d8009364af217e61aee4b24a2b6201092f44ca17715808559f46c",
            "size": 2075,
            "annotations": {
                "io.containerd.image.name": "docker.io/library/aleph-builder:latest",
                "org.opencontainers.image.ref.name": "latest"
            }
        }
    }
]

## Base OS
PRETTY_NAME="Ubuntu 24.04.3 LTS"
NAME="Ubuntu"
VERSION_ID="24.04"
VERSION="24.04.3 LTS (Noble Numbat)"
VERSION_CODENAME=noble
ID=ubuntu
ID_LIKE=debian
HOME_URL="https://www.ubuntu.com/"
SUPPORT_URL="https://help.ubuntu.com/"
BUG_REPORT_URL="https://bugs.launchpad.net/ubuntu/"
PRIVACY_POLICY_URL="https://www.ubuntu.com/legal/terms-and-policies/privacy-policy"
UBUNTU_CODENAME=noble
LOGO=ubuntu-logo

## AVR32 toolchain
avr32-gcc (AVR_32_bit_GNU_Toolchain_3.4.3_820) 4.4.7
Copyright (C) 2010 Free Software Foundation, Inc.
This is free software; see the source for copying conditions.  There is NO
warranty; not even for MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

GNU ld (AVR_32_bit_GNU_Toolchain_3.4.3_820) 2.23.1
Copyright 2012 Free Software Foundation, Inc.
This program is free software; you may redistribute it under the terms of
the GNU General Public License version 3 or (at your option) a later version.
This program has absolutely no warranty.
GNU objdump (AVR_32_bit_GNU_Toolchain_3.4.3_820) 2.23.1
Copyright 2012 Free Software Foundation, Inc.
This program is free software; you may redistribute it under the terms of
the GNU General Public License version 3 or (at your option) any later version.
This program has absolutely no warranty.

## Blackfin toolchain
bfin-elf-gcc (ADI-2014R1-RC2) 4.3.5
Copyright (C) 2008 Free Software Foundation, Inc.
This is free software; see the source for copying conditions.  There is NO
warranty; not even for MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

GNU ld (ADI-2014R1-RC2) 2.21
Copyright 2010 Free Software Foundation, Inc.
This program is free software; you may redistribute it under the terms of
the GNU General Public License version 3 or (at your option) a later version.
This program has absolutely no warranty.
GNU objdump (ADI-2014R1-RC2) 2.21
Copyright 2010 Free Software Foundation, Inc.
This program is free software; you may redistribute it under the terms of
the GNU General Public License version 3 or (at your option) any later version.
This program has absolutely no warranty.

## Host/build GCC
gcc (Ubuntu 13.3.0-6ubuntu2~24.04) 13.3.0
Copyright (C) 2023 Free Software Foundation, Inc.
This is free software; see the source for copying conditions.  There is NO
warranty; not even for MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

g++ (Ubuntu 13.3.0-6ubuntu2~24.04) 13.3.0
Copyright (C) 2023 Free Software Foundation, Inc.
This is free software; see the source for copying conditions.  There is NO
warranty; not even for MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.


## Toolchain packages
ii  binutils                        2.42-4ubuntu2.8                   amd64        GNU assembler, linker and binary utilities
ii  binutils-common:amd64           2.42-4ubuntu2.8                   amd64        Common files for the GNU assembler, linker and binary utilities
ii  binutils-x86-64-linux-gnu       2.42-4ubuntu2.8                   amd64        GNU binary utilities, for x86-64-linux-gnu target
ii  gcc                             4:13.2.0-7ubuntu1                 amd64        GNU C compiler
ii  gcc-13                          13.3.0-6ubuntu2~24.04             amd64        GNU C compiler
ii  gcc-13-base:amd64               13.3.0-6ubuntu2~24.04             amd64        GCC, the GNU Compiler Collection (base package)
ii  gcc-13-multilib                 13.3.0-6ubuntu2~24.04             amd64        GNU C compiler (multilib support)
ii  gcc-13-x86-64-linux-gnu         13.3.0-6ubuntu2~24.04             amd64        GNU C compiler for the x86_64-linux-gnu architecture
ii  gcc-14-base:amd64               14.2.0-4ubuntu2~24.04             amd64        GCC, the GNU Compiler Collection (base package)
ii  gcc-multilib                    4:13.2.0-7ubuntu1                 amd64        GNU C compiler (multilib files)
ii  gcc-x86-64-linux-gnu            4:13.2.0-7ubuntu1                 amd64        GNU C compiler for the amd64 architecture
ii  lib32gcc-13-dev                 13.3.0-6ubuntu2~24.04             amd64        GCC support library (32 bit development files)
ii  lib32gcc-s1                     14.2.0-4ubuntu2~24.04             amd64        GCC support library (32 bit Version)
ii  libbinutils:amd64               2.42-4ubuntu2.8                   amd64        GNU binary utilities (private shared library)
ii  libc-bin                        2.39-0ubuntu8.6                   amd64        GNU C Library: Binaries
ii  libc-dev-bin                    2.39-0ubuntu8.6                   amd64        GNU C Library: Development binaries
ii  libc-devtools                   2.39-0ubuntu8.6                   amd64        GNU C Library: Development tools
ii  libc6:amd64                     2.39-0ubuntu8.6                   amd64        GNU C Library: Shared libraries
ii  libc6-dev:amd64                 2.39-0ubuntu8.6                   amd64        GNU C Library: Development Libraries and Header Files
ii  libc6-dev-i386                  2.39-0ubuntu8.6                   amd64        GNU C Library: 32-bit development libraries for AMD64
ii  libc6-dev-x32                   2.39-0ubuntu8.6                   amd64        GNU C Library: X32 ABI Development Libraries for AMD64
ii  libc6-i386                      2.39-0ubuntu8.6                   amd64        GNU C Library: 32-bit shared libraries for AMD64
ii  libc6-x32                       2.39-0ubuntu8.6                   amd64        GNU C Library: X32 ABI Shared libraries for AMD64
ii  libcap-ng0:amd64                0.8.4-2build2                     amd64        alternate POSIX capabilities library
ii  libcap2:amd64                   1:2.66-5ubuntu2.2                 amd64        POSIX 1003.1e capabilities (library)
ii  libcbor0.10:amd64               0.10.2-1.2ubuntu2                 amd64        library for parsing and generating CBOR (RFC 7049)
ii  libcc1-0:amd64                  14.2.0-4ubuntu2~24.04             amd64        GCC cc1 plugin for GDB
ii  libcom-err2:amd64               1.47.0-2.4~exp1ubuntu4.1          amd64        common error description library
ii  libcrypt-dev:amd64              1:4.4.36-4build1                  amd64        libcrypt development files
ii  libcrypt1:amd64                 1:4.4.36-4build1                  amd64        libcrypt shared library
ii  libcryptsetup12:amd64           2:2.7.0-1ubuntu4.2                amd64        disk encryption support - shared library
ii  libctf-nobfd0:amd64             2.42-4ubuntu2.8                   amd64        Compact C Type Format library (runtime, no BFD dependency)
ii  libctf0:amd64                   2.42-4ubuntu2.8                   amd64        Compact C Type Format library (runtime, BFD dependency)
ii  libcurl3t64-gnutls:amd64        8.5.0-2ubuntu10.6                 amd64        easy-to-use client-side URL transfer library (GnuTLS flavour)
ii  libgcc-13-dev:amd64             13.3.0-6ubuntu2~24.04             amd64        GCC support library (development files)
ii  libgcc-s1:amd64                 14.2.0-4ubuntu2~24.04             amd64        GCC support library
ii  liblocale-gettext-perl          1.07-6ubuntu5                     amd64        module using libc functions for internationalization in Perl
ii  libx32gcc-13-dev                13.3.0-6ubuntu2~24.04             amd64        GCC support library (x32 development files)
ii  libx32gcc-s1                    14.2.0-4ubuntu2~24.04             amd64        GCC support library (x32)
ii  linux-libc-dev:amd64            6.8.0-90.91                       amd64        Linux Kernel Headers for development

## Toolchain files under /root and /opt
total 36
drwx------ 1 root root 4096 Jan 13  2026 .
drwxr-xr-x 1 root root 4096 Dec 11 04:28 ..
-rw-r--r-- 1 root root 3212 Jan 13  2026 .bashrc
drwxr-xr-x 1 root root 4096 Dec 11 04:28 .cache
-rw-r--r-- 1 root root  161 Apr 22  2024 .profile
drwx------ 2 root root 4096 Jan 13  2026 .ssh
-rw-r--r-- 1 root root  215 Jan 13  2026 .wget-hsts
drwxr-xr-x 1 1782 1007 4096 Aug 20  2015 avr32-toolchain-linux
total 29412
drwxrwxr-x 1 1004 1004     4096 Mar 26  2014 .
drwxr-xr-x 1 root root     4096 Dec 11 04:28 ..
drwxr-xr-x 2 root root    12288 Sep  7  2015 avr32
-rw-r--r-- 1 root root 27447585 Jan 13  2026 avr32-gnu-toolchain-3.4.3.820-linux.any.x86_64.tar.gz
-rw-r--r-- 1 root root  2638222 Jan 13  2026 avr32-headers-6.2.0.742.zip
drwxrwxr-x 3 1004 1004     4096 Mar 26  2014 uClinux
/root/avr32-toolchain-linux
/root/avr32-toolchain-linux/libexec
/root/avr32-toolchain-linux/libexec/gcc
/root/avr32-toolchain-linux/info
/root/avr32-toolchain-linux/share
/root/avr32-toolchain-linux/share/info
/root/avr32-toolchain-linux/share/man
/root/avr32-toolchain-linux/share/doc
/root/avr32-toolchain-linux/lib64
/root/avr32-toolchain-linux/avr32
/root/avr32-toolchain-linux/avr32/lib
/root/avr32-toolchain-linux/avr32/bin
/root/avr32-toolchain-linux/avr32/include
/root/avr32-toolchain-linux/lib
/root/avr32-toolchain-linux/lib/gcc
/root/avr32-toolchain-linux/bin
/root/avr32-toolchain-linux/include
/opt/uClinux
/opt/uClinux/bfin-elf
/opt/uClinux/bfin-elf/bfin-elf
/opt/uClinux/bfin-elf/bfin-elf/lib
/opt/uClinux/bfin-elf/bfin-elf/bin
/opt/uClinux/bfin-elf/bfin-elf/include
/opt/uClinux/bfin-elf/libexec
/opt/uClinux/bfin-elf/libexec/gcc
/opt/uClinux/bfin-elf/info
/opt/uClinux/bfin-elf/share
/opt/uClinux/bfin-elf/share/itcl3.2
/opt/uClinux/bfin-elf/share/tcl8.4
/opt/uClinux/bfin-elf/share/info
/opt/uClinux/bfin-elf/share/man
/opt/uClinux/bfin-elf/share/iwidgets4.0.1
/opt/uClinux/bfin-elf/share/redhat
/opt/uClinux/bfin-elf/share/urjtag
/opt/uClinux/bfin-elf/share/locale
/opt/uClinux/bfin-elf/share/itk3.2
/opt/uClinux/bfin-elf/share/insight1.0
/opt/uClinux/bfin-elf/share/tk8.4
/opt/uClinux/bfin-elf/man
/opt/uClinux/bfin-elf/man/man7
/opt/uClinux/bfin-elf/man/man1
/opt/uClinux/bfin-elf/lib
/opt/uClinux/bfin-elf/lib/itcl3.2
/opt/uClinux/bfin-elf/lib/gcc
/opt/uClinux/bfin-elf/lib/itk3.2
/opt/uClinux/bfin-elf/lib/insight1.0
/opt/uClinux/bfin-elf/bin

## All binaries in toolchain bin dirs
total 26852
drwxr-xr-x 2 1782 1007    4096 Aug 20  2015 .
drwxr-xr-x 1 1782 1007    4096 Aug 20  2015 ..
-rwxr-xr-x 1 1782 1007 1192888 Aug 20  2015 avr32-addr2line
-rwxr-xr-x 2 1782 1007 1216024 Aug 20  2015 avr32-ar
-rwxr-xr-x 2 1782 1007 1568888 Aug 20  2015 avr32-as
-rwxr-xr-x 2 1782 1007  902904 Aug 20  2015 avr32-c++
-rwxr-xr-x 1 1782 1007 1192472 Aug 20  2015 avr32-c++filt
-rwxr-xr-x 1 1782 1007  902072 Aug 20  2015 avr32-cpp
-rwxr-xr-x 1 1782 1007  712280 Aug 20  2015 avr32-elfedit
-rwxr-xr-x 2 1782 1007  902904 Aug 20  2015 avr32-g++
-rwxr-xr-x 2 1782 1007  900952 Aug 20  2015 avr32-gcc
-rwxr-xr-x 2 1782 1007  900952 Aug 20  2015 avr32-gcc-4.4.7
-rwxr-xr-x 1 1782 1007   16821 Aug 20  2015 avr32-gccbug
-rwxr-xr-x 1 1782 1007  715736 Aug 20  2015 avr32-gcov
-rwxr-xr-x 1 1782 1007 1247320 Aug 20  2015 avr32-gprof
-rwxr-xr-x 4 1782 1007 2484664 Aug 20  2015 avr32-ld
-rwxr-xr-x 4 1782 1007 2484664 Aug 20  2015 avr32-ld.bfd
-rwxr-xr-x 2 1782 1007 1205816 Aug 20  2015 avr32-nm
-rwxr-xr-x 2 1782 1007 1345624 Aug 20  2015 avr32-objcopy
-rwxr-xr-x 2 1782 1007 1593944 Aug 20  2015 avr32-objdump
-rwxr-xr-x 2 1782 1007 1216056 Aug 20  2015 avr32-ranlib
-rwxr-xr-x 1 1782 1007 1006936 Aug 20  2015 avr32-readelf
-rwxr-xr-x 1 1782 1007 1193176 Aug 20  2015 avr32-size
-rwxr-xr-x 1 1782 1007 1192888 Aug 20  2015 avr32-strings
-rwxr-xr-x 2 1782 1007 1345656 Aug 20  2015 avr32-strip
total 28708
drwxrwxr-x 2 1004 1004    4096 Mar 26  2014 .
drwxrwxr-x 9 1004 1004    4096 Mar 26  2014 ..
-rwxr-xr-x 1 1004 1004  613708 Mar 25  2014 bfin-bsdl2jtag
-rwxr-xr-x 1 1004 1004  523100 Mar 25  2014 bfin-elf-addr2line
-rwxr-xr-x 2 1004 1004  547432 Mar 25  2014 bfin-elf-ar
-rwxr-xr-x 2 1004 1004  815536 Mar 25  2014 bfin-elf-as
-rwxr-xr-x 4 1004 1004  199100 Mar 25  2014 bfin-elf-c++
-rwxr-xr-x 4 1004 1004  199100 Mar 25  2014 bfin-elf-c++-4.3.5
-rwxr-xr-x 1 1004 1004  524456 Mar 25  2014 bfin-elf-c++filt
-rwxr-xr-x 1 1004 1004  198012 Mar 25  2014 bfin-elf-cpp
-rwxr-xr-x 1 1004 1004  528316 Mar 25  2014 bfin-elf-elf2flt
-rwxr-xr-x 1 1004 1004   20416 Mar 25  2014 bfin-elf-elfedit
-rwxr-xr-x 1 1004 1004   67996 Mar 25  2014 bfin-elf-flthdr
-rwxr-xr-x 4 1004 1004  199100 Mar 25  2014 bfin-elf-g++
-rwxr-xr-x 4 1004 1004  199100 Mar 25  2014 bfin-elf-g++-4.3.5
-rwxr-xr-x 2 1004 1004  196604 Mar 25  2014 bfin-elf-gcc
-rwxr-xr-x 2 1004 1004  196604 Mar 25  2014 bfin-elf-gcc-4.3.5
-rwxr-xr-x 1 1004 1004   16243 Mar 25  2014 bfin-elf-gccbug
-rwxr-xr-x 1 1004 1004   24272 Mar 25  2014 bfin-elf-gcov
-rwxr-xr-x 1 1004 1004 4907384 Mar 25  2014 bfin-elf-gdb
-rwxr-xr-x 1 1004 1004 4907384 Mar 25  2014 bfin-elf-gdbtui
-rwxr-xr-x 1 1004 1004 4907384 Mar 25  2014 bfin-elf-insight
-rwxr-xr-x 1 1004 1004   26356 Mar 25  2014 bfin-elf-ld
-rwxr-xr-x 4 1004 1004  935808 Mar 25  2014 bfin-elf-ld.bfd
-rwxr-xr-x 4 1004 1004  935808 Mar 25  2014 bfin-elf-ld.real
-rwxr-xr-x 2 1004 1004   89480 Mar 25  2014 bfin-elf-ldr
-rwxr-xr-x 2 1004 1004  533276 Mar 25  2014 bfin-elf-nm
-rwxr-xr-x 2 1004 1004  678644 Mar 25  2014 bfin-elf-objcopy
-rwxr-xr-x 2 1004 1004  801316 Mar 25  2014 bfin-elf-objdump
-rwxr-xr-x 2 1004 1004  547400 Mar 25  2014 bfin-elf-ranlib
-rwxr-xr-x 1 1004 1004  329540 Mar 25  2014 bfin-elf-readelf
-rwxr-xr-x 1 1004 1004 1460636 Mar 25  2014 bfin-elf-run
-rwxr-xr-x 1 1004 1004  524048 Mar 25  2014 bfin-elf-size
-rwxr-xr-x 1 1004 1004  523356 Mar 25  2014 bfin-elf-strings
-rwxr-xr-x 2 1004 1004  678644 Mar 25  2014 bfin-elf-strip
-rwxr-xr-x 1 1004 1004  767784 Mar 25  2014 bfin-gdbproxy
-rwxr-xr-x 1 1004 1004  617132 Mar 25  2014 bfin-jtag
-rwxr-xr-x 2 1004 1004   89480 Mar 25  2014 bfin-ldr

## Custom scripts / local bin
total 8
drwxr-xr-x 1 root root 4096 Jan 13  2026 .
drwxr-xr-x 1 root root 4096 Oct 13  2025 ..

## Entrypoint / Cmd
entrypoint grep failed
        "Config": {
            "Env": [
                "PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
                "DEBIAN_FRONTEND=noninteractive"
            ],
            "Cmd": [
                "/bin/bash"
            ],
            "WorkingDir": "/root",
            "Labels": {
                "org.opencontainers.image.ref.name": "ubuntu",

## Image history
IMAGE                                                                     CREATED         CREATED BY                                                                                                                                                                                                                                                                                                                                                                                                                             SIZE      COMMENT
sha256:059b369b464d8009364af217e61aee4b24a2b6201092f44ca17715808559f46c   11 months ago   WORKDIR /root                                                                                                                                                                                                                                                                                                                                                                                                                          4.1kB     buildkit.dockerfile.v0
<missing>                                                                 11 months ago   RUN /bin/sh -c apt install -y luarocks;     luarocks install luafilesystem;     luarocks install lpack;     luarocks install md5 # buildkit                                                                                                                                                                                                                                                                                            31.2MB    buildkit.dockerfile.v0
<missing>                                                                 11 months ago   RUN /bin/sh -c echo 'export LC_ALL=C' >> ~/.bashrc # buildkit                                                                                                                                                                                                                                                                                                                                                                          12.3kB    buildkit.dockerfile.v0
<missing>                                                                 11 months ago   RUN /bin/sh -c echo 'export PATH=$PATH:/opt/uClinux/bfin-elf/bin' >> ~/.bashrc # buildkit                                                                                                                                                                                                                                                                                                                                              12.3kB    buildkit.dockerfile.v0
<missing>                                                                 11 months ago   RUN /bin/sh -c echo 'export PATH=$PATH:~/avr32-toolchain-linux/bin' >> ~/.bashrc # buildkit                                                                                                                                                                                                                                                                                                                                            12.3kB    buildkit.dockerfile.v0
<missing>                                                                 11 months ago   RUN /bin/sh -c wget https://downloads.sourceforge.net/project/adi-toolchain/2014R1/2014R1-RC2/i386/blackfin-toolchain-elf-gcc-4.3-2014R1-RC2.i386.tar.bz2 &&     tar -xjvf blackfin-toolchain-elf-gcc-4.3-2014R1-RC2.i386.tar.bz2 # buildkit                                                                                                                                                                                           297MB     buildkit.dockerfile.v0
<missing>                                                                 11 months ago   WORKDIR /                                                                                                                                                                                                                                                                                                                                                                                                                              0B        buildkit.dockerfile.v0
<missing>                                                                 11 months ago   RUN /bin/sh -c wget --header="Accept: text/html" --user-agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10.8; rv:21.0) Gecko/20100101 Firefox/21.0" https://github.com/samdoshi/avr32-toolchain-linux/raw/refs/heads/master/avr32-headers-6.2.0.742.zip &&     unzip avr32-headers-6.2.0.742.zip &&     cp avr32/ ~/avr32-toolchain-linux/avr32/include -R # buildkit                                                                    61.7MB    buildkit.dockerfile.v0
<missing>                                                                 11 months ago   RUN /bin/sh -c wget --header="Accept: text/html" --user-agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10.8; rv:21.0) Gecko/20100101 Firefox/21.0" https://github.com/samdoshi/avr32-toolchain-linux/raw/refs/heads/master/avr32-gnu-toolchain-3.4.3.820-linux.any.x86_64.tar.gz &&     tar -xzf avr32-gnu-toolchain-3.4.3.820-linux.any.x86_64.tar.gz &&     mv avr32-gnu-toolchain-linux_x86_64/ ~/avr32-toolchain-linux # buildkit   120MB     buildkit.dockerfile.v0
<missing>                                                                 11 months ago   WORKDIR /opt                                                                                                                                                                                                                                                                                                                                                                                                                           4.1kB     buildkit.dockerfile.v0
<missing>                                                                 11 months ago   RUN /bin/sh -c ln -s /usr/bin/fdfind /usr/bin/fd # buildkit                                                                                                                                                                                                                                                                                                                                                                            12.3kB    buildkit.dockerfile.v0
<missing>                                                                 11 months ago   RUN /bin/sh -c apt update -y;     apt install -y gcc build-essential gcc-multilib lib32z1     unzip udisks2 git wget ripgrep fd-find # buildkit                                                                                                                                                                                                                                                                                        688MB     buildkit.dockerfile.v0
<missing>                                                                 11 months ago   ENV DEBIAN_FRONTEND=noninteractive                                                                                                                                                                                                                                                                                                                                                                                                     0B        buildkit.dockerfile.v0
<missing>                                                                 14 months ago   /bin/sh -c #(nop)  CMD ["/bin/bash"]                                                                                                                                                                                                                                                                                                                                                                                                   0B        
<missing>                                                                 14 months ago   /bin/sh -c #(nop) ADD file:ddf1aa62235de6657123492b19d27d937c25668011b5ebf923a3f019200f8540 in /                                                                                                                                                                                                                                                                                                                                       87.6MB    
<missing>                                                                 14 months ago   /bin/sh -c #(nop)  LABEL org.opencontainers.image.version=24.04                                                                                                                                                                                                                                                                                                                                                                        0B        
<missing>                                                                 14 months ago   /bin/sh -c #(nop)  LABEL org.opencontainers.image.ref.name=ubuntu                                                                                                                                                                                                                                                                                                                                                                      0B        
<missing>                                                                 14 months ago   /bin/sh -c #(nop)  ARG LAUNCHPAD_BUILD_ARCH                                                                                                                                                                                                                                                                                                                                                                                            0B        
<missing>                                                                 14 months ago   /bin/sh -c #(nop)  ARG RELEASE                                                                                                                                                                                                                                                                                                                                                                                                         0B        
