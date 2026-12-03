#pragma once
#include "ChessPiece.h"
#include <cmath>

namespace MovePatina {
// 棋心只在画面上提起；投影仍落在棋盘的轨迹上。
void Stone(const ChessPiece& piece, int x, int y, bool selected, int lift);

// 在当前双缓冲画布上轻染两段断弧，保留木纹，不分配全屏图像。
inline void ArcWash(int cx, int cy, double radius, double opacity, double axisX, double axisY, bool dark) {
    if (opacity <= 0) return;
    const int reach = static_cast<int>(std::ceil(radius + 2));
    auto pixels = GetImageBuffer(GetWorkingImage());
    const int stride = getwidth(), height = getheight();
    if (!pixels) return;
    GdiFlush();
    for (int y = -reach; y <= reach; ++y) {
        if (cy + y < 27 || cy + y >= 615 || cy + y >= height) continue;
        for (int x = -reach; x <= reach; ++x) {
            if (cx + x < 27 || cx + x >= 555 || cx + x >= stride) continue;
            const int r2 = x*x + y*y;
            if (r2 < (radius-1.7)*(radius-1.7) || r2 > (radius+1.7)*(radius+1.7)) continue;
            const double r = std::sqrt(static_cast<double>(r2));
            const double angular = (std::abs(x*axisX+y*axisY)/r - 0.48) / 0.52;
            if (angular <= 0) continue;
            const double alpha = opacity * angular * (1 - std::abs(r-radius)/1.7);
            DWORD& pixel = pixels[(cy+y)*stride+cx+x];
            const DWORD tone = dark ? 0x78512c : 0xffe5a8;
            DWORD out = pixel & 0xff000000;
            for (int shift : {0,8,16}) {
                const int a = (pixel>>shift)&255, b = (tone>>shift)&255;
                out |= static_cast<DWORD>(std::lround(a+(b-a)*alpha))<<shift;
            }
            pixel = out;
        }
    }
}
}
