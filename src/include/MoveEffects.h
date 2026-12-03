#pragma once
#include "ChessBoard.h"
#include "BoardLayout.h"
#include "MovePatina.h"
#include <cmath>

// 只计算绘制位置，正式棋盘与鼠标命中坐标始终不变。
namespace MoveEffects {
struct Frame { int x, y; double progress; };
inline int DurationMs(const ChessMove& move) {
    const double dx = move.toX - move.fromX, dy = move.toY - move.fromY;
    const int duration = 180 + static_cast<int>(16 * std::sqrt(dx * dx + dy * dy));
    return duration > 320 ? 320 : duration;
}
inline Frame Sample(const ChessMove& move, double time) {
    const double t = time < 0 ? 0 : time > 1 ? 1 : time;
    // 两端速度、加速度均归零；棋心的逻辑轨迹不越过落点。
    const double progress = t * t * t * (10 + t * (-15 + 6 * t));
    return {BoardLayout::Position(move.fromX) + static_cast<int>(std::lround((move.toX - move.fromX) * BoardLayout::Spacing * progress)),
        BoardLayout::Position(move.fromY) + static_cast<int>(std::lround((move.toY - move.fromY) * BoardLayout::Spacing * progress)), progress};
}
inline void Draw(const ChessPiece& piece, const ChessMove& move, double time) {
    const auto frame = Sample(move, time);
    setlinestyle(PS_SOLID, 1);
    const double t = time < 0 ? 0 : time > 1 ? 1 : time;
    const double dx = move.toX-move.fromX, dy = move.toY-move.fromY;
    const double length = std::sqrt(dx*dx+dy*dy);
    if (length > 0 && t > 0 && t < 1) {
        const double nx = dx/length, ny = dy/length;
        const double lift = std::sin(3.14159265359*t);
        if (t < .66)
            MovePatina::ArcWash(BoardLayout::Position(move.fromX), BoardLayout::Position(move.fromY),
                26+3*t, .43*std::sin(3.14159265359*t/.66), -ny, nx, true);
        if (length > 1.5)
            MovePatina::ArcWash(frame.x-static_cast<int>(nx*7), frame.y-static_cast<int>(ny*7),
                27, .62*lift*lift, nx, ny, false);
        MovePatina::Stone(piece, frame.x, frame.y, false, static_cast<int>(std::lround((length>1.5 ? 4 : 2)*lift)));
    } else piece.Draw(frame.x, frame.y);
    setlinestyle(PS_SOLID, 1);
}
}
