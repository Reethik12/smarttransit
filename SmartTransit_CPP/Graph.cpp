#include "Graph.h"
#include <queue>
#include <limits>
#include <iostream>

void Graph::addEdge(const std::string& u, const std::string& v, int dist) {
    adjList[u].push_back({v, dist});
    adjList[v].push_back({u, dist}); // Assuming bidirectional routes
}

void Graph::displayGraph() const {
    std::cout << "\033[1;35m[Transport Network Graph]\033[0m\n";
    for (const auto& pair : adjList) {
        std::cout << "Stop " << pair.first << " connects to: ";
        for (const auto& neighbor : pair.second) {
            std::cout << "(" << neighbor.first << ", " << neighbor.second << " km) ";
        }
        std::cout << "\n";
    }
}

int Graph::dijkstra(const std::string& src, const std::string& dest) const {
    if (adjList.find(src) == adjList.end() || adjList.find(dest) == adjList.end()) {
        return -1; // Invalid stops
    }
    
    std::map<std::string, int> dist;
    for (const auto& pair : adjList) {
        dist[pair.first] = std::numeric_limits<int>::max();
    }
    dist[src] = 0;
    
    // Min-heap priority queue
    std::priority_queue<std::pair<int, std::string>, std::vector<std::pair<int, std::string>>, std::greater<std::pair<int, std::string>>> pq;
    pq.push({0, src});
    
    while (!pq.empty()) {
        int currentDist = pq.top().first;
        std::string u = pq.top().second;
        pq.pop();
        
        if (u == dest) return currentDist;
        if (currentDist > dist[u]) continue;
        
        for (const auto& neighbor : adjList.at(u)) {
            std::string v = neighbor.first;
            int weight = neighbor.second;
            
            if (dist[u] + weight < dist[v]) {
                dist[v] = dist[u] + weight;
                pq.push({dist[v], v});
            }
        }
    }
    return dist[dest] == std::numeric_limits<int>::max() ? -1 : dist[dest];
}
