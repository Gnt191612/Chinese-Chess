#include "ChessBoard.h"
#include "AIEngine.h"
#include "LightFeatures.h"
#include <iostream>
#include <sstream>
#include <string>
#include <cctype>
#include "StylePolicy.h"
#include <iomanip>

// 持续读取FEN，输出红方视角基线分、共享特征及当前合法着；不启动图形窗口。
int main(int argc, char** argv) {
    AIEngine engine;
    std::string line;
    while (std::getline(std::cin, line)) {
        std::istringstream input(line);
        if (argc == 2 && std::string(argv[1]) == "--style-audit") {
            if (!StylePolicy::Current().active) return 2;
            ChessBoard replay;
            replay.Initialize();
            std::string token;
            while (input >> token) {
                if (token.size()!=4 || token[0]<'a' || token[0]>'i' || token[2]<'a' || token[2]>'i' ||
                    token[1]<'0' || token[1]>'9' || token[3]<'0' || token[3]>'9' ||
                    !replay.MovePiece(token[0]-'a','9'-token[1],token[2]-'a','9'-token[3])) return 3;
            }
            AIEngine live;
            std::vector<AIEngine::RootChoice> audit;
            const auto start=std::chrono::steady_clock::now();
            const auto chosen=live.GetBestMove(replay,nullptr,&audit);
            const auto ms=std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now()-start).count();
            auto uci=[](int x,int y,int tx,int ty) {
                return std::string{char('a'+x),char('9'-y),char('a'+tx),char('9'-ty)};
            };
            const auto a=chosen.first,b=chosen.second;
            std::cout << ms << ' ' << live.GetCompletedDepth() << ' ' << uci(a.first,a.second,b.first,b.second)
                      << ' ' << replay.MovePiece(a.first,a.second,b.first,b.second);
            for (const auto& c:audit) std::cout << ' ' << uci(c.move.fromX,c.move.fromY,c.move.toX,c.move.toY)
                << ':' << c.original << ':' << c.weight;
            std::cout << std::endl;
            continue;
        }
        std::string ranks, side;
        input >> ranks >> side;
        std::array<int, 90> pieces;
        pieces.fill(-1);
        int x = 0, y = 0;
        bool valid = side == "w" || side == "b";
        const std::string types = "kabnrcp";
        for (char character : ranks) {
            if (character == '/') { if (x != 9) valid = false; x = 0; ++y; continue; }
            if (character >= '1' && character <= '9') { x += character - '0'; if (x > 9) valid = false; continue; }
            char lower = static_cast<char>(std::tolower(static_cast<unsigned char>(character)));
            if (lower == 'h') lower = 'n';
            if (lower == 'e') lower = 'b';
            auto type = types.find(lower);
            if (type == std::string::npos || x >= 9 || y >= 10) { valid = false; break; }
            pieces[y * 9 + x++] = static_cast<int>(type) + (std::isupper(static_cast<unsigned char>(character)) ? 0 : 7);
        }
        ChessBoard board;
        if (!valid || x != 9 || y != 9 || !board.ImportPosition(pieces, side == "w" ? RED_P : BLACK_P)) {
            std::cout << "ERROR" << std::endl; continue;
        }
        if (argc > 1) {
            ChessMove choices[256];
            const int count = board.GenerateLegalMoves(choices, 256);
            std::cout << std::setprecision(17);
            for (int index = 0; index < count; ++index) {
                const auto& move = choices[index];
                std::cout << char('a'+move.fromX) << char('0'+9-move.fromY) << char('a'+move.toX) << char('0'+9-move.toY) << ':';
                for (double v : StylePolicy::Features(board, move)) std::cout << v << ',';
                for (double v : StyleContext::Extract(board, move)) std::cout << v << ',';
                std::cout << ';';
            }
            std::cout << std::endl;
            continue;
        }
        std::cout << engine.EvaluateForTraining(board) - LightFeatures::Correction(board, RED_P) << '|';
        for (double feature : LightFeatures::Extract(board)) std::cout << feature << ',';
        std::cout << '|';
        ChessMove moves[256];
        const int count = board.GenerateLegalMoves(moves, 256);
        for (int index = 0; index < count; ++index) {
            const auto& move = moves[index];
            std::cout << char('a' + move.fromX) << char('0' + 9 - move.fromY)
                << char('a' + move.toX) << char('0' + 9 - move.toY) << ',';
        }
        std::cout << std::endl;
    }
}
