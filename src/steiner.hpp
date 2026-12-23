#pragma once
#include <algorithm>
#include <cstdint>
#include <functional>
#include <limits>
#include <numeric>
#include <queue>
#include <stdexcept>
#include <tuple>
#include <utility>
#include <vector>

using Weight = std::int64_t;
struct Edge {
    int u, v;
    Weight w;
    bool operator<(const Edge& other) const {
        return std::tie(w, u, v) < std::tie(other.w, other.u, other.v);
    }
};

struct Graph {
    int n;
    std::vector<int> terminals;
    std::vector<Edge> edges;
    std::vector<std::vector<std::pair<int, int>>> adj;
};

struct Tree {
    Weight weight = 0;
    std::vector<Edge> edges;
    void add(Edge e) {
        edges.push_back(e);
        weight += e.w;
    }
};

class DSU {
    std::vector<int> p, size;
    int root(int v) {
        while (v != p[v]) {
            p[v] = p[p[v]];
            v = p[v];
        }
        return v;
    }
public:
    explicit DSU(int n) : p(n), size(n, 1) {
        std::iota(p.begin(), p.end(), 0);
    }
    bool join(int x, int y) {
        x = root(x);
        y = root(y);
        if (x == y) return false;
        if (size[x] < size[y]) std::swap(x, y);
        p[y] = x;
        size[x] += size[y];
        return true;
    }
};


inline Tree exact(const Graph& g) {
    if (g.terminals.size() == 1) return {};
    std::vector<bool> active(g.n, false);
    for (int v : g.terminals) active[v] = true;
    std::vector<int> optional;
    for (int v = 0; v < g.n; ++v)
        if (!active[v]) optional.push_back(v);
    if (optional.size() > 22)
        throw std::invalid_argument("Exact search limited to 22 nonterminals; use approx");

    Tree best;
    best.weight = std::numeric_limits<Weight>::max();
    const auto count = 1u << optional.size();
    for (unsigned mask = 0; mask < count; ++mask) {
        std::size_t needed = g.terminals.size() - 1;
        for (std::size_t i = 0; i < optional.size(); ++i) {
            active[optional[i]] = (mask & (1u << i)) != 0;
            if (active[optional[i]]) ++needed;
        }
        Tree tree;
        DSU dsu(g.n);
        for (auto e : g.edges) {
            if (active[e.u] && active[e.v] && dsu.join(e.u, e.v)) {
                tree.add(e);
                if (tree.edges.size() == needed || tree.weight >= best.weight) break;
            }
        }
        if (tree.edges.size() == needed && tree.weight < best.weight)
            best = std::move(tree);
    }
    return best;
}

inline std::vector<Weight> dijkstra(const Graph& g, int source, std::vector<int>& pred) {
    using Item = std::pair<Weight, int>;
    std::priority_queue<Item, std::vector<Item>, std::greater<Item>> q;
    std::vector<Weight> dist(g.n, std::numeric_limits<Weight>::max());
    pred.assign(g.n, -1);
    dist[source] = 0;
    q.emplace(0, source);
    while (!q.empty()) {
        auto [du, u] = q.top();
        q.pop();
        if (du != dist[u]) continue;
        for (auto [v, id] : g.adj[u]) {
            const auto candidate = du + g.edges[id].w;
            if (candidate < dist[v]) {
                dist[v] = candidate;
                pred[v] = id;
                q.emplace(candidate, v);
            }
        }
    }
    return dist;
}


inline Tree prune(const Graph& g, const std::vector<bool>& used) {
    const int root = g.terminals.front();
    std::vector<int> parent(g.n, -1), edge(g.n, -1), order{root};
    parent[root] = root;
    for (std::size_t i = 0; i < order.size(); ++i) {
        int u = order[i];
        for (auto [v, id] : g.adj[u]) {
            if (!used[id] || parent[v] != -1) continue;
            parent[v] = u;
            edge[v] = id;
            order.push_back(v);
        }
    }
    std::vector<bool> keep(g.n, false);
    for (int v : g.terminals) keep[v] = true;
    Tree answer;
    for (auto it = order.rbegin(); it != order.rend(); ++it) {
        const int v = *it;
        if (v != root && keep[v]) {
            answer.add(g.edges[edge[v]]);
            keep[parent[v]] = true;
        }
    }
    return answer;
}

inline Tree approx(const Graph& g) {
    const auto& r = g.terminals;
    const int t = static_cast<int>(r.size());
    if (t == 1) return {};
    if (1LL * t * g.n > 20000000)
        throw std::invalid_argument("Approximation limited to n*t <= 20000000");
    std::vector<std::vector<int>> pred(t);
    std::vector<Edge> metric;
    metric.reserve(static_cast<std::size_t>(t) * (t - 1) / 2);


    for (int i = 0; i < t; ++i) {
        auto dist = dijkstra(g, r[i], pred[i]);
        for (int j = i + 1; j < t; ++j)
            metric.push_back({i, j, dist[r[j]]});
    }
    std::sort(metric.begin(), metric.end());
    DSU dsu(t);
    std::vector<bool> used(g.edges.size(), false);
    int remaining = t - 1;
    for (auto e : metric) {
        if (!dsu.join(e.u, e.v)) continue;
        int v = r[e.v];
        while (v != r[e.u]) {
            int id = pred[e.u][v];
            if (id < 0) throw std::logic_error("Missing shortest path");
            used[id] = true;
            const auto& a = g.edges[id];
            v = (v == a.u) ? a.v : a.u;
        }
        if (--remaining == 0) break;
    }
    return prune(g, used);
}