#pragma once
#include "ChessBoard.h"
#include <array>
#include <cmath>
#include <algorithm>

// 棋风统计特征，不参与规则裁决。攻击/保护按几何伪攻击计，不把牵制等同合法吃子。
namespace StyleContext {
using Grid = std::array<int, 90>;
constexpr size_t Count = 20;
inline int Value(int piece) {
    static const int values[] = {0, 2, 2, 4, 9, 5, 1};
    return piece < 0 ? 0 : values[piece % 7];
}
inline int Screens(const Grid& g, int from, int to) {
    const int x = from % 9, y = from / 9, tx = to % 9, ty = to / 9;
    if (x != tx && y != ty) return -1;
    const int step = x == tx ? (ty > y ? 9 : -9) : (tx > x ? 1 : -1);
    int count = 0;
    for (int i = from + step; i != to; i += step) count += g[i] >= 0;
    return count;
}
inline bool Attacks(const Grid& g, int from, int to) {
    if (from == to || g[from] < 0) return false;
    const int x = from % 9, y = from / 9, tx = to % 9, ty = to / 9;
    const int dx = std::abs(tx-x), dy = std::abs(ty-y), kind = g[from] % 7;
    const bool red = g[from] < 7;
    switch (kind) {
    case 0:
        if (x == tx && g[to] >= 0 && g[to] % 7 == 0 && (g[to] < 7) != red && Screens(g, from, to) == 0) return true;
        return dx + dy == 1 && tx >= 3 && tx <= 5 && (red ? ty >= 7 : ty <= 2);
    case 1: return dx == 1 && dy == 1 && tx >= 3 && tx <= 5 && (red ? ty >= 7 : ty <= 2);
    case 2: return dx == 2 && dy == 2 && (red ? ty >= 5 : ty <= 4) && g[((y+ty)/2)*9+(x+tx)/2] < 0;
    case 3:
        if (dx == 2 && dy == 1) return g[y*9+(x+tx)/2] < 0;
        if (dx == 1 && dy == 2) return g[((y+ty)/2)*9+x] < 0;
        return false;
    case 4: return Screens(g, from, to) == 0;
    case 5: return Screens(g, from, to) == 1;
    case 6: return (dx == 0 && ty-y == (red ? -1 : 1)) || (dy == 0 && dx == 1 && (red ? y <= 4 : y >= 5));
    }
    return false;
}
inline int Attackers(const Grid& g, int to, bool red) {
    int count = 0;
    for (int from = 0; from < 90; ++from)
        if (g[from] >= 0 && (g[from] < 7) == red && Attacks(g, from, to)) ++count;
    return count;
}
inline std::array<double, Count> Extract(const ChessBoard& board, const ChessMove& move) {
    Grid before;
    for (int i = 0; i < 90; ++i) {
        const auto* piece = board.GetPiece(i % 9, i / 9);
        before[i] = piece ? static_cast<int>(piece->GetType()) : -1;
    }
    std::array<double, Count> v{};
    const int from = move.fromY*9+move.fromX, to = move.toY*9+move.toX;
    if (before[from] < 0) return v;
    const bool red = before[from] < 7;
    Grid after = before;
    after[to] = after[from]; after[from] = -1;
    v[0] = Attackers(before, from, !red) / 8.0;
    v[1] = Attackers(after, to, !red) / 8.0;
    v[2] = Attackers(after, to, red) / 8.0;
    double ownHangingBefore = 0, ownHangingAfter = 0, enemyHanging = 0;
    int enemyKing = -1, ownKing = -1, material = 0;
    for (int i = 0; i < 90; ++i) {
        if (before[i] >= 0 && (before[i] < 7) == red && Attackers(before, i, !red) && !Attackers(before, i, red))
            ownHangingBefore += Value(before[i]);
        if (after[i] < 0) continue;
        const bool own = (after[i] < 7) == red;
        if (after[i] % 7 == 0) { if (own) ownKing = i; else enemyKing = i; }
        if (after[i] % 7 != 0 && after[i] % 7 != 6) material += Value(after[i]);
        const bool pieceRed = after[i] < 7;
        if (Attackers(after, i, !pieceRed) && !Attackers(after, i, pieceRed)) {
            if (own) ownHangingAfter += Value(after[i]); else enemyHanging += Value(after[i]);
        }
    }
    v[3] = ownHangingBefore / 50; v[4] = ownHangingAfter / 50; v[5] = enemyHanging / 50;
    int controls = 0, activity = 0, kingPressure = 0, kingDefence = 0;
    for (int i = 0; i < 90; ++i) {
        const int attacks = Attackers(after, i, red);
        controls += attacks > 0;
        if ((after[i] < 0 || (after[i] < 7) != red) && Attacks(after, to, i)) ++activity;
        if (enemyKing >= 0 && std::abs(i%9-enemyKing%9) <= 1 && std::abs(i/9-enemyKing/9) <= 1) {
            kingPressure += attacks > 0;
            kingDefence += Attackers(after, i, !red) > 0;
        }
    }
    v[6] = controls / 90.0; v[7] = activity / 30.0;
    v[8] = enemyKing >= 0 && Attackers(after, enemyKing, red) > 0;
    v[9] = ownKing >= 0 && Attackers(after, ownKing, !red) > 0;
    v[10] = enemyKing >= 0 ? 1.0 - (std::abs(to%9-enemyKing%9)+std::abs(to/9-enemyKing/9))/17.0 : 0;
    v[11] = Value(before[to]) / 10.0; v[12] = Value(before[from]) / 10.0;
    v[13] = before[to] >= 0 && Value(before[to]) >= Value(before[from]);
    v[14] = material / 100.0; v[15] = before[to] >= 0 ? v[14] : 0;
    v[16] = (1.0 - std::abs(move.toX-4)/4.0) * v[14];
    v[17] = kingPressure / 9.0; v[18] = kingDefence / 9.0;
    bool open = true;
    for (int y = 0; y < 10; ++y) if (y != move.toY && after[y*9+move.toX] >= 0) open = false;
    v[19] = after[to] % 7 == 4 && open;
    return v;
}
}
