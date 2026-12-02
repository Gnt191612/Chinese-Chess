#include "StylePreference.h"
#include <cassert>
#include <cstdio>
#include <iostream>
#include "StylePolicy.h"

int main(int argc, char**) {
    ChessBoard board;
    board.Initialize();
    const auto key = StylePreference::Key(board);
    assert(key.size() == 91);
    assert(key.substr(0, 9) == "rnbakabnr");
    assert(key.substr(81) == "RNBAKABNRw");
    assert(StylePreference::MoveKey(ChessMove{1, 7, 4, 7}) == "b2e2");
    const std::wstring file = L"build/style-loader-test.xqstyle";
    { std::ofstream output(file); output << "XQSTYLE1\n" << key << " b2e2 7\n"; }
    assert(StylePreference::Load(file).at(key + "b2e2") == 7);
    { std::ofstream output(file); output << "XQSTYLE1\n" << key << " b2e2 101\n"; }
    assert(StylePreference::Load(file).empty());
    { std::ofstream output(file); output << "XQSTYLE1\n" << key << " b2e2 7\n" << key << " b2e2 8\n"; }
    assert(StylePreference::Load(file).empty());
    { std::ofstream output(file); output << "XQSTYLE1\n" << key << " b2\n"; }
    assert(StylePreference::Load(file).empty());
    assert(StylePreference::Load(L"research/wang-tianyi/ccpd-368a47a/style.xqstyle").size() == 1143);
    assert(StylePolicy::Load(L"research/wang-tianyi/policy-v1/style.xqpolicy").active);
    const auto features = StylePolicy::Features(board, ChessMove{1, 7, 4, 7});
    assert(features[5] == 1 && features[14] == 1 && features[18] == 3.0 / 8);
    assert(features[20] == 0 && features[24] == 1);
    { std::ofstream output(file); output << "XQPOLICY1\n1 2 nan\n"; }
    assert(!StylePolicy::Load(file).active);
    if (argc > 1) {
        assert(StylePolicy::Current().active);
        const auto hash = board.GetHash();
        ChessMove moves[256];
        const int count = board.GenerateLegalMoves(moves, 256);
        bool changed = false;
        for (int i = 0; i < count; ++i) {
            const int weight = StylePolicy::Weight(board, moves[i], 4);
            assert(weight >= 1 && weight <= 18);
            changed = changed || weight != 4;
        }
        assert(changed && board.GetHash() == hash);
    }
    std::remove("build/style-loader-test.xqstyle");
    std::cout << "棋风局面键、真实插件及损坏回退测试通过。\n";
}
