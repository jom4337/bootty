# BooTTY Linux package builder: Debian 13 (glibc 2.41, GTK 4.18,
# libadwaita 1.7). Packages from this image work on Debian 13, Ubuntu
# 26.04 and newer. See dist/linux/build-in-docker.sh.
ARG DEBIAN_VERSION=13
FROM docker.io/library/debian:${DEBIAN_VERSION}

RUN DEBIAN_FRONTEND=noninteractive apt-get -qq update && \
    apt-get -qq -y --no-install-recommends install \
    build-essential \
    ca-certificates \
    curl \
    dpkg-dev \
    file \
    gettext \
    gir1.2-adw-1 \
    gir1.2-gtk-4.0 \
    git \
    libadwaita-1-dev \
    libbz2-dev \
    libgdk-pixbuf2.0-bin \
    libglib2.0-bin \
    libgtk-4-dev \
    libgtk4-layer-shell-dev \
    libonig-dev \
    librsvg2-common \
    libxml2-utils \
    pandoc \
    python3 \
    python3-gi \
    xz-utils && \
    rm -rf /var/lib/apt/lists/*

# Zig (the version in build.zig.zon).
ARG ZIG_VERSION=0.17.0
RUN curl -fsSL "https://ziglang.org/download/${ZIG_VERSION}/zig-x86_64-linux-${ZIG_VERSION}.tar.xz" \
        -o /tmp/zig.tar.xz && \
    tar -xf /tmp/zig.tar.xz -C /opt && \
    rm /tmp/zig.tar.xz && \
    ln -s "/opt/zig-x86_64-linux-${ZIG_VERSION}/zig" /usr/local/bin/zig

# blueprint-compiler 0.20 (Debian 13 has an older version). It runs from
# its source folder, so set the version and the module path.
ARG BLUEPRINT_VERSION=0.20.0
RUN git clone -q --depth 1 --branch "v${BLUEPRINT_VERSION}" \
        https://gitlab.gnome.org/GNOME/blueprint-compiler.git /opt/blueprint-compiler && \
    sed -i \
        -e "s|^version = \"@VERSION@\"|version = \"${BLUEPRINT_VERSION}\"|" \
        -e "s|^module_path = r\"@MODULE_PATH@\"|module_path = r\"/opt/blueprint-compiler\"|" \
        /opt/blueprint-compiler/blueprint-compiler.py && \
    printf '#!/bin/sh\nexec python3 -I /opt/blueprint-compiler/blueprint-compiler.py "$@"\n' \
        >/usr/local/bin/blueprint-compiler && \
    chmod 755 /usr/local/bin/blueprint-compiler && \
    blueprint-compiler --version
