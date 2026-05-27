#include <iostream>
#include <vector>
#include <string>
#include "Bus.h"
#include "Route.h"
#include "Passenger.h"
#include "Graph.h"
#include "ETA.h"

using namespace std;

void displayMenu() {
    cout << "\n\033[1;36m====================================================\033[0m\n";
    cout << "\033[1;32m   SmartTransit - Public Transportation Management  \033[0m\n";
    cout << "\033[1;36m====================================================\033[0m\n";
    cout << "1. Display All Buses (Tracking System)\n";
    cout << "2. Display All Routes\n";
    cout << "3. View Transport Network Graph\n";
    cout << "4. Predict ETA & Shortest Path (Dijkstra Simulation)\n";
    cout << "5. Display Passenger Management System\n";
    cout << "6. Exit\n";
    cout << "Enter your choice: ";
}

int main() {
    // ---------------------------------------------------------
    // Dummy Data Setup
    // ---------------------------------------------------------
    
    // Module 1: Tracking & Routes
    vector<Bus> buses = {
        Bus("TN-01-AB-1234", 50, "Central Station"),
        Bus("TN-02-XY-9876", 45, "Anna Nagar"),
        Bus("TN-09-CD-5555", 60, "T-Nagar")
    };

    vector<Route> routes = {
        Route("Route-A", {"Central Station", "Egmore", "Anna Nagar"}),
        Route("Route-B", {"T-Nagar", "Guindy", "Tambaram"})
    };

    // Module 2: Graph setup for Dijkstra and ETA
    Graph cityMap;
    cityMap.addEdge("Central Station", "Egmore", 3);
    cityMap.addEdge("Egmore", "Anna Nagar", 7);
    cityMap.addEdge("Central Station", "T-Nagar", 8);
    cityMap.addEdge("T-Nagar", "Guindy", 5);
    cityMap.addEdge("Guindy", "Tambaram", 12);
    cityMap.addEdge("Anna Nagar", "Guindy", 9);

    // Module 3: Passenger Management
    vector<Passenger> passengers = {
        Passenger("Alice Smith", "TKT-1001", "Central Station", "Anna Nagar"),
        Passenger("Bob Jones", "TKT-1002", "T-Nagar", "Tambaram")
    };

    // ---------------------------------------------------------
    // Main Console Loop
    // ---------------------------------------------------------
    int choice = 0;
    while (choice != 6) {
        displayMenu();
        if (!(cin >> choice)) {
            cin.clear();
            cin.ignore(10000, '\n');
            continue;
        }

        cout << "\n";
        switch (choice) {
            case 1:
                cout << "\033[1;33m--- Live Bus Tracking Simulation ---\033[0m\n";
                for (const auto& bus : buses) {
                    bus.displayBusInfo();
                }
                break;
            case 2:
                cout << "\033[1;33m--- Route Information ---\033[0m\n";
                for (const auto& route : routes) {
                    route.displayRoute();
                }
                break;
            case 3:
                cityMap.displayGraph();
                break;
            case 4:
                cout << "\033[1;33m--- Dynamic ETA Prediction ---\033[0m\n";
                // Simulating an ETA check between two nodes
                ETA::calculateAndDisplayETA(cityMap, "Central Station", "Tambaram");
                cout << "\n";
                ETA::calculateAndDisplayETA(cityMap, "Egmore", "Guindy");
                break;
            case 5:
                cout << "\033[1;33m--- Passenger Management System ---\033[0m\n";
                for (const auto& passenger : passengers) {
                    passenger.displayTicket();
                }
                break;
            case 6:
                cout << "\033[1;32mExiting SmartTransit Simulation. Thank you!\033[0m\n";
                break;
            default:
                cout << "\033[1;31mInvalid choice! Please try again.\033[0m\n";
        }
    }

    return 0;
}
