#pragma once
#include "ChessBoard.h"
#include <fstream>
#include <map>
#include <string>
#include <windows.h>

// 仅作同局面候选偏好；不改变合法性、局面评分或搜索剪枝。
namespace StylePreference {
inline std::string Key(const ChessBoard& board) {
    std::string key;
    const std::string pieces = "KABNRCPkabnrcp";
    for (int y = 0; y < 10; ++y) for (int x = 0; x < 9; ++x) {
        const auto* piece = board.GetPiece(x, y);
        key += piece ? pieces.at(piece->GetType()) : '.';
    }
    key += board.GetCurrentPlayer() == RED_P ? 'w' : 'b';
    return key;
}
inline std::string MoveKey(const ChessMove& move) {
    std::string text;
    text += char('a' + move.fromX); text += char('0' + 9 - move.fromY);
    text += char('a' + move.toX); text += char('0' + 9 - move.toY);
    return text;
}
inline std::map<std::string, int> Load(const std::wstring& path) {
    std::ifstream input(path, std::ios::ate | std::ios::binary);
    if (!input || input.tellg() > 16 * 1024 * 1024) return {};
    input.seekg(0);
    std::string header, key, move;
    int weight;
    if (!(input >> header) || header != "XQSTYLE1") return {};
    std::map<std::string, int> result;
    while (input >> key) {
        if (!(input >> move >> weight) || key.size() != 91 || move.size() != 4 ||
            key.find_first_not_of(".KABNRCPkabnrcp", 0) < 90 ||
            (key[90] != 'w' && key[90] != 'b') || weight < 1 || weight > 100 ||
            move[0] < 'a' || move[0] > 'i' || move[2] < 'a' || move[2] > 'i' ||
            move[1] < '0' || move[1] > '9' || move[3] < '0' || move[3] > '9' ||
            move.substr(0, 2) == move.substr(2, 2) || result.size() >= 100000) return {};
        if (!result.emplace(key + move, weight).second) return {};
    }
    return result;
}
inline int Bonus(const ChessBoard& board, const ChessMove& move) {
    static const auto preferences = [] {
        wchar_t path[MAX_PATH]{};
        const DWORD count = GetModuleFileNameW(nullptr, path, MAX_PATH);
        if (!count || count >= MAX_PATH) return std::map<std::string, int>{};
        std::wstring file(path);
        return Load(file.substr(0, file.find_last_of(L"\\/") + 1) + L"style.xqstyle");
    }();
    if (preferences.empty()) return 0;
    auto found = preferences.find(Key(board) + MoveKey(move));
    return found == preferences.end() ? 0 : found->second;
}
}
