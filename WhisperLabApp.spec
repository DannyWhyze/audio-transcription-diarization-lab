# -*- mode: python ; coding: utf-8 -*-
import os
import sys
from PyInstaller.utils.hooks import collect_all, copy_metadata

block_cipher = None

# Collect all resources and metadata for packages that have assets or hidden dependencies
datas = []
binaries = []
hiddenimports = [
    'soundcard',
    'soundfile',
    'librosa',
    'numpy',
    'torch',
    'torchaudio',
    'transformers',
    'pyannote.audio',
    'ctypes',
    'winsound',
    'psutil',
    'transformers.pipelines',
    'transformers.models.whisper'
]

# Copy essential package metadata
for pkg in ['transformers', 'torch', 'torchaudio', 'huggingface_hub', 'tqdm', 'regex', 'requests', 'packaging', 'filelock', 'pyannote.audio', 'pyannote.core', 'pyannote.pipeline']:
    try:
        datas.extend(copy_metadata(pkg))
    except Exception:
        pass

# Pyannote.audio assets/binaries/datas (includes telemetry/config.yaml)
pa_datas, pa_binaries, pa_hidden = collect_all('pyannote.audio')
datas.extend(pa_datas)
binaries.extend(pa_binaries)
hiddenimports.extend(pa_hidden)

# Transformers assets/binaries
tf_datas, tf_binaries, tf_hidden = collect_all('transformers')
datas.extend(tf_datas)
binaries.extend(tf_binaries)
hiddenimports.extend(tf_hidden)

# SoundCard assets/binaries
sc_datas, sc_binaries, sc_hidden = collect_all('soundcard')
datas.extend(sc_datas)
binaries.extend(sc_binaries)
hiddenimports.extend(sc_hidden)

# PySide6 (Qt): official PyInstaller hooks collect Qt plugins automatically.
# Keep the executable lean by excluding unused Qt subsystems (QtWebEngine,
# Qt3D and QtQuick pull in QtNetwork and hundreds of megabytes of plugins).
hiddenimports.extend(['PySide6.QtCore', 'PySide6.QtGui', 'PySide6.QtWidgets'])
excludes = [
    'PySide6.QtWebEngineCore',
    'PySide6.QtWebEngineWidgets',
    'PySide6.QtWebEngineQuick',
    'PySide6.QtQuick',
    'PySide6.QtQml',
    'PySide6.QtMultimedia',
    'PySide6.QtMultimediaWidgets',
    'PySide6.QtPdf',
    'PySide6.QtPdfWidgets',
    'PySide6.Qt3DCore',
    'PySide6.Qt3DRender',
    'PySide6.Qt3DInput',
    'PySide6.Qt3DLogic',
    'PySide6.Qt3DAnimation',
    'PySide6.Qt3DExtras',
    'PySide6.QtSql',
    'PySide6.QtBluetooth',
    'PySide6.QtNfc',
    'PySide6.QtSerialPort',
    'PySide6.QtWebSockets',
    'PySide6.QtWebChannel',
    'PySide6.QtPositioning',
    'PySide6.QtLocation',
    'PySide6.QtSensors',
    'PySide6.QtGamepad',
    'PySide6.QtCharts',
    'PySide6.QtDataVisualization',
    'PySide6.QtVirtualKeyboard',
    'PySide6.QtRemoteObjects',
    'PySide6.QtScxml',
    'PySide6.QtStateMachine',
    'PySide6.QtTextToSpeech',
    'PySide6.QtUiTools',
    'PySide6.QtDesigner',
    'PySide6.QtNetwork',
    'PySide6.QtXmlPatterns',
    'PySide6.QtTest',
]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=['scripts/pyi_rth_transformers_fix.py'],
    excludes=excludes,
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

splash = Splash(
    'assets/splash.png',
    binaries=a.binaries,
    datas=a.datas,
    text_pos=None,
    text_size=10,
    always_on_top=True,
)

exe = EXE(
    pyz,
    a.scripts,
    splash,
    splash.binaries,
    [],
    exclude_binaries=True,
    name='WhisperLabApp',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='WhisperLabApp',
    contents_directory='.',
)
