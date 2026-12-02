# SonicDE compat build of poppler for okular's PDF generator.
# EL10 ships poppler 24.02 but okular 26.x requires >= 24.08
# (find_package(Poppler "24.08.0") in upstream CMakeLists).
# This private-prefix build installs libpoppler + poppler-qt6 under
# /usr/lib64/okular-poppler — never on ldpath, reached only through the
# okular generator's RUNPATH — so the distribution's poppler stays
# untouched for cups-filters, LibreOffice and every other consumer.
# EL10-only: on Fedora the distribution's poppler is new enough.
%global popprefix %{_libdir}/okular-poppler
%global sonicde_qt6_version 6.11.3

Name:           okular-poppler
Version:        26.08.0
Release:        1%{?dist}.sonicde1
Summary:        Private poppler build for SonicDE Okular (PDF support)
License:        GPLv2 or GPLv3
URL:            https://poppler.freedesktop.org/
Source0:        https://poppler.freedesktop.org/poppler-%{version}.tar.xz

BuildRequires:  cmake
BuildRequires:  gcc-c++
BuildRequires:  ninja-build
BuildRequires:  qt6-qtbase-devel >= %{sonicde_qt6_version}
BuildRequires:  fontconfig-devel
BuildRequires:  freetype-devel
BuildRequires:  libjpeg-turbo-devel
BuildRequires:  libpng-devel
BuildRequires:  libtiff-devel
BuildRequires:  openjpeg2-devel
BuildRequires:  lcms2-devel
BuildRequires:  nss-devel
BuildRequires:  gpgmepp-devel
BuildRequires:  libcurl-devel
BuildRequires:  zlib-devel

%description
Private poppler 26.x build with only the Qt6 binding enabled, installed
into %{popprefix} so okular's poppler generator can link against a poppler
new enough for okular 26.x without replacing the distribution's poppler.

%package devel
Summary:        Development files for %{name}
Requires:       %{name}%{?_isa} = %{version}-%{release}
%description devel
%{summary}.

%prep
%autosetup -p1 -n poppler-%{version}

%build
%cmake -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX=%{popprefix} \
  -DCMAKE_INSTALL_LIBDIR=lib64 \
  -DCMAKE_INSTALL_RPATH=%{popprefix}/lib64 \
  -DCMAKE_SKIP_INSTALL_RPATH=OFF \
  -DENABLE_QT6=ON \
  -DENABLE_QT5=OFF \
  -DENABLE_GLIB=OFF \
  -DENABLE_CPP=OFF \
  -DENABLE_UTILS=OFF \
  -DENABLE_GTK_DOC=OFF \
  -DENABLE_GPGME=ON \
  -DENABLE_NSS3=ON \
  -DENABLE_CMS=lcms2 \
  -DENABLE_DCTDECODER=libjpeg \
  -DENABLE_LIBOPENJPEG=openjpeg2 \
  -DENABLE_LIBCURL=ON \
  -DENABLE_LIBTIFF=ON \
  -DENABLE_ZLIB=ON \
  -DENABLE_SPLASH=ON \
  -DENABLE_BOOST=OFF \
  -DFONT_CONFIGURATION=fontconfig \
  -DBUILD_GTK_TESTS=OFF \
  -DBUILD_QT5_TESTS=OFF \
  -DBUILD_QT6_TESTS=OFF \
  -DBUILD_CPP_TESTS=OFF \
  -DBUILD_MANUAL_TESTS=OFF

%cmake_build

%install
%cmake_install

%files
%license COPYING*
%{popprefix}/lib64/libpoppler.so.*
%{popprefix}/lib64/libpoppler-qt6.so.*

%files devel
%{popprefix}/include/
%{popprefix}/lib64/*.so
%{popprefix}/lib64/pkgconfig/

%changelog
* Thu Nov 19 2026 Anders da Silva Rytter Hansen <andersrh@users.noreply.github.com> - 26.08.0-1
- New package: private poppler 26.08.0 build for okular's PDF generator on
  EL10, where the distribution's poppler 24.02 is below okular 26.x's
  upstream minimum (24.08). Installs to /usr/lib64/okular-poppler only.
