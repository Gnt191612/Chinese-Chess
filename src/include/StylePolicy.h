#pragma once
#include "ChessBoard.h"
#include <array>
#include <algorithm>
#include <cmath>
#include <fstream>
#include <string>
#include <vector>
#include <windows.h>
#include "StyleContext.h"
#include "StylePreference.h"

// 28维着法偏好，仅影响根节点已通过搜索复核的候选抽样。
namespace StylePolicy {
constexpr size_t Count = 28;
constexpr size_t ExtendedCount = Count + StyleContext::Count;
struct Model { bool active = false; bool contextual = false; std::array<double, ExtendedCount> weights{}; std::vector<double> squares; std::map<std::string,double> repertoire; };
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
    if (!input || input.tellg() > 4*1024*1024) return model;
    input.seekg(0);
    std::string header;
    if (!(input >> header) || (header != "XQPOLICY1" && header != "XQPOLICY2" && header != "XQPOLICY3" && header != "XQPOLICY4")) return model;
    model.contextual = header != "XQPOLICY1";
    const size_t count = model.contextual ? ExtendedCount : Count;
    for (size_t i = 0; i < count; ++i)
        if (!(input >> model.weights[i]) || !std::isfinite(model.weights[i]) || std::abs(model.weights[i]) > 16) return Model{};
    if (header == "XQPOLICY3" || header == "XQPOLICY4") {
        model.squares.resize(1400);
        for (double& v : model.squares)
            if (!(input >> v) || !std::isfinite(v) || std::abs(v) > 16) return Model{};
    }
    if (header == "XQPOLICY4") {
        int n;
        if (!(input >> n) || n<0 || n>32000) return Model{};
        for (int i=0;i<n;++i) {
            std::string k;
            double bias;
            if (!(input>>k>>bias) || k.size()!=95 || k[90]!='b' || k.find_first_not_of(".KABNRCPkabnrcp")<90 ||
                k[91]<'a'||k[91]>'i'||k[93]<'a'||k[93]>'i'||k[92]<'0'||k[92]>'9'||k[94]<'0'||k[94]>'9'||
                !std::isfinite(bias)||bias<0||bias>12||!model.repertoire.emplace(k,bias).second) return Model{};
        }
    }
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
inline double Score(const Model& model, const ChessBoard& board, const ChessMove& move) {
    const auto features = Features(board, move);
    double score = 0;
    for (size_t i = 0; i < Count; ++i) score += features[i] * model.weights[i];
    if (model.contextual) {
        const auto context = StyleContext::Extract(board, move);
        for (size_t i = 0; i < StyleContext::Count; ++i) score += context[i] * model.weights[Count+i];
        if (!model.squares.empty()) {
            const auto* piece = board.GetPiece(move.fromX, move.fromY);
            const int k = ((context[14] < .45 ? 7 : 0) + piece->GetType() % 7) * 50;
            auto square = [&](int x, int y) { return (piece->IsRed() ? 9-y : y)*5 + (std::min)(x,8-x); };
            score += model.squares[k+square(move.fromX,move.fromY)]
                   + model.squares[700+k+square(move.toX,move.toY)];
        }
    }
    if (!model.repertoire.empty()) {
        auto it=model.repertoire.find(StylePreference::Key(board)+StylePreference::MoveKey(move));
        if (it!=model.repertoire.end()) score+=it->second;
    }
    return score;
}
inline int Weight(const ChessBoard& board, const ChessMove& move, int original) {
    const auto& model = Current();
    if (!model.active) return original;
    double score = Score(model, board, move);
    score = (std::max)(-1.5, (std::min)(1.5, score));
    return (std::max)(1, static_cast<int>(std::lround(original * std::exp(score))));
}
// 仅改变已有候选的相对概率，同加常数不影响结果；保持非零多样性。
template<class Choices>
inline void Reweight(const ChessBoard& board, Choices& choices) {
    const auto& model = Current();
    if (!model.active || choices.empty()) return;
    if (model.squares.empty()) {
        for (auto& c : choices) c.weight = Weight(board,c.move,c.weight);
        return;
    }
    std::vector<double> scores;
    for (const auto& c : choices) scores.push_back(Score(model,board,c.move));
    const double best = *std::max_element(scores.begin(),scores.end());
    for (size_t i=0; i<choices.size(); ++i)
        choices[i].weight = (std::max)(1, static_cast<int>(std::lround(128 * choices[i].weight *
            std::exp((std::max)(-3.,scores[i]-best)))));
}
}
