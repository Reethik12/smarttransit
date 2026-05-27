#include "ETA.h"
#include <iostream>
#include <cstdlib> // For rand()

void ETA::calculateAndDisplayETA(const Graph& g, const std::string& currentStop, const std::string& targetStop) {
    int distance = g.dijkstra(currentStop, targetStop);
    
    if (distance == -1) {
        std::cout << "\033[1;31m[Error]\033[0m Route between " << currentStop << " and " << targetStop << " not found!\n";
        return;
    }
    
    // Simulate ETA: Assuming average speed of 30 km/h (1 km takes ~2 minutes)
    int baseTime = distance * 2;
    
    // Simulate random delay due to traffic
    int trafficDelay = rand() % 10; // 0 to 9 minutes delay
    
    int finalETA = baseTime + trafficDelay;
    
    std::cout << "\033[1;34m[ETA Prediction Simulation]\033[0m\n";
    std::cout << "Shortest Path Distance: " << distance << " km\n";
    std::cout << "Estimated Base Time: " << baseTime << " mins\n";
    std::cout << "Traffic Delay: +" << trafficDelay << " mins\n";
    std::cout << "\033[1;32mTotal ETA from " << currentStop << " to " << targetStop << " is: " << finalETA << " mins\033[0m\n";
}
