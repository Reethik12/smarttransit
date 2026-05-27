#include "Bus.h"

Bus::Bus(std::string id, int cap, std::string loc) : busId(id), capacity(cap), currentLocation(loc) {}

std::string Bus::getBusId() const {
    return busId;
}

int Bus::getCapacity() const {
    return capacity;
}

std::string Bus::getCurrentLocation() const {
    return currentLocation;
}

void Bus::setCurrentLocation(std::string loc) {
    currentLocation = loc;
}

void Bus::displayBusInfo() const {
    std::cout << "\033[1;36m[Bus Info]\033[0m Bus ID: " << busId 
              << " | Capacity: " << capacity 
              << " | Current Location: " << currentLocation << "\n";
}
