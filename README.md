![SonicDE on Enterprise Linux](./docs/img/screenshot.jpg)

# SonicDE for Enterprise Linux 10 and Fedora

This third-party repository provides [SonicDE](https://sonicde.org) source and binary packages for [Enterprise Linux](https://www.redhat.com/en/technologies/linux-platforms/enterprise-linux)-based distributions and [Fedora](https://fedoraproject.org). SonicDE, or the Sonic Desktop Environment, aims to preserve and improve the X11-specific aspects of KDE. You can learn more about SonicDE at [sonicde.org](https://sonicde.org/).

The packages in this repository are known to work with [AlmaLinux](https://almalinux.org/), [Fedora](https://fedoraproject.org), and [Red Hat Enterprise Linux (RHEL)](https://www.redhat.com/en/technologies/linux-platforms/enterprise-linux). They should also work with [Oracle Linux](https://www.oracle.com/linux) and [Rocky Linux](https://rockylinux.org).

Starting with version 6.8.0, SonicDE is a full fork of KDE Plasma 6 and is independent of the KDE Plasma packages provided by your distribution. Please note that the SonicDE packages replace their KDE counterparts, as both currently cannot be installed at the same time.

## Installing SonicDE Manually

### Before You Install

**Choosing an X11 Display Server**

SonicDE needs an X11 display server to run. Unfortunately, the official EL10 repositories do not provide one. We recommend installing the third-party packages for XLibre by following the instructions on the [XLibre for Fedora and EL GitHub page](https://github.com/xlibre-fedora-el/rpmspecs). On Fedora, you can also use the X.Org Server provided by the package `xorg-x11-server-Xorg`.

> [!warning]
> Beware that SonicDE has removed the Wayland parts, so the Wayland session may not work after installing it. You may no longer be able to start KDE Wayland. Proceed at your own risk.

> [!note]
> On EL10, EPEL is required for some build-time and runtime dependencies. The per-platform instructions below enable it for you (`epel-release`). Installing the whole "KDE Plasma Workspaces" group first is no longer necessary.

### Installing SonicDE

The `sonic-desktop` metapackage installs everything needed for a complete SonicDE desktop, including the desktop environment, window manager, login manager, and basic applications.

Enable the repository for your platform and run the corresponding commands below.

#### Fedora

```shell
sudo dnf copr enable @SonicDE/SonicDE
sudo dnf install --allowerasing sonic-desktop
sudo dnf upgrade --allowerasing
sudo systemctl enable --force soniclogin.service
```

#### RHEL 10 and binary-compatible clones (AlmaLinux x86_64, Rocky, Oracle)

On RHEL itself, EPEL additionally requires the CodeReady Builder repository:

```shell
sudo subscription-manager repos --enable codeready-builder-for-rhel-10-$(arch)-rpms
```

On the RHEL clones, enable the equivalent CRB repository:

```shell
sudo dnf config-manager --set-enabled crb
```

Then continue with the installation:

```shell
sudo dnf install -y epel-release dnf-plugins-core
sudo dnf copr enable @SonicDE/SonicDE rhel+epel-10-x86_64
sudo dnf install --allowerasing sonic-desktop
sudo dnf upgrade --allowerasing
sudo systemctl enable --force soniclogin.service
```

#### CentOS Stream 10

```shell
sudo dnf install -y epel-release dnf-plugins-core
sudo dnf copr enable @SonicDE/SonicDE
sudo dnf install --allowerasing sonic-desktop
sudo dnf upgrade --allowerasing
sudo systemctl enable --force soniclogin.service
```

#### AlmaLinux 10 on x86_64_v2-capable CPUs

The AlmaLinux x86_64_v2 packages use a separate repository, so the standard `dnf copr enable` command won't work. Add the repository manually instead:

```shell
sudo dnf install -y epel-release

sudo tee /etc/yum.repos.d/copr-sonicde.repo <<'EOF'
[copr-sonicde]
name=Copr repo for SonicDE owned by @SonicDE
baseurl=https://download.copr.fedorainfracloud.org/results/@SonicDE/SonicDE/alma+epel-10-x86_64_v2/
type=rpm-md
skip_if_unavailable=True
gpgcheck=1
gpgkey=https://download.copr.fedorainfracloud.org/results/@SonicDE/SonicDE/pubkey.gpg
repo_gpgcheck=0
enabled=1
enabled_metadata=1
EOF

sudo dnf install --allowerasing sonic-desktop
sudo dnf upgrade --allowerasing
sudo systemctl enable --force soniclogin.service
```

### Supported Architectures

Builds are published for `aarch64` and `ppc64le` on Fedora, CentOS Stream and RHEL/clones — only the AlmaLinux variant is x86_64-only. On Fedora and CentOS, `sudo dnf copr enable @SonicDE/SonicDE` detects your architecture automatically. On EL10, pass the chroot matching your platform and architecture, e.g. `sudo dnf copr enable @SonicDE/SonicDE rhel+epel-10-aarch64` or `rhel+epel-10-ppc64le`.

Note that on ppc64le there is no Qt WebEngine (an upstream V8 porting gap — Fedora does not ship it either), so WebEngine-based applications are unavailable on that architecture.

### Choosing a Display Manager

The `sonic-login-manager` display manager is installed by the metapackage. The following command switches to it:

```shell
sudo systemctl enable --force soniclogin.service
```

Alternatively, you can keep [SDDM](https://en.wikipedia.org/wiki/Simple_Desktop_Display_Manager), optionally with the Sonic Silver theme from `silver-sddm`:

```shell
sudo dnf install sddm silver-sddm
sudo systemctl enable --force sddm.service
```

### Rebooting Your System

Now reboot your system. Log in with your credentials, start the program System Settings and verify that you're running SonicDE on the "About this System" page. You do? Congratulations!

If your system only shows a blinking cursor after the reboot, switch to a [text console](https://wiki.archlinux.org/title/Linux_console) via, e.g., Ctrl+Alt+F3, log in as your regular user and enter the following commands:

```shell
sudo dnf reinstall sddm
sudo systemctl restart sddm
```

## Building the Packages

Every package lives in its own directory named after the package and contains a single spec file. Sources are the release tags of the [SonicDE repositories](https://github.com/Sonic-DE/) — never `download.kde.org` and never the `v`-prefixed tags inherited from KDE.

`build-order.txt` lists the packages in dependency tiers computed from the `BuildRequires` of every spec by `ci/generate-build-order.py`. Packages within a tier are independent; each tier needs the previous ones.

```shell
# Parse every spec and check it against build-order.txt
ci/parse-specs.sh

# Build one tier in mock, for EL10 and for Fedora
ci/build-tier.sh tier1 alma+epel-10-x86_64
ci/build-tier.sh tier1 fedora-43-x86_64

# Submit builds to Copr, tier by tier
./copr-build.sh all
```

`sonic-rpm-macros` provides the `%_kf6_*` paths and the `%cmake_kf6` macro family. It replaces `kf6-rpm-macros`, so it must be built and installed first — it is in the first tier for that reason. Directory ownership still comes from the distribution's `kf6-filesystem`, which contains no KDE code.

## Getting in Contact

Please report any enhancement requests or issues with this repository at [Issues · sonicde-fedora-el/rpmspecs](https://github.com/sonicde-fedora-el/rpmspecs/issues). In case you need help, want to report success or talk about other aspects, please also check the official SonicDE channels.

<img src="./docs/icons/bluesky.svg">&nbsp;[Bluesky](https://bsky.app/profile/sonicdesktop.bsky.social)&nbsp; <img src="./docs/icons/discord.svg">&nbsp;[Discord](https://discord.gg/cNZMQ62u5S) &nbsp; <img src="./docs/icons/mastodon.svg">&nbsp;[Mastodon](https://mastodon.social/@sonicdesktop) &nbsp; <img src="./docs/icons/matrix.svg">&nbsp;[Matrix](https://matrix.to/#/#sonicdesktop:matrix.org) &nbsp; <img src="./docs/icons/oftc.svg">&nbsp;[OFTC IRC](https://webchat.oftc.net/?channels=sonicde%2Csonicde-devel%2Csonicde-dist&uio=MT11bmRlZmluZWQb1) &nbsp; <img src="./docs/icons/telegram.svg">&nbsp;[Telegram](https://t.me/sonic_de) &nbsp; <img src="./docs/icons/x.svg">&nbsp;[X (Twitter)](https://x.com/SonicDesktop)
