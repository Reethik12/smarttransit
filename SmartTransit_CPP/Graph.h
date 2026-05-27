#ifndef GRAPH_H
#define GRAPH_H
#include <map>
#include <vector>
#include <string>
#include <iostream>

// Represents the transportation network using Adjacency List
class Graph {
private:
    std::map<std::string, std::vector<std::pair<std::string, int>>> adjList;
public:
    void addEdge(const std::string& u, const std::string& v, int dist);
    void displayGraph() const;
    // Dijkstra's algorithm for finding the shortest path between stops
    int dijkstra(const std::string& src, const std::string& dest) const;
};

#endif
