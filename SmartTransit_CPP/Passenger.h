#ifndef PASSENGER_H
#define PASSENGER_H
#include <string>
#include <iostream>

class Passenger {
private:
    std::string name;
    std::string ticketId;
    std::string startStop;
    std::string endStop;
public:
    Passenger(std::string n, std::string tid, std::string start, std::string end);
    void displayTicket() const;
};

#endif
