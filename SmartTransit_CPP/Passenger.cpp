#include "Passenger.h"

Passenger::Passenger(std::string n, std::string tid, std::string start, std::string end)
    : name(n), ticketId(tid), startStop(start), endStop(end) {}

void Passenger::displayTicket() const {
    std::cout << "\033[1;32m[Passenger Ticket]\033[0m Name: " << name 
              << " | Ticket ID: " << ticketId 
              << " | Journey: " << startStop << " to " << endStop << "\n";
}
