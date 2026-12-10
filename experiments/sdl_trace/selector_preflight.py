#!/usr/bin/env python3
"""Refuse unattended Dota observation when X11 has no usable screen extent.

Run before launching the game; this script never launches or changes anything.
Then freeze a private copy of video.txt before starting the collector.
"""
import ctypes as C
import ctypes.util
import json


def main():
    library = ctypes.util.find_library('X11')
    if not library:
        print(json.dumps({'preflight':'refused','reason':'libX11 unavailable'}))
        return 2
    x = C.CDLL(library)
    x.XOpenDisplay.argtypes, x.XOpenDisplay.restype = [C.c_char_p], C.c_void_p
    x.XDefaultScreen.argtypes, x.XDefaultScreen.restype = [C.c_void_p], C.c_int
    for name in ('XDisplayWidth', 'XDisplayHeight'):
        getattr(x,name).argtypes = [C.c_void_p,C.c_int]
        getattr(x,name).restype = C.c_int
    x.XCloseDisplay.argtypes = [C.c_void_p]
    display = x.XOpenDisplay(None)
    if not display:
        print(json.dumps({'preflight':'refused','reason':'X11 display unavailable'}))
        return 2
    try:
        screen = x.XDefaultScreen(display)
        size = [x.XDisplayWidth(display,screen),x.XDisplayHeight(display,screen)]
        usable = all(value > 0 for value in size)
        print(json.dumps({'preflight':'pass' if usable else 'refused',
                          'x11_screen_pixels':size, 'game_launched':False}))
        return 0 if usable else 2
    finally:
        x.XCloseDisplay(display)


if __name__ == '__main__':
    raise SystemExit(main())
