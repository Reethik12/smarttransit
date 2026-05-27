#ifndef ROUTE_H
#define ROUTE_H
#include <string>
#include <vector>
#include <iostream>

class Route {
private:
    std::string routeId;
    std::vector<std::string> stops;
public:
    Route(std::string id, std::vector<std::string> stps);
    std::string getRouteId() const;
    void displayRoute() const;
};

#endif
