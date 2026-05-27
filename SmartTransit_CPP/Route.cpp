#include "Route.h"

Route::Route(std::string id, std::vector<std::string> stps) : routeId(id), stops(stps) {}

std::string Route::getRouteId() const {
    return routeId;
}

void Route::displayRoute() const {
    std::cout << "\033[1;33m[Route Info]\033[0m Route ID: " << routeId << " -> Path: ";
    for (size_t i = 0; i < stops.size(); ++i) {
        std::cout << stops[i];
        if (i != stops.size() - 1) std::cout << " -> ";
    }
    std::cout << "\n";
}
