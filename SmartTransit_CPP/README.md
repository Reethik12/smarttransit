# SmartTransit - Intelligent Public Transportation Management System

This is a **standalone, console-based dummy C++ project** specifically created for capstone presentation and viva demonstration purposes. It does **not** contain or interact with any web components, databases, or front-end technologies (like HTML, CSS, React, etc.).

## 📂 Folder Structure

```text
SmartTransit_CPP/
├── Bus.h
├── Bus.cpp
├── Route.h
├── Route.cpp
├── Passenger.h
├── Passenger.cpp
├── Graph.h
├── Graph.cpp
├── ETA.h
├── ETA.cpp
├── main.cpp
└── README.md
```

## 🚀 How to Compile and Run
Ensure you have `g++` (GCC) installed on your system.

Open your terminal in VS Code, navigate to this folder, and run:
```bash
g++ main.cpp Bus.cpp Route.cpp Passenger.cpp Graph.cpp ETA.cpp -o SmartTransit
./SmartTransit
```

## 🧠 OOPs Concepts Used
1. **Classes and Objects:** `Bus`, `Route`, `Passenger`, `Graph`, and `ETA` represent real-world entities.
2. **Encapsulation:** Class data members (like `busId`, `capacity`, `adjList`) are marked as `private` and accessed via `public` getter/setter methods.
3. **Abstraction:** Complex logic like Dijkstra's algorithm is hidden behind a simple `dijkstra()` function call. The `ETA::calculateAndDisplayETA()` abstracts away the ETA simulation logic.
4. **Polymorphism / Generics:** Shown through method reuse and flexible components via STL. (C++ features used properly).
5. **Inheritance (Optional):** While not heavily utilized in this minimalist dummy shell, components are architected such that `Bus` can easily be subclassed to `ElectricBus` or `Minibus`.

## 🛠️ Data Structures & Algorithms Used
- **Vectors & Maps:** Used for dynamic arrays (lists of buses/passengers) and dictionary structures (Graph Adjacency List).
- **Graph:** The transport network is represented as a weighted undirected graph.
- **Dijkstra's Algorithm:** Used to find the shortest path (minimum distance) between any two bus stops to calculate dynamic ETA.
- **Priority Queue (Min-Heap):** Used inside Dijkstra's algorithm to efficiently get the next closest stop.

## 📊 Sample Output
```text
====================================================
   SmartTransit - Public Transportation Management  
====================================================
1. Display All Buses (Tracking System)
2. Display All Routes
3. View Transport Network Graph
4. Predict ETA & Shortest Path (Dijkstra Simulation)
5. Display Passenger Management System
6. Exit
Enter your choice: 4

--- Dynamic ETA Prediction ---
[ETA Prediction Simulation]
Shortest Path Distance: 25 km
Estimated Base Time: 50 mins
Traffic Delay: +5 mins
Total ETA from Central Station to Tambaram is: 55 mins
```
