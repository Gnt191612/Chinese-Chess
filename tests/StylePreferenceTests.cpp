#include "StylePreference.h"
#include <cassert>
#include <cstdio>
#include <iostream>

int main() {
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
    std::remove("build/style-loader-test.xqstyle");
    std::cout << "棋风局面键、真实插件及损坏回退测试通过。\n";
}
