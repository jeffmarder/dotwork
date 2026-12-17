# SPDX-FileCopyrightText: 2026 Jeff Marder
# SPDX-License-Identifier: GPL-3.0-or-later

{
  lib,
  python3Packages,
  qt6,
  kdePackages,
  qrencode,
  zxing-cpp,
  pkg-config,
  desktop-file-utils,
}:

let
  root = ../..;
in
python3Packages.buildPythonApplication {
  pname = "dotwork";
  version = (lib.importTOML (root + "/pyproject.toml")).project.version;
  pyproject = true;

  src = lib.fileset.toSource {
    inherit root;
    fileset = lib.fileset.unions [
      (root + "/pyproject.toml")
      (root + "/README.md")
      (root + "/LICENSE")
      (root + "/src")
      (root + "/tests")
      (root + "/data")
    ];
  };

  # The encoder asks the system's loader for libqrencode by name. Nothing in
  # the Nix store is on the loader's path, so give it the library's own path.
  postPatch = ''
    substituteInPlace src/dotwork/encoder.py \
      --replace-fail 'ctypes.util.find_library("qrencode")' \
                     '"${lib.getLib qrencode}/lib/libqrencode.so.4"'
  '';

  build-system = [ python3Packages.setuptools ];

  dependencies = [ python3Packages.pyside6 ];

  nativeBuildInputs = [ qt6.wrapQtAppsHook ];

  buildInputs = [
    qt6.qtbase
    qt6.qtdeclarative
    qt6.qtsvg
    qt6.qtwayland
    # The org.kde.desktop Qt Quick Controls style: native KDE buttons and menus.
    kdePackages.qqc2-desktop-style
  ];

  # The scan tests build a small ZXing reader with the C++ compiler and read
  # every shape back with it.
  nativeCheckInputs = [
    pkg-config
    desktop-file-utils
  ];
  checkInputs = [ zxing-cpp ];

  checkPhase = ''
    runHook preCheck
    export HOME=$TMPDIR QT_QPA_PLATFORM=offscreen
    # The installed command gets this from its wrapper; the tests need it to
    # read SVG logos.
    export QT_PLUGIN_PATH=${qt6.qtsvg}/${qt6.qtbase.qtPluginPrefix}''${QT_PLUGIN_PATH:+:$QT_PLUGIN_PATH}
    desktop-file-validate data/io.github.jeffmarder.Dotwork.desktop
    python -m unittest discover -s tests 2>&1 | tee $TMPDIR/tests.log
    # Without the reader the scan tests skip themselves; here that is a failure.
    if grep -q 'skipped' $TMPDIR/tests.log; then
      echo "some tests were skipped" >&2
      exit 1
    fi
    runHook postCheck
  '';

  postInstall = ''
    install -Dm644 README.md -t $out/share/doc/dotwork/
    install -Dm644 data/io.github.jeffmarder.Dotwork.desktop -t $out/share/applications/
    install -Dm644 data/io.github.jeffmarder.Dotwork.svg -t $out/share/icons/hicolor/scalable/apps/
  '';

  # Wrap the Python entry point once, with the Qt environment added.
  dontWrapQtApps = true;
  preFixup = ''
    makeWrapperArgs+=(
      "''${qtWrapperArgs[@]}"
      # Dotwork looks for the KDE style inside Qt's own QML folder, which is a
      # separate store path here, so name the style instead.
      --set-default QT_QUICK_CONTROLS_STYLE org.kde.desktop
    )
  '';

  meta = {
    description = "Design QR codes with your own shapes, colors and logo, and keep them in a library";
    homepage = "https://github.com/jeffmarder/dotwork";
    license = lib.licenses.gpl3Plus;
    mainProgram = "dotwork";
    platforms = lib.platforms.linux;
  };
}
