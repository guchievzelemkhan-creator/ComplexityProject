#include "steiner.hpp"
#include <chrono>
#include <iostream>
#include <set>
#include <string>


Graph read_graph(std::istream& in) {
    int n, m, t;
    if (!(in >> n >> m >> t) || n < 1 || n > 100000 || m < n - 1 ||
        m > 1LL * n * (n - 1) / 2 || t < 1 || t > n)
        throw std::invalid_argument("Invalid n, m or t");
    Graph g{n, std::vector<int>(t), {}, {}};
    for (int& v : g.terminals)
        if (!(in >> v) || v < 0 || v >= n) throw std::invalid_argument("Invalid terminal");
    std::sort(g.terminals.begin(), g.terminals.end());
    if (std::adjacent_find(g.terminals.begin(), g.terminals.end()) != g.terminals.end())
        throw std::invalid_argument("Duplicate terminal");
    std::set<std::pair<int, int>> seen;
    for (int i = 0; i < m; ++i) {
        Edge e{};
        if (!(in >> e.u >> e.v >> e.w) || e.u < 0 || e.u >= n || e.v < 0 ||
            e.v >= n || e.u == e.v || e.w < 0 || e.w > 1000000000000LL)
            throw std::invalid_argument("Invalid edge or weight");
        if (e.u > e.v) std::swap(e.u, e.v);
        if (!seen.emplace(e.u, e.v).second) throw std::invalid_argument("Duplicate edge");
        g.edges.push_back(e);
    }
    std::string extra;
    if (in >> extra) throw std::invalid_argument("Unexpected trailing data");
    std::sort(g.edges.begin(), g.edges.end());
    g.adj.resize(n);
    DSU dsu(n);
    int components = n;
    for (int i = 0; i < m; ++i) {
        const auto& e = g.edges[i];
        g.adj[e.u].emplace_back(e.v, i);
        g.adj[e.v].emplace_back(e.u, i);
        if (dsu.join(e.u, e.v)) --components;
    }
    if (components != 1) throw std::invalid_argument("Disconnected graph");
    return g;
}

struct Result {
    Tree tree;
    std::int64_t median_ns;
};

Result measure(const Graph& g, Tree (*solve)(const Graph&), int runs) {
    using namespace std::chrono;
    std::vector<std::int64_t> times;
    Tree result;
    for (int i = 0; i < runs; ++i) {
        auto start = steady_clock::now();
        auto tree = solve(g);
        times.push_back(duration_cast<nanoseconds>(steady_clock::now() - start).count());
        result = std::move(tree);
    }
    std::sort(times.begin(), times.end());
    return {std::move(result), times[times.size()/2]};
}

void print(const Graph& g, const std::string& name, const Result& result) {
    std::set<int> vertices(g.terminals.begin(), g.terminals.end());
    std::cout << "\"" << name << "\":{\"weight\":" << result.tree.weight
              << ",\"median_ns\":" << result.median_ns << ",\"edges\":[";
    bool first = true;
    for (auto e : result.tree.edges) {
        vertices.insert(e.u);
        vertices.insert(e.v);
        if (!first) std::cout << ',';
        first = false;
        std::cout << '[' << e.u << ',' << e.v << ',' << e.w << ']';
    }
    std::cout << "],\"vertices\":[";
    for (int v : vertices) {
        if (v != *vertices.begin()) std::cout << ',';
        std::cout << v;
    }
    std::cout << "]}";
}

int main(int argc, char** argv) {
    try {
        const std::string method = argc > 1 ? argv[1] : "both";
        const std::string count = argc > 2 ? argv[2] : "1";
        std::size_t end;
        const int runs = std::stoi(count, &end);
        if (argc > 3 || (method != "exact" && method != "approx" && method != "both")
            || end != count.size() || runs < 1 || runs > 999 || runs % 2 == 0)
            throw std::invalid_argument("Usage: steiner [exact|approx|both] [odd runs: 1..999]");
        auto g = read_graph(std::cin);
        Result a{}, b{};
        if (method != "approx") a = measure(g, exact, runs);
        if (method != "exact") b = measure(g, approx, runs);
        std::cout << '{';
        if (method != "approx") print(g, "exact", a);
        if (method == "both") std::cout << ',';
        if (method != "exact") print(g, "approx", b);
        std::cout << "}\n";
    } catch (const std::exception& e) {
        std::cerr << "Error: " << e.what() << '\n';
        return 1;
    }
}
