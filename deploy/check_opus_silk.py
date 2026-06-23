#!/usr/bin/env python3
"""
检查当前 Linux 系统上的 libopus 是否支持 SILK 模式。

ESP32 小智固件发的 Opus 帧是 SILK 模式（CBR 16kHz 20ms 帧）；
如果系统 libopus 编译时没 --enable-silk，解码后会得到乱码 / 静音。

用法：
    python3 deploy/check_opus_silk.py

返回：
    0 = OK，libopus 支持 SILK
    1 = 警告，libopus 存在但不支持 SILK
    2 = 错误，libopus 找不到
"""
import ctypes
import ctypes.util
import sys


def main():
    print("=" * 60)
    print("Linux libopus SILK 模式检查")
    print("=" * 60)

    # 1) 找库
    so_paths = [
        ctypes.util.find_library('opus'),
        ctypes.util.find_library('libopus'),
        ctypes.util.find_library('libopus-0'),
        'libopus.so.0',
        'libopus.so',
    ]
    found = None
    for p in so_paths:
        if not p:
            continue
        if '/' not in p and not p.startswith('lib'):
            # ctypes.util.find_library 可能只返回 'opus' 短名
            continue
        try:
            ctypes.CDLL(p)
            found = p
            break
        except OSError:
            continue

    if not found:
        print("[错误] 未找到 libopus 系统库。")
        print("  Debian/Ubuntu:  sudo apt install libopus0 libopus-dev")
        print("  Arch:           sudo pacman -S opus")
        print("  自行编译 SILK:  ./configure --enable-silk --enable-intrinsics ...")
        return 2

    print(f"[找到] libopus: {found}")

    # 2) 加载库
    lib = ctypes.CDLL(found)

    # 3) 检查 SILK 相关符号是否存在
    silk_symbols = [
        'opus_decoder_create',     # 标准解码
        'opus_decode_native',      # 内部：可能含 SILK 路径
        'silk_Decode',             # SILK 解码（仅在 SILK 编译时有）
        'opus_decoder_ctl',        # CTL 入口
    ]
    has_silk = False
    for sym in silk_symbols:
        try:
            getattr(lib, sym)
            print(f"  符号 OK: {sym}")
            if 'silk' in sym.lower():
                has_silk = True
        except AttributeError:
            print(f"  符号缺失: {sym}")

    # 4) 简单功能测试：创建一个 SILK 模式的解码器
    # opus_decoder_create(sample_rate, channels, error)
    # sample_rate=16000, channels=1, mode=silk=1002
    OPUS_OPUS_MODE_SILK_ONLY = 1002
    opus_decoder_create = lib.opus_decoder_create
    opus_decoder_create.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_int)]
    opus_decoder_create.restype = ctypes.c_void_p

    err = ctypes.c_int(0)
    SILK_MODE = 1002  # OPUS_APPLICATION_VOIP 走 silk/hybrid；SILK_ONLY 强制 silk
    dec = opus_decoder_create(16000, 1, ctypes.byref(err))
    if err.value != 0 or not dec:
        print(f"[错误] opus_decoder_create 失败，err={err.value}")
        return 1

    # 5) 试解一个 1 字节空包（应该正常返回 0 字节 PCM 或负值，不应 crash）
    opus_decode = lib.opus_decode
    opus_decode.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int,
                            ctypes.c_char_p, ctypes.c_int, ctypes.c_int]
    opus_decode.restype = ctypes.c_int
    pcm = ctypes.create_string_buffer(960 * 2)
    n = opus_decode(dec, b'\x00', 1, pcm, 960, 0)
    print(f"  空包测试: 解码返回 {n} 字节 PCM（期望负值或 0）")
    if n < 0 and n != -4:  # -4 = OPUS_INVALID_PACKET，是正常的
        print(f"  [警告] 解码返回异常: {n}")

    # 6) 总结
    print()
    if has_silk:
        print("[OK] libopus 似乎支持 SILK；可以接收 ESP32 SILK 模式音频帧。")
        return 0
    else:
        print("[警告] 未直接看到 silk 符号，但 SILK 可能内联编译。")
        print("  实测：把 ESP32 真实音频送进桥，看 tmp/debug-*.wav 是否有可懂语音。")
        print("  乱码/静音 → 需自编译 libopus：")
        print("    cd /tmp && wget https://archive.mozilla.org/pub/opus/opus-1.4.tar.gz")
        print("    tar xf opus-1.4.tar.gz && cd opus-1.4")
        print("    ./configure --enable-silk --enable-intrinsics --prefix=/usr/local")
        print("    make -j4 && sudo make install && sudo ldconfig")
        return 1


if __name__ == '__main__':
    sys.exit(main())
