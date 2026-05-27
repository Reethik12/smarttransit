#ifndef ETA_H
#define ETA_H
#include "Graph.h"
#include <string>

// Simulates dynamic arrival time prediction
class ETA {
public:
    // Calculates ETA based on shortest path distance
    static void calculateAndDisplayETA(const Graph& g, const std::string& currentStop, const std::string& targetStop);
};

#endif
