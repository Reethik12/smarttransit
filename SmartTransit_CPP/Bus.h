#ifndef BUS_H
#define BUS_H
#include <string>
#include <iostream>

// Encapsulation: Hiding data members and exposing them via getters/setters
class Bus {
private:
    std::string busId;
    int capacity;
    std::string currentLocation;
public:
    Bus(std::string id, int cap, std::string loc);
    std::string getBusId() const;
    int getCapacity() const;
    std::string getCurrentLocation() const;
    void setCurrentLocation(std::string loc);
    void displayBusInfo() const;
};

#endif
