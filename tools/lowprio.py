"""Builds leave the PC to the game: below-normal priority for this process and all it starts (Windows hands it on to
children), and a couple of threads left free. A build while playing took every core and held the game up (2026-11-23)."""
import os, sys

def lower():
    if sys.platform != 'win32': return
    import ctypes
    k = ctypes.WinDLL('kernel32')
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    k.SetPriorityClass(k.GetCurrentProcess(), 0x4000)          # BELOW_NORMAL_PRIORITY_CLASS

def jobs():
    """how many workers, all told: XIHDUI_JOBS, else every thread but two"""
    return int(os.environ.get('XIHDUI_JOBS', '0')) or max(1, (os.cpu_count() or 1) - 2)
