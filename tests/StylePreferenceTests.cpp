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
    const auto extended = StylePolicy::Load(L"research/wang-tianyi/policy-v2/style.xqpolicy");
    assert(extended.active && extended.contextual);
    const auto recent = StylePolicy::Load(L"research/wang-tianyi/policy-v3/style.xqpolicy");
    const auto deployment = StylePolicy::Load(L"research/wang-tianyi/policy-v3/deployment/style.xqpolicy");
    assert(recent.active && recent.contextual && deployment.active && deployment.contextual);
    const auto history = StylePolicy::Load(L"research/wang-tianyi/policy-v5/models/target.xqpolicy");
    assert(history.active && history.squares.size()==1400 && history.repertoire.size()==14242);
    assert(StylePolicy::Load(L"research/xu-yinchuan/policy-v1/models/target.xqpolicy").active);
    assert(StylePolicy::Load(L"research/zheng-weitong/policy-v1/models/target.xqpolicy").active);
    ChessBoard opening(board);
    assert(opening.MovePiece(7,7,4,7));
    // 离线提取的同一中炮局面、黑方马8进7打分；同时覆盖黑方坐标、格点表与谱表。
    assert(std::abs(StylePolicy::Score(history,opening,ChessMove{7,0,6,2})-8.674690803518995)<1e-5);
    { std::ofstream output(file); output << "XQPOLICY4\n0 1\n"; }
    assert(!StylePolicy::Load(file).active);
    StyleContext::Grid geometry;
    geometry.fill(-1);
    geometry[4*9+4] = PIECE_R_HORSE;
    assert(StyleContext::Attacks(geometry, 4*9+4, 6*9+5));
    geometry[5*9+4] = PIECE_R_SOLDIER;
    assert(!StyleContext::Attacks(geometry, 4*9+4, 6*9+5));
    geometry.fill(-1);
    geometry[4*9+4] = PIECE_R_CANNON;
    assert(!StyleContext::Attacks(geometry, 4*9+4, 4*9+8));
    geometry[4*9+6] = PIECE_R_SOLDIER;
    assert(StyleContext::Attacks(geometry, 4*9+4, 4*9+8));
    geometry[4*9+7] = PIECE_B_SOLDIER;
    assert(!StyleContext::Attacks(geometry, 4*9+4, 4*9+8));
    const auto initialHash = board.GetHash(), ruleHash = board.GetRuleHash();
    ChessMove legal[256];
    const int legalCount = board.GenerateLegalMoves(legal, 256);
    for (int i = 0; i < legalCount; ++i) {
        const auto context = StyleContext::Extract(board, legal[i]);
        for (double value : context) assert(std::isfinite(value));
        assert(context[9] == 0); // 合法着之后己方将帅不应受到几何攻击。
    }
    assert(board.GetHash() == initialHash && board.GetRuleHash() == ruleHash);
    { std::ofstream output(file); output << "XQPOLICY2\n1 2\n"; }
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
