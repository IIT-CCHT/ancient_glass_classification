# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

datas = []
binaries = []
hiddenimports = ['pandas', 'openpyxl']
tmp_ret = collect_all('tkinterdnd2')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['glassprov1.1.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['torch','torchvision','torchaudio','tensorflow','keras','jax','jaxlib','cupy','cupyx','cupy_backends','cv2','botocore','boto3','llvmlite','numba','pyarrow','scipy','sklearn','imageio','imageio_ffmpeg','transformers','tokenizers','onnxruntime','grpc','pygame','h5py','IPython','jedi','librosa','soundfile','aiohttp','altair','fastapi','pydantic','pydantic_core','google','lxml','Cython','sympy','numexpr','bottleneck','tables','sqlalchemy','PyQt5','PyQt6','PySide2','PySide6','wx','notebook','jupyter','pytest','huggingface_hub','accelerate','safetensors','dask','bs4'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='glassprov1.1',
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
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='glassprov1.1',
)
