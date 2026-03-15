"""
PyInstaller hook for aubio.
aubio hat keinen offiziellen Hook – dieser sammelt alle C-Extension-Bibliotheken.
"""
from PyInstaller.utils.hooks import collect_dynamic_libs, collect_submodules

binaries = collect_dynamic_libs("aubio")
hiddenimports = collect_submodules("aubio")
