#pragma once
#include "ChessBoard.h"
#include <array>
#include <algorithm>
#include <cmath>
#include <fstream>
#include <string>
#include <windows.h>
#include "StyleContext.h"

// 28维着法偏好，仅影响根节点已通过搜索复核的候选抽样。
namespace StylePolicy {
constexpr size_t Count = 28;
constexpr size_t ExtendedCount = Count + StyleContext::Count;
struct Model { bool active = false; bool contextual = false; std::array<double, ExtendedCount> weights{}; };
inline std::array<double, Count> Features(const ChessBoard& board, const ChessMove& move) {
    std::array<double, Count> v{};
    const auto* piece = board.GetPiece(move.fromX, move.fromY);
    if (!piece) return v;
    const auto* captured = board.GetPiece(move.toX, move.toY);
    const int kind = piece->GetType() % 7;
    const double start = piece->IsRed() ? 9 - move.fromY : move.fromY;
    const double end = piece->IsRed() ? 9 - move.toY : move.toY;
    const double central = 1.0 - std::abs(move.toX - 4) / 4.0;
    v[kind] = 1;
    if (captured) v[7 + captured->GetType() % 7] = 1;
    v[14] = central; v[15] = start / 9; v[16] = end / 9; v[17] = (end - start) / 9;
    v[18] = std::abs(move.toX - move.fromX) / 8.0;
    v[19] = std::abs(move.toY - move.fromY) / 9.0;
    v[20] = captured != nullptr; v[21] = move.fromX == move.toX;
    v[22] = kind == 6 && end >= 5;
    v[23] = (kind == 3 || kind == 4 || kind == 5) && start <= 2 && end > start;
    v[24] = kind == 5 ? central : 0;
    v[25] = kind == 3 ? end / 9 : 0; v[26] = kind == 4 ? end / 9 : 0;
    v[27] = kind == 0 && end > start;
    return v;
}
inline Model Load(const std::wstring& path) {
    Model model;
    std::ifstream input(path, std::ios::binary | std::ios::ate);
    if (!input || input.tellg() > 8192) return model;
    input.seekg(0);
    std::string header;
    if (!(input >> header) || (header != "XQPOLICY1" && header != "XQPOLICY2")) return model;
    model.contextual = header == "XQPOLICY2";
    const size_t count = model.contextual ? ExtendedCount : Count;
    for (size_t i = 0; i < count; ++i)
        if (!(input >> model.weights[i]) || !std::isfinite(model.weights[i]) || std::abs(model.weights[i]) > 16) return Model{};
    if (input >> header) return Model{};
    model.active = true;
    return model;
}
inline const Model& Current() {
    static const Model model = [] {
        wchar_t path[MAX_PATH]{};
        const DWORD count = GetModuleFileNameW(nullptr, path, MAX_PATH);
        if (!count || count >= MAX_PATH) return Model{};
        std::wstring file(path);
        return Load(file.substr(0, file.find_last_of(L"\\/") + 1) + L"style.xqpolicy");
    }();
    return model;
}
inline int Weight(const ChessBoard& board, const ChessMove& move, int original) {
    const auto& model = Current();
    if (!model.active) return original;
    const auto features = Features(board, move);
    double score = 0;
    for (size_t i = 0; i < Count; ++i) score += features[i] * model.weights[i];
    if (model.contextual) {
        const auto context = StyleContext::Extract(board, move);
        for (size_t i = 0; i < StyleContext::Count; ++i) score += context[i] * model.weights[Count+i];
    }
    score = (std::max)(-1.5, (std::min)(1.5, score));
    return (std::max)(1, static_cast<int>(std::lround(original * std::exp(score))));
}
}
